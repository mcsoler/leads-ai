from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime, timedelta
from sqlalchemy import and_, or_
from email_validator import validate_email, EmailNotValidError

from app.models import db, Lead, User, Conversation, LeadChannel, LeadStatus, LeadUrgency, MessageType
from app.utils.classification_ai import classify_lead_urgency, generate_auto_response
from app.utils.email_service import send_welcome_email
from celery import current_app as celery_app

leads_bp = Blueprint('leads', __name__)

@leads_bp.route('/', methods=['POST'])
def create_lead():
    """Crear nuevo lead (endpoint público para formularios)"""
    data = request.get_json()
    
    if not data:
        return {'error': 'No data provided'}, 400
    
    # Validar campos requeridos
    required_fields = ['first_name', 'email', 'channel']
    for field in required_fields:
        if not data.get(field):
            return {'error': f'{field} is required'}, 400
    
    # Validar email
    try:
        validate_email(data['email'])
    except EmailNotValidError:
        return {'error': 'Invalid email format'}, 400
    
    # Validar canal
    try:
        channel = LeadChannel(data['channel'])
    except ValueError:
        return {'error': 'Invalid channel'}, 400
    
    try:
        # Crear nuevo lead
        lead = Lead(
            first_name=data['first_name'].strip(),
            last_name=data.get('last_name', '').strip(),
            email=data['email'].lower().strip(),
            phone=data.get('phone', '').strip(),
            channel=channel,
            source_url=data.get('source_url'),
            utm_source=data.get('utm_source'),
            utm_medium=data.get('utm_medium'),
            utm_campaign=data.get('utm_campaign'),
            property_type=data.get('property_type'),
            budget=data.get('budget'),
            location=data.get('location'),
            message=data.get('message', ''),
            raw_data=data
        )
        
        db.session.add(lead)
        db.session.flush()  # Para obtener el ID sin hacer commit
        
        # Clasificar urgencia con IA si hay mensaje
        if lead.message:
            try:
                urgency, classification = classify_lead_urgency(lead.message, lead.to_dict())
                lead.urgency = LeadUrgency(urgency)
                lead.ai_classification = classification
            except Exception as e:
                print(f"Error en clasificación IA: {e}")
                # Continuar sin IA si falla
        
        db.session.commit()
        
        # Tareas asíncronas
        try:
            # Enviar email de bienvenida
            send_welcome_email.delay(lead.id)
            
            # Programar seguimiento automático
            if lead.urgency in [LeadUrgency.HIGH, LeadUrgency.URGENT]:
                # Seguimiento inmediato para leads urgentes
                pass  # Aquí se programaría notificación inmediata
            else:
                # Seguimiento en 24 horas para leads normales
                lead.next_follow_up_at = datetime.utcnow() + timedelta(hours=24)
                db.session.commit()
        
        except Exception as e:
            print(f"Error en tareas asíncronas: {e}")
            # No afectar la creación del lead si fallan las tareas
        
        return {
            'message': 'Lead created successfully',
            'lead': lead.to_dict()
        }, 201
        
    except Exception as e:
        db.session.rollback()
        return {'error': 'Failed to create lead'}, 500

@leads_bp.route('/', methods=['GET'])
@jwt_required()
def get_leads():
    """Obtener lista de leads con filtros y paginación"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return {'error': 'User not found'}, 404
        
        # Parámetros de paginación
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        
        # Filtros
        channel = request.args.get('channel')
        status = request.args.get('status')
        urgency = request.args.get('urgency')
        assigned_agent_id = request.args.get('assigned_agent_id', type=int)
        search = request.args.get('search')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        query = Lead.query
        
        # Los agentes solo ven sus leads asignados o sin asignar
        if user.role.value != 'admin':
            query = query.filter(
                or_(
                    Lead.assigned_agent_id == user.id,
                    Lead.assigned_agent_id.is_(None)
                )
            )
        
        # Aplicar filtros
        if channel:
            try:
                query = query.filter(Lead.channel == LeadChannel(channel))
            except ValueError:
                return {'error': 'Invalid channel'}, 400
        
        if status:
            try:
                query = query.filter(Lead.status == LeadStatus(status))
            except ValueError:
                return {'error': 'Invalid status'}, 400
        
        if urgency:
            try:
                query = query.filter(Lead.urgency == LeadUrgency(urgency))
            except ValueError:
                return {'error': 'Invalid urgency'}, 400
        
        if assigned_agent_id:
            query = query.filter(Lead.assigned_agent_id == assigned_agent_id)
        
        if search:
            search_term = f'%{search}%'
            query = query.filter(
                or_(
                    Lead.first_name.ilike(search_term),
                    Lead.last_name.ilike(search_term),
                    Lead.email.ilike(search_term),
                    Lead.phone.ilike(search_term),
                    Lead.location.ilike(search_term),
                    Lead.message.ilike(search_term)
                )
            )
        
        # Filtros de fecha
        if date_from:
            try:
                date_from_obj = datetime.fromisoformat(date_from.replace('Z', '+00:00'))
                query = query.filter(Lead.created_at >= date_from_obj)
            except ValueError:
                return {'error': 'Invalid date_from format'}, 400
        
        if date_to:
            try:
                date_to_obj = datetime.fromisoformat(date_to.replace('Z', '+00:00'))
                query = query.filter(Lead.created_at <= date_to_obj)
            except ValueError:
                return {'error': 'Invalid date_to format'}, 400
        
        # Ordenar por urgencia y fecha
        query = query.order_by(
            Lead.urgency.desc(),
            Lead.created_at.desc()
        )
        
        # Paginar
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        # Estadísticas básicas
        total_leads = Lead.query.count()
        new_leads = Lead.query.filter(Lead.status == LeadStatus.NEW).count()
        urgent_leads = Lead.query.filter(Lead.urgency == LeadUrgency.URGENT).count()
        
        return {
            'leads': [lead.to_dict() for lead in pagination.items],
            'pagination': {
                'page': page,
                'pages': pagination.pages,
                'per_page': per_page,
                'total': pagination.total
            },
            'stats': {
                'total_leads': total_leads,
                'new_leads': new_leads,
                'urgent_leads': urgent_leads
            }
        }
        
    except Exception as e:
        return {'error': 'Failed to get leads'}, 500

@leads_bp.route('/<int:lead_id>', methods=['GET'])
@jwt_required()
def get_lead(lead_id):
    """Obtener un lead específico con sus conversaciones"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return {'error': 'User not found'}, 404
        
        lead = Lead.query.get_or_404(lead_id)
        
        # Verificar permisos
        if user.role.value != 'admin' and lead.assigned_agent_id and lead.assigned_agent_id != user.id:
            return {'error': 'Access denied'}, 403
        
        # Obtener conversaciones
        conversations = Conversation.query.filter_by(lead_id=lead_id)\
            .order_by(Conversation.sent_at.desc()).all()
        
        lead_data = lead.to_dict()
        lead_data['conversations'] = [conv.to_dict() for conv in conversations]
        
        return {'lead': lead_data}
        
    except Exception as e:
        return {'error': 'Failed to get lead'}, 500

@leads_bp.route('/<int:lead_id>', methods=['PUT'])
@jwt_required()
def update_lead(lead_id):
    """Actualizar un lead"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return {'error': 'User not found'}, 404
        
        lead = Lead.query.get_or_404(lead_id)
        
        # Verificar permisos
        if user.role.value != 'admin' and lead.assigned_agent_id and lead.assigned_agent_id != user.id:
            return {'error': 'Access denied'}, 403
        
        data = request.get_json()
        if not data:
            return {'error': 'No data provided'}, 400
        
        # Campos actualizables
        updatable_fields = [
            'first_name', 'last_name', 'phone', 'property_type', 
            'budget', 'location', 'tags'
        ]
        
        for field in updatable_fields:
            if field in data:
                setattr(lead, field, data[field])
        
        # Actualizar estado si se proporciona
        if 'status' in data:
            try:
                lead.status = LeadStatus(data['status'])
                if lead.status == LeadStatus.CONTACTED:
                    lead.last_contacted_at = datetime.utcnow()
            except ValueError:
                return {'error': 'Invalid status'}, 400
        
        # Actualizar urgencia si se proporciona
        if 'urgency' in data:
            try:
                lead.urgency = LeadUrgency(data['urgency'])
            except ValueError:
                return {'error': 'Invalid urgency'}, 400
        
        # Asignar agente
        if 'assigned_agent_id' in data:
            if data['assigned_agent_id']:
                agent = User.query.get(data['assigned_agent_id'])
                if not agent:
                    return {'error': 'Agent not found'}, 404
                lead.assigned_agent_id = agent.id
            else:
                lead.assigned_agent_id = None
        
        # Programar próximo seguimiento
        if 'next_follow_up_at' in data:
            if data['next_follow_up_at']:
                try:
                    lead.next_follow_up_at = datetime.fromisoformat(
                        data['next_follow_up_at'].replace('Z', '+00:00')
                    )
                except ValueError:
                    return {'error': 'Invalid next_follow_up_at format'}, 400
            else:
                lead.next_follow_up_at = None
        
        # Actualizar email si se proporciona
        if 'email' in data:
            try:
                validate_email(data['email'])
                lead.email = data['email'].lower().strip()
            except EmailNotValidError:
                return {'error': 'Invalid email format'}, 400
        
        db.session.commit()
        
        return {
            'message': 'Lead updated successfully',
            'lead': lead.to_dict()
        }
        
    except Exception as e:
        db.session.rollback()
        return {'error': 'Failed to update lead'}, 500

@leads_bp.route('/<int:lead_id>', methods=['DELETE'])
@jwt_required()
def delete_lead(lead_id):
    """Eliminar un lead (solo admins)"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user or user.role.value != 'admin':
            return {'error': 'Admin access required'}, 403
        
        lead = Lead.query.get_or_404(lead_id)
        
        db.session.delete(lead)
        db.session.commit()
        
        return {'message': 'Lead deleted successfully'}
        
    except Exception as e:
        db.session.rollback()
        return {'error': 'Failed to delete lead'}, 500

@leads_bp.route('/<int:lead_id>/conversations', methods=['POST'])
@jwt_required()
def add_conversation(lead_id):
    """Agregar conversación/mensaje a un lead"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return {'error': 'User not found'}, 404
        
        lead = Lead.query.get_or_404(lead_id)
        
        # Verificar permisos
        if user.role.value != 'admin' and lead.assigned_agent_id and lead.assigned_agent_id != user.id:
            return {'error': 'Access denied'}, 403
        
        data = request.get_json()
        if not data:
            return {'error': 'No data provided'}, 400
        
        # Validar campos requeridos
        if not data.get('content'):
            return {'error': 'Content is required'}, 400
        
        if not data.get('message_type'):
            return {'error': 'Message type is required'}, 400
        
        try:
            message_type = MessageType(data['message_type'])
        except ValueError:
            return {'error': 'Invalid message type'}, 400
        
        # Determinar canal (usar el del lead por defecto)
        channel = lead.channel
        if 'channel' in data:
            try:
                channel = LeadChannel(data['channel'])
            except ValueError:
                return {'error': 'Invalid channel'}, 400
        
        conversation = Conversation(
            lead_id=lead_id,
            message_type=message_type,
            content=data['content'],
            channel=channel,
            sent_by_user_id=user.id if message_type == MessageType.OUTGOING else None,
            sender_name=data.get('sender_name'),
            sender_email=data.get('sender_email'),
            sender_phone=data.get('sender_phone'),
            external_id=data.get('external_id'),
            metadata=data.get('metadata')
        )
        
        db.session.add(conversation)
        
        # Actualizar estado del lead
        if message_type == MessageType.OUTGOING:
            lead.last_contacted_at = datetime.utcnow()
            if lead.status == LeadStatus.NEW:
                lead.status = LeadStatus.CONTACTED
        
        db.session.commit()
        
        return {
            'message': 'Conversation added successfully',
            'conversation': conversation.to_dict()
        }, 201
        
    except Exception as e:
        db.session.rollback()
        return {'error': 'Failed to add conversation'}, 500

@leads_bp.route('/dashboard', methods=['GET'])
@jwt_required()
def get_dashboard_stats():
    """Obtener estadísticas para el dashboard"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return {'error': 'User not found'}, 404
        
        # Filtros por usuario si no es admin
        base_query = Lead.query
        if user.role.value != 'admin':
            base_query = base_query.filter(
                or_(
                    Lead.assigned_agent_id == user.id,
                    Lead.assigned_agent_id.is_(None)
                )
            )
        
        # Estadísticas generales
        total_leads = base_query.count()
        new_leads = base_query.filter(Lead.status == LeadStatus.NEW).count()
        contacted_leads = base_query.filter(Lead.status == LeadStatus.CONTACTED).count()
        qualified_leads = base_query.filter(Lead.status == LeadStatus.QUALIFIED).count()
        closed_won = base_query.filter(Lead.status == LeadStatus.CLOSED_WON).count()
        
        # Leads por urgencia
        urgent_leads = base_query.filter(Lead.urgency == LeadUrgency.URGENT).count()
        high_leads = base_query.filter(Lead.urgency == LeadUrgency.HIGH).count()
        medium_leads = base_query.filter(Lead.urgency == LeadUrgency.MEDIUM).count()
        low_leads = base_query.filter(Lead.urgency == LeadUrgency.LOW).count()
        
        # Leads por canal
        channel_stats = {}
        for channel in LeadChannel:
            count = base_query.filter(Lead.channel == channel).count()
            channel_stats[channel.value] = count
        
        # Leads que necesitan seguimiento
        needs_follow_up = base_query.filter(
            and_(
                Lead.next_follow_up_at <= datetime.utcnow(),
                Lead.status.notin_([LeadStatus.CLOSED_WON, LeadStatus.CLOSED_LOST])
            )
        ).count()
        
        # Leads recientes (últimas 24 horas)
        yesterday = datetime.utcnow() - timedelta(days=1)
        recent_leads = base_query.filter(Lead.created_at >= yesterday).count()
        
        return {
            'stats': {
                'total_leads': total_leads,
                'new_leads': new_leads,
                'contacted_leads': contacted_leads,
                'qualified_leads': qualified_leads,
                'closed_won': closed_won,
                'conversion_rate': round((closed_won / total_leads * 100) if total_leads > 0 else 0, 2)
            },
            'urgency_stats': {
                'urgent': urgent_leads,
                'high': high_leads,
                'medium': medium_leads,
                'low': low_leads
            },
            'channel_stats': channel_stats,
            'alerts': {
                'needs_follow_up': needs_follow_up,
                'recent_leads': recent_leads
            }
        }
        
    except Exception as e:
        return {'error': 'Failed to get dashboard stats'}, 500