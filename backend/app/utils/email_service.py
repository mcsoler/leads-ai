import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import List, Dict, Any, Optional
from celery import shared_task
import requests
from datetime import datetime

from app.models import Lead, Conversation, MessageType, LeadChannel
from app.utils.classification_ai import generate_auto_response

class EmailService:
    """Servicio para envío de correos electrónicos"""
    
    def __init__(self):
        self.smtp_server = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
        self.smtp_port = int(os.environ.get('MAIL_PORT', '587'))
        self.use_tls = os.environ.get('MAIL_USE_TLS', 'True').lower() == 'true'
        self.username = os.environ.get('MAIL_USERNAME')
        self.password = os.environ.get('MAIL_PASSWORD')
        self.default_sender = os.environ.get('MAIL_DEFAULT_SENDER', self.username)
        
    def send_email(self, 
                   to_email: str, 
                   subject: str, 
                   body: str, 
                   html_body: Optional[str] = None,
                   from_email: Optional[str] = None,
                   attachments: Optional[List[Dict[str, Any]]] = None) -> bool:
        """
        Enviar correo electrónico
        
        Args:
            to_email: Email del destinatario
            subject: Asunto del correo
            body: Cuerpo del correo en texto plano
            html_body: Cuerpo del correo en HTML (opcional)
            from_email: Email del remitente (opcional)
            attachments: Lista de archivos adjuntos (opcional)
            
        Returns:
            bool: True si se envió correctamente
        """
        
        if not self.username or not self.password:
            print("Error: MAIL_USERNAME or MAIL_PASSWORD not configured")
            return False
        
        try:
            # Crear mensaje
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = from_email or self.default_sender
            msg['To'] = to_email
            
            # Agregar cuerpo en texto plano
            text_part = MIMEText(body, 'plain', 'utf-8')
            msg.attach(text_part)
            
            # Agregar cuerpo en HTML si se proporciona
            if html_body:
                html_part = MIMEText(html_body, 'html', 'utf-8')
                msg.attach(html_part)
            
            # Agregar archivos adjuntos si se proporcionan
            if attachments:
                for attachment in attachments:
                    self._add_attachment(msg, attachment)
            
            # Conectar y enviar
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls()
                server.login(self.username, self.password)
                server.send_message(msg)
            
            print(f"Email enviado exitosamente a {to_email}")
            return True
            
        except Exception as e:
            print(f"Error enviando email a {to_email}: {e}")
            return False
    
    def _add_attachment(self, msg: MIMEMultipart, attachment: Dict[str, Any]):
        """Agregar archivo adjunto al mensaje"""
        try:
            # attachment debe tener: {'filename': str, 'content': bytes, 'mimetype': str}
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(attachment['content'])
            encoders.encode_base64(part)
            part.add_header(
                'Content-Disposition',
                f'attachment; filename= {attachment["filename"]}'
            )
            msg.attach(part)
        except Exception as e:
            print(f"Error agregando archivo adjunto {attachment.get('filename', 'unknown')}: {e}")

# Instancia global del servicio
email_service = EmailService()

def generate_welcome_email_content(lead: Dict[str, Any]) -> tuple[str, str, str]:
    """Generar contenido de email de bienvenida"""
    
    name = lead.get('first_name', 'Cliente')
    property_type = lead.get('property_type', 'propiedad')
    location = lead.get('location', 'la zona que nos indicaste')
    
    subject = f"¡Bienvenido {name}! - Confirmamos tu consulta inmobiliaria"
    
    # Generar respuesta con IA o plantilla
    try:
        body = generate_auto_response(lead, 'welcome')
    except Exception:
        body = f"""Estimado/a {name},

¡Gracias por contactarnos!

Hemos recibido tu consulta sobre {property_type} en {location} y queremos asegurarte que nuestro equipo especializado está trabajando para encontrar las mejores opciones que se ajusten a tus necesidades.

Dentro de las próximas 24 horas, uno de nuestros agentes se comunicará contigo para:
• Conocer mejor tus preferencias específicas
• Presentarte opciones exclusivas disponibles
• Programar visitas a las propiedades más interesantes
• Resolver cualquier duda que puedas tener

Mientras tanto, puedes contactarnos directamente si tienes alguna pregunta urgente.

¡Estamos emocionados de ayudarte a encontrar tu propiedad ideal!

Saludos cordiales,
Equipo de Ventas Inmobiliarias"""

    # Versión HTML
    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #2c5aa0;">¡Bienvenido {name}!</h2>
                
                <p>¡Gracias por contactarnos!</p>
                
                <p>Hemos recibido tu consulta sobre <strong>{property_type}</strong> en <strong>{location}</strong> y queremos asegurarte que nuestro equipo especializado está trabajando para encontrar las mejores opciones que se ajusten a tus necesidades.</p>
                
                <div style="background-color: #f8f9fa; padding: 15px; border-left: 4px solid #2c5aa0; margin: 20px 0;">
                    <h3 style="margin-top: 0;">Próximos pasos:</h3>
                    <ul>
                        <li>Conocer mejor tus preferencias específicas</li>
                        <li>Presentarte opciones exclusivas disponibles</li>
                        <li>Programar visitas a las propiedades más interesantes</li>
                        <li>Resolver cualquier duda que puedas tener</li>
                    </ul>
                </div>
                
                <p>Dentro de las próximas <strong>24 horas</strong>, uno de nuestros agentes se comunicará contigo.</p>
                
                <p>Mientras tanto, puedes contactarnos directamente si tienes alguna pregunta urgente.</p>
                
                <p style="margin-top: 30px;">¡Estamos emocionados de ayudarte a encontrar tu propiedad ideal!</p>
                
                <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
                
                <p style="color: #666; font-size: 14px;">
                    Saludos cordiales,<br>
                    <strong>Equipo de Ventas Inmobiliarias</strong>
                </p>
            </div>
        </body>
    </html>
    """
    
    return subject, body, html_body

def generate_follow_up_email_content(lead: Dict[str, Any], context: str = '') -> tuple[str, str, str]:
    """Generar contenido de email de seguimiento"""
    
    name = lead.get('first_name', 'Cliente')
    property_type = lead.get('property_type', 'propiedad')
    
    subject = f"Seguimiento de tu búsqueda - {name}"
    
    # Generar respuesta con IA o plantilla
    try:
        body = generate_auto_response(lead, 'follow_up', context)
    except Exception:
        body = f"""Estimado/a {name},

Espero que te encuentres muy bien.

Quería hacer un seguimiento de tu búsqueda de {property_type} para conocer cómo va el proceso y si podemos ayudarte con alguna información adicional.

{context if context else ''}

¿Has tenido oportunidad de revisar las opciones que te hemos presentado? Me encantaría conocer tus impresiones y ayudarte con cualquier pregunta que tengas.

Si te parece conveniente, podríamos coordinar una llamada o reunión esta semana para revisar juntos:
• Nuevas propiedades que han llegado al mercado
• Opciones que se ajusten mejor a tu presupuesto
• Programar visitas a las propiedades más interesantes

No dudes en contactarme directamente si prefieres hablar por teléfono.

Saludos cordiales,
Equipo de Ventas Inmobiliarias"""

    # Versión HTML
    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #2c5aa0;">Seguimiento de tu búsqueda</h2>
                
                <p>Estimado/a <strong>{name}</strong>,</p>
                
                <p>Espero que te encuentres muy bien.</p>
                
                <p>Quería hacer un seguimiento de tu búsqueda de <strong>{property_type}</strong> para conocer cómo va el proceso y si podemos ayudarte con alguna información adicional.</p>
                
                {f'<div style="background-color: #f8f9fa; padding: 15px; border-radius: 5px; margin: 15px 0;"><p>{context}</p></div>' if context else ''}
                
                <p>¿Has tenido oportunidad de revisar las opciones que te hemos presentado? Me encantaría conocer tus impresiones y ayudarte con cualquier pregunta que tengas.</p>
                
                <div style="background-color: #e3f2fd; padding: 15px; border-radius: 5px; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #1976d2;">¿Te parece si coordinamos una reunión?</h3>
                    <p style="margin-bottom: 0;">Podríamos revisar juntos:</p>
                    <ul style="margin-bottom: 0;">
                        <li>Nuevas propiedades que han llegado al mercado</li>
                        <li>Opciones que se ajusten mejor a tu presupuesto</li>
                        <li>Programar visitas a las propiedades más interesantes</li>
                    </ul>
                </div>
                
                <p>No dudes en contactarme directamente si prefieres hablar por teléfono.</p>
                
                <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
                
                <p style="color: #666; font-size: 14px;">
                    Saludos cordiales,<br>
                    <strong>Equipo de Ventas Inmobiliarias</strong>
                </p>
            </div>
        </body>
    </html>
    """
    
    return subject, body, html_body

@shared_task(bind=True, max_retries=3)
def send_welcome_email(self, lead_id: int) -> Dict[str, Any]:
    """
    Tarea de Celery para enviar email de bienvenida
    
    Args:
        lead_id: ID del lead
        
    Returns:
        Dict con resultado de la operación
    """
    
    try:
        # Importar dentro de la tarea para evitar import circular
        from app import create_app
        from app.models import db
        
        app = create_app()
        
        with app.app_context():
            lead = Lead.query.get(lead_id)
            
            if not lead:
                return {'success': False, 'error': 'Lead not found'}
            
            # Generar contenido del email
            subject, body, html_body = generate_welcome_email_content(lead.to_dict())
            
            # Enviar email
            success = email_service.send_email(
                to_email=lead.email,
                subject=subject,
                body=body,
                html_body=html_body
            )
            
            if success:
                # Registrar conversación
                conversation = Conversation(
                    lead_id=lead_id,
                    message_type=MessageType.AUTOMATED,
                    content=f"Email de bienvenida enviado: {subject}",
                    channel=LeadChannel.WEB_FORM,
                    sender_name="Sistema Automatizado",
                    metadata={'email_type': 'welcome', 'subject': subject}
                )
                
                db.session.add(conversation)
                db.session.commit()
                
                return {
                    'success': True, 
                    'message': f'Welcome email sent to {lead.email}',
                    'lead_id': lead_id
                }
            else:
                return {
                    'success': False, 
                    'error': 'Failed to send email',
                    'lead_id': lead_id
                }
                
    except Exception as e:
        # Reintentar en caso de error
        if self.request.retries < self.max_retries:
            raise self.retry(countdown=60 * (self.request.retries + 1))
        
        return {
            'success': False, 
            'error': str(e),
            'lead_id': lead_id,
            'final_attempt': True
        }

@shared_task(bind=True, max_retries=3)
def send_follow_up_email(self, lead_id: int, context: str = '') -> Dict[str, Any]:
    """
    Tarea de Celery para enviar email de seguimiento
    
    Args:
        lead_id: ID del lead
        context: Contexto adicional para el seguimiento
        
    Returns:
        Dict con resultado de la operación
    """
    
    try:
        from app import create_app
        from app.models import db
        
        app = create_app()
        
        with app.app_context():
            lead = Lead.query.get(lead_id)
            
            if not lead:
                return {'success': False, 'error': 'Lead not found'}
            
            # Generar contenido del email
            subject, body, html_body = generate_follow_up_email_content(lead.to_dict(), context)
            
            # Enviar email
            success = email_service.send_email(
                to_email=lead.email,
                subject=subject,
                body=body,
                html_body=html_body
            )
            
            if success:
                # Registrar conversación
                conversation = Conversation(
                    lead_id=lead_id,
                    message_type=MessageType.AUTOMATED,
                    content=f"Email de seguimiento enviado: {subject}",
                    channel=LeadChannel.WEB_FORM,
                    sender_name="Sistema Automatizado",
                    metadata={'email_type': 'follow_up', 'subject': subject, 'context': context}
                )
                
                db.session.add(conversation)
                
                # Actualizar fecha de último contacto
                lead.last_contacted_at = datetime.utcnow()
                
                db.session.commit()
                
                return {
                    'success': True, 
                    'message': f'Follow-up email sent to {lead.email}',
                    'lead_id': lead_id
                }
            else:
                return {
                    'success': False, 
                    'error': 'Failed to send email',
                    'lead_id': lead_id
                }
                
    except Exception as e:
        if self.request.retries < self.max_retries:
            raise self.retry(countdown=60 * (self.request.retries + 1))
        
        return {
            'success': False, 
            'error': str(e),
            'lead_id': lead_id,
            'final_attempt': True
        }

@shared_task
def send_bulk_emails(lead_ids: List[int], email_type: str, context: str = '') -> Dict[str, Any]:
    """
    Enviar emails en lote a múltiples leads
    
    Args:
        lead_ids: Lista de IDs de leads
        email_type: Tipo de email ('welcome', 'follow_up', 'custom')
        context: Contexto adicional
        
    Returns:
        Dict con resultados de la operación
    """
    
    results = []
    
    for lead_id in lead_ids:
        try:
            if email_type == 'welcome':
                result = send_welcome_email.delay(lead_id)
            elif email_type == 'follow_up':
                result = send_follow_up_email.delay(lead_id, context)
            else:
                results.append({
                    'lead_id': lead_id,
                    'success': False,
                    'error': 'Invalid email type'
                })
                continue
            
            results.append({
                'lead_id': lead_id,
                'success': True,
                'task_id': result.id
            })
            
        except Exception as e:
            results.append({
                'lead_id': lead_id,
                'success': False,
                'error': str(e)
            })
    
    successful = len([r for r in results if r['success']])
    
    return {
        'total_processed': len(lead_ids),
        'successful': successful,
        'failed': len(lead_ids) - successful,
        'results': results
    }

def send_custom_email(lead_id: int, subject: str, body: str, html_body: Optional[str] = None) -> bool:
    """
    Enviar email personalizado a un lead específico
    
    Args:
        lead_id: ID del lead
        subject: Asunto del email
        body: Cuerpo del email
        html_body: Cuerpo en HTML (opcional)
        
    Returns:
        bool: True si se envió correctamente
    """
    
    try:
        from app import create_app
        from app.models import db
        
        app = create_app()
        
        with app.app_context():
            lead = Lead.query.get(lead_id)
            
            if not lead:
                return False
            
            # Enviar email
            success = email_service.send_email(
                to_email=lead.email,
                subject=subject,
                body=body,
                html_body=html_body
            )
            
            if success:
                # Registrar conversación
                conversation = Conversation(
                    lead_id=lead_id,
                    message_type=MessageType.OUTGOING,
                    content=f"Email personalizado enviado: {subject}\n\n{body}",
                    channel=LeadChannel.WEB_FORM,
                    sender_name="Agente",
                    metadata={'email_type': 'custom', 'subject': subject}
                )
                
                db.session.add(conversation)
                
                # Actualizar fecha de último contacto
                lead.last_contacted_at = datetime.utcnow()
                
                db.session.commit()
            
            return success
            
    except Exception as e:
        print(f"Error enviando email personalizado: {e}")
        return False