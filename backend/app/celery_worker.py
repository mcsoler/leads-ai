from celery import Celery
from datetime import datetime, timedelta
from typing import Dict, Any, List
import os

def make_celery(app_name=__name__):
    """Crear instancia de Celery"""
    
    # Configuración de Redis
    redis_url = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
    
    celery = Celery(
        app_name,
        broker=redis_url,
        backend=redis_url,
        include=[
            'app.utils.email_service',
            'app.utils.whatsapp_service',
            'app.celery_worker'
        ]
    )
    
    # Configuración
    celery.conf.update(
        task_serializer='json',
        accept_content=['json'],
        result_serializer='json',
        timezone='UTC',
        enable_utc=True,
        beat_schedule={
            # Tarea para procesar seguimientos pendientes cada 15 minutos
            'process-follow-ups': {
                'task': 'app.celery_worker.process_scheduled_follow_ups',
                'schedule': 900.0,  # 15 minutos
            },
            # Tarea para limpieza de datos antiguos cada día
            'cleanup-old-data': {
                'task': 'app.celery_worker.cleanup_old_conversations',
                'schedule': 86400.0,  # 24 horas
            },
            # Tarea para estadísticas diarias
            'daily-stats': {
                'task': 'app.celery_worker.generate_daily_stats',
                'schedule': 86400.0,  # 24 horas
                'options': {'eta': datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)}  # 8 AM
            },
            # Reactivar leads inactivos cada semana
            'reactivate-inactive-leads': {
                'task': 'app.celery_worker.reactivate_inactive_leads',
                'schedule': 604800.0,  # 7 días
                'options': {'eta': datetime.now().replace(hour=10, minute=0, second=0, microsecond=0)}  # 10 AM
            }
        }
    )
    
    return celery

# Crear instancia de Celery
celery = make_celery()

@celery.task(bind=True, max_retries=3)
def process_scheduled_follow_ups(self) -> Dict[str, Any]:
    """
    Procesar seguimientos programados
    
    Returns:
        Dict con resultado de la operación
    """
    
    try:
        from app import create_app
        from app.models import db, Lead, LeadStatus
        from app.utils.email_service import send_follow_up_email
        from app.utils.whatsapp_service import send_automated_whatsapp_response
        
        app = create_app()
        
        with app.app_context():
            # Obtener leads que necesitan seguimiento
            now = datetime.utcnow()
            leads_to_follow = Lead.query.filter(
                Lead.next_follow_up_at <= now,
                Lead.status.notin_([LeadStatus.CLOSED_WON, LeadStatus.CLOSED_LOST]),
                Lead.next_follow_up_at.isnot(None)
            ).limit(50).all()  # Procesar máximo 50 por vez
            
            results = []
            email_count = 0
            whatsapp_count = 0
            
            for lead in leads_to_follow:
                try:
                    # Determinar canal de seguimiento preferido
                    context = f"Seguimiento automático para lead #{lead.id}"
                    
                    if lead.channel.value in ['whatsapp'] and lead.phone:
                        # Enviar por WhatsApp
                        task_result = send_automated_whatsapp_response.delay(lead.id, 'follow_up')
                        whatsapp_count += 1
                        results.append({
                            'lead_id': lead.id,
                            'method': 'whatsapp',
                            'status': 'scheduled',
                            'task_id': task_result.id
                        })
                    else:
                        # Enviar por email
                        task_result = send_follow_up_email.delay(lead.id, context)
                        email_count += 1
                        results.append({
                            'lead_id': lead.id,
                            'method': 'email',
                            'status': 'scheduled',
                            'task_id': task_result.id
                        })
                    
                    # Programar próximo seguimiento (en 3 días)
                    lead.next_follow_up_at = now + timedelta(days=3)
                    
                except Exception as e:
                    results.append({
                        'lead_id': lead.id,
                        'status': 'error',
                        'error': str(e)
                    })
            
            db.session.commit()
            
            return {
                'success': True,
                'processed_leads': len(leads_to_follow),
                'email_follow_ups': email_count,
                'whatsapp_follow_ups': whatsapp_count,
                'results': results,
                'timestamp': now.isoformat()
            }
            
    except Exception as e:
        if self.request.retries < self.max_retries:
            raise self.retry(countdown=300)  # Reintentar en 5 minutos
        
        return {
            'success': False,
            'error': str(e),
            'final_attempt': True
        }

@celery.task
def cleanup_old_conversations(days_to_keep: int = 90) -> Dict[str, Any]:
    """
    Limpiar conversaciones antiguas
    
    Args:
        days_to_keep: Días de conversaciones a mantener
        
    Returns:
        Dict con resultado de la limpieza
    """
    
    try:
        from app import create_app
        from app.models import db, Conversation
        
        app = create_app()
        
        with app.app_context():
            cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
            
            # Contar conversaciones a eliminar
            old_conversations = Conversation.query.filter(
                Conversation.sent_at < cutoff_date,
                Conversation.is_read == True  # Solo eliminar conversaciones leídas
            )
            
            count_to_delete = old_conversations.count()
            
            # Eliminar en lotes para evitar sobrecarga
            batch_size = 1000
            deleted_count = 0
            
            while True:
                batch = old_conversations.limit(batch_size).all()
                if not batch:
                    break
                
                for conversation in batch:
                    db.session.delete(conversation)
                
                db.session.commit()
                deleted_count += len(batch)
                
                if len(batch) < batch_size:
                    break
            
            return {
                'success': True,
                'deleted_conversations': deleted_count,
                'cutoff_date': cutoff_date.isoformat(),
                'days_kept': days_to_keep
            }
            
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

@celery.task
def generate_daily_stats() -> Dict[str, Any]:
    """
    Generar estadísticas diarias y enviar reporte
    
    Returns:
        Dict con estadísticas generadas
    """
    
    try:
        from app import create_app
        from app.models import db, Lead, Conversation, LeadStatus, LeadUrgency, LeadChannel
        
        app = create_app()
        
        with app.app_context():
            today = datetime.utcnow().date()
            yesterday = today - timedelta(days=1)
            
            # Estadísticas de leads
            total_leads = Lead.query.count()
            yesterday_leads = Lead.query.filter(
                db.func.date(Lead.created_at) == yesterday
            ).count()
            
            new_leads = Lead.query.filter(Lead.status == LeadStatus.NEW).count()
            urgent_leads = Lead.query.filter(Lead.urgency == LeadUrgency.URGENT).count()
            
            # Leads por canal (ayer)
            channel_stats = {}
            for channel in LeadChannel:
                count = Lead.query.filter(
                    Lead.channel == channel,
                    db.func.date(Lead.created_at) == yesterday
                ).count()
                channel_stats[channel.value] = count
            
            # Conversaciones (ayer)
            yesterday_conversations = Conversation.query.filter(
                db.func.date(Conversation.sent_at) == yesterday
            ).count()
            
            # Leads convertidos (cerrados ganados)
            converted_leads = Lead.query.filter(
                Lead.status == LeadStatus.CLOSED_WON,
                db.func.date(Lead.updated_at) == yesterday
            ).count()
            
            stats = {
                'date': yesterday.isoformat(),
                'total_leads': total_leads,
                'new_leads_yesterday': yesterday_leads,
                'current_new_leads': new_leads,
                'current_urgent_leads': urgent_leads,
                'channel_distribution_yesterday': channel_stats,
                'conversations_yesterday': yesterday_conversations,
                'converted_leads_yesterday': converted_leads,
                'conversion_rate': round((converted_leads / yesterday_leads * 100) if yesterday_leads > 0 else 0, 2)
            }
            
            # Aquí se podría enviar el reporte por email a los admins
            # send_daily_report_email.delay(stats)
            
            return {
                'success': True,
                'stats': stats,
                'generated_at': datetime.utcnow().isoformat()
            }
            
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

@celery.task
def reactivate_inactive_leads() -> Dict[str, Any]:
    """
    Reactivar leads inactivos con mensaje de seguimiento
    
    Returns:
        Dict con resultado de la reactivación
    """
    
    try:
        from app import create_app
        from app.models import db, Lead, LeadStatus
        from app.utils.email_service import send_follow_up_email
        from app.utils.whatsapp_service import send_automated_whatsapp_response
        
        app = create_app()
        
        with app.app_context():
            # Buscar leads inactivos (sin contacto en las últimas 2 semanas)
            cutoff_date = datetime.utcnow() - timedelta(days=14)
            
            inactive_leads = Lead.query.filter(
                db.or_(
                    Lead.last_contacted_at < cutoff_date,
                    Lead.last_contacted_at.is_(None)
                ),
                Lead.status.in_([LeadStatus.NEW, LeadStatus.CONTACTED, LeadStatus.QUALIFIED]),
                Lead.created_at < cutoff_date  # Al menos 2 semanas de antigüedad
            ).limit(25).all()  # Máximo 25 por semana
            
            reactivated_count = 0
            results = []
            
            for lead in inactive_leads:
                try:
                    context = "¡No queremos perderte! Tenemos nuevas opciones que podrían interesarte."
                    
                    if lead.channel.value == 'whatsapp' and lead.phone:
                        # Reactivar por WhatsApp
                        task_result = send_automated_whatsapp_response.delay(lead.id, 'follow_up')
                        method = 'whatsapp'
                    else:
                        # Reactivar por email
                        task_result = send_follow_up_email.delay(lead.id, context)
                        method = 'email'
                    
                    # Actualizar fecha de seguimiento
                    lead.next_follow_up_at = datetime.utcnow() + timedelta(days=7)
                    
                    reactivated_count += 1
                    results.append({
                        'lead_id': lead.id,
                        'method': method,
                        'task_id': task_result.id,
                        'status': 'scheduled'
                    })
                    
                except Exception as e:
                    results.append({
                        'lead_id': lead.id,
                        'status': 'error',
                        'error': str(e)
                    })
            
            db.session.commit()
            
            return {
                'success': True,
                'inactive_leads_found': len(inactive_leads),
                'reactivated_count': reactivated_count,
                'cutoff_date': cutoff_date.isoformat(),
                'results': results
            }
            
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

@celery.task
def bulk_classify_leads_with_ai(lead_ids: List[int] = None, batch_size: int = 10) -> Dict[str, Any]:
    """
    Clasificar leads en lote con IA
    
    Args:
        lead_ids: IDs específicos de leads a clasificar (opcional)
        batch_size: Tamaño del lote
        
    Returns:
        Dict con resultado de la clasificación
    """
    
    try:
        from app import create_app
        from app.models import db, Lead
        from app.utils.classification_ai import classify_lead_urgency
        
        app = create_app()
        
        with app.app_context():
            # Obtener leads a clasificar
            if lead_ids:
                leads = Lead.query.filter(Lead.id.in_(lead_ids)).all()
            else:
                # Clasificar leads sin clasificación IA
                leads = Lead.query.filter(
                    Lead.ai_classification.is_(None),
                    Lead.message.isnot(None),
                    Lead.message != ''
                ).limit(batch_size).all()
            
            classified_count = 0
            results = []
            
            for lead in leads:
                try:
                    if not lead.message:
                        results.append({
                            'lead_id': lead.id,
                            'status': 'skipped',
                            'reason': 'No message to classify'
                        })
                        continue
                    
                    # Clasificar con IA
                    urgency, classification = classify_lead_urgency(lead.message, lead.to_dict())
                    
                    # Actualizar lead
                    lead.urgency = urgency
                    lead.ai_classification = classification
                    
                    classified_count += 1
                    results.append({
                        'lead_id': lead.id,
                        'status': 'classified',
                        'urgency': urgency,
                        'classification': classification[:100] + '...' if len(classification) > 100 else classification
                    })
                    
                except Exception as e:
                    results.append({
                        'lead_id': lead.id,
                        'status': 'error',
                        'error': str(e)
                    })
            
            db.session.commit()
            
            return {
                'success': True,
                'total_processed': len(leads),
                'classified_count': classified_count,
                'results': results,
                'timestamp': datetime.utcnow().isoformat()
            }
            
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

@celery.task
def sync_with_external_crm(crm_type: str = 'activecampaign') -> Dict[str, Any]:
    """
    Sincronizar leads con CRM externo
    
    Args:
        crm_type: Tipo de CRM ('activecampaign', 'serviceform')
        
    Returns:
        Dict con resultado de la sincronización
    """
    
    try:
        from app import create_app
        from app.models import db, Lead
        
        app = create_app()
        
        with app.app_context():
            # Obtener leads sin sincronizar (últimas 24 horas)
            yesterday = datetime.utcnow() - timedelta(days=1)
            
            leads_to_sync = Lead.query.filter(
                Lead.created_at >= yesterday,
                # Aquí se podría agregar un campo sync_status
            ).limit(100).all()
            
            synced_count = 0
            results = []
            
            for lead in leads_to_sync:
                try:
                    # Aquí iría la lógica específica de sincronización según el CRM
                    if crm_type == 'activecampaign':
                        sync_result = sync_to_activecampaign(lead)
                    elif crm_type == 'serviceform':
                        sync_result = sync_to_serviceform(lead)
                    else:
                        raise ValueError(f"Unsupported CRM type: {crm_type}")
                    
                    if sync_result['success']:
                        synced_count += 1
                        results.append({
                            'lead_id': lead.id,
                            'status': 'synced',
                            'external_id': sync_result.get('external_id')
                        })
                    else:
                        results.append({
                            'lead_id': lead.id,
                            'status': 'failed',
                            'error': sync_result.get('error')
                        })
                        
                except Exception as e:
                    results.append({
                        'lead_id': lead.id,
                        'status': 'error',
                        'error': str(e)
                    })
            
            return {
                'success': True,
                'crm_type': crm_type,
                'total_leads': len(leads_to_sync),
                'synced_count': synced_count,
                'results': results
            }
            
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

def sync_to_activecampaign(lead) -> Dict[str, Any]:
    """Sincronizar lead con ActiveCampaign"""
    # Implementación placeholder
    return {
        'success': True,
        'external_id': f'ac_{lead.id}',
        'message': 'Synced to ActiveCampaign'
    }

def sync_to_serviceform(lead) -> Dict[str, Any]:
    """Sincronizar lead con Serviceform"""
    # Implementación placeholder
    return {
        'success': True,
        'external_id': f'sf_{lead.id}',
        'message': 'Synced to Serviceform'
    }

@celery.task
def send_bulk_notifications(notification_type: str, recipients: List[str], data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Enviar notificaciones en lote
    
    Args:
        notification_type: Tipo de notificación ('email', 'whatsapp', 'push')
        recipients: Lista de destinatarios
        data: Datos de la notificación
        
    Returns:
        Dict con resultado del envío
    """
    
    try:
        from app.utils.email_service import email_service
        from app.utils.whatsapp_service import whatsapp_service
        
        results = []
        successful_sends = 0
        
        for recipient in recipients:
            try:
                if notification_type == 'email':
                    success = email_service.send_email(
                        to_email=recipient,
                        subject=data.get('subject', 'Notificación'),
                        body=data.get('body', ''),
                        html_body=data.get('html_body')
                    )
                elif notification_type == 'whatsapp':
                    result = whatsapp_service.send_message(
                        to_phone=recipient,
                        message=data.get('message', ''),
                        message_type=data.get('message_type', 'text')
                    )
                    success = result['success']
                else:
                    success = False
                    error = f"Unsupported notification type: {notification_type}"
                
                if success:
                    successful_sends += 1
                    results.append({
                        'recipient': recipient,
                        'status': 'sent'
                    })
                else:
                    results.append({
                        'recipient': recipient,
                        'status': 'failed',
                        'error': error if 'error' in locals() else 'Unknown error'
                    })
                    
            except Exception as e:
                results.append({
                    'recipient': recipient,
                    'status': 'error',
                    'error': str(e)
                })
        
        return {
            'success': True,
            'notification_type': notification_type,
            'total_recipients': len(recipients),
            'successful_sends': successful_sends,
            'failed_sends': len(recipients) - successful_sends,
            'results': results
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

if __name__ == '__main__':
    # Ejecutar worker
    celery.start()