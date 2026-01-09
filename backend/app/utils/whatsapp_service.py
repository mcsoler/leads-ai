import os
import requests
from typing import Dict, Any, List, Optional
from celery import shared_task
from datetime import datetime
import json

from app.models import Lead, Conversation, MessageType, LeadChannel
from app.utils.classification_ai import generate_auto_response

class WhatsAppService:
    """Servicio para integración con WhatsApp Business API"""
    
    def __init__(self):
        self.access_token = os.environ.get('WHATSAPP_TOKEN')
        self.phone_number_id = os.environ.get('WHATSAPP_PHONE_NUMBER_ID')
        self.verify_token = os.environ.get('WHATSAPP_VERIFY_TOKEN')
        self.base_url = f"https://graph.facebook.com/v18.0/{self.phone_number_id}"
        
    def is_configured(self) -> bool:
        """Verificar si WhatsApp está configurado"""
        return bool(self.access_token and self.phone_number_id)
    
    def send_message(self, to_phone: str, message: str, message_type: str = 'text') -> Dict[str, Any]:
        """
        Enviar mensaje de WhatsApp
        
        Args:
            to_phone: Número de teléfono del destinatario (formato internacional)
            message: Contenido del mensaje
            message_type: Tipo de mensaje ('text', 'template')
            
        Returns:
            Dict con resultado de la operación
        """
        
        if not self.is_configured():
            return {'success': False, 'error': 'WhatsApp not configured'}
        
        # Limpiar número de teléfono
        clean_phone = self._clean_phone_number(to_phone)
        if not clean_phone:
            return {'success': False, 'error': 'Invalid phone number'}
        
        url = f"{self.base_url}/messages"
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
        # Preparar payload según el tipo de mensaje
        if message_type == 'template':
            payload = self._prepare_template_message(clean_phone, message)
        else:
            payload = {
                'messaging_product': 'whatsapp',
                'recipient_type': 'individual',
                'to': clean_phone,
                'type': 'text',
                'text': {'body': message}
            }
        
        try:
            response = requests.post(url, headers=headers, json=payload)
            response_data = response.json()
            
            if response.status_code == 200:
                return {
                    'success': True,
                    'message_id': response_data.get('messages', [{}])[0].get('id'),
                    'phone': clean_phone,
                    'response': response_data
                }
            else:
                return {
                    'success': False,
                    'error': response_data.get('error', {}).get('message', 'Unknown error'),
                    'error_code': response_data.get('error', {}).get('code'),
                    'response': response_data
                }
                
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def send_template_message(self, to_phone: str, template_name: str, parameters: List[str] = None) -> Dict[str, Any]:
        """
        Enviar mensaje plantilla de WhatsApp
        
        Args:
            to_phone: Número de teléfono del destinatario
            template_name: Nombre de la plantilla aprobada
            parameters: Parámetros para la plantilla
            
        Returns:
            Dict con resultado de la operación
        """
        
        if not self.is_configured():
            return {'success': False, 'error': 'WhatsApp not configured'}
        
        clean_phone = self._clean_phone_number(to_phone)
        if not clean_phone:
            return {'success': False, 'error': 'Invalid phone number'}
        
        url = f"{self.base_url}/messages"
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
        # Preparar componentes de la plantilla
        components = []
        if parameters:
            components.append({
                'type': 'body',
                'parameters': [{'type': 'text', 'text': param} for param in parameters]
            })
        
        payload = {
            'messaging_product': 'whatsapp',
            'recipient_type': 'individual',
            'to': clean_phone,
            'type': 'template',
            'template': {
                'name': template_name,
                'language': {'code': 'es'},
                'components': components
            }
        }
        
        try:
            response = requests.post(url, headers=headers, json=payload)
            response_data = response.json()
            
            if response.status_code == 200:
                return {
                    'success': True,
                    'message_id': response_data.get('messages', [{}])[0].get('id'),
                    'phone': clean_phone,
                    'template_name': template_name,
                    'response': response_data
                }
            else:
                return {
                    'success': False,
                    'error': response_data.get('error', {}).get('message', 'Unknown error'),
                    'error_code': response_data.get('error', {}).get('code'),
                    'response': response_data
                }
                
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _clean_phone_number(self, phone: str) -> Optional[str]:
        """Limpiar y formatear número de teléfono"""
        if not phone:
            return None
        
        # Remover caracteres no numéricos
        clean = ''.join(filter(str.isdigit, phone))
        
        # Agregar código de país si no lo tiene (asumir México +52)
        if len(clean) == 10:
            clean = '52' + clean
        elif len(clean) == 11 and clean.startswith('1'):
            clean = '52' + clean[1:]
        elif not clean.startswith('52') and len(clean) >= 10:
            clean = '52' + clean[-10:]
        
        # Validar longitud
        if len(clean) >= 12 and len(clean) <= 15:
            return clean
        
        return None
    
    def _prepare_template_message(self, phone: str, template_info: str) -> Dict[str, Any]:
        """Preparar mensaje de plantilla (implementación básica)"""
        return {
            'messaging_product': 'whatsapp',
            'recipient_type': 'individual',
            'to': phone,
            'type': 'text',
            'text': {'body': template_info}
        }
    
    def verify_webhook(self, mode: str, token: str, challenge: str) -> Optional[str]:
        """
        Verificar webhook de WhatsApp
        
        Args:
            mode: Modo de verificación
            token: Token de verificación
            challenge: Challenge de Facebook
            
        Returns:
            Challenge si la verificación es exitosa
        """
        
        if mode == 'subscribe' and token == self.verify_token:
            return challenge
        return None
    
    def process_webhook_message(self, webhook_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Procesar mensajes entrantes del webhook
        
        Args:
            webhook_data: Datos del webhook de WhatsApp
            
        Returns:
            Lista de mensajes procesados
        """
        
        processed_messages = []
        
        try:
            entry = webhook_data.get('entry', [])
            
            for entry_item in entry:
                changes = entry_item.get('changes', [])
                
                for change in changes:
                    value = change.get('value', {})
                    messages = value.get('messages', [])
                    
                    for message in messages:
                        processed_msg = self._process_individual_message(message, value)
                        if processed_msg:
                            processed_messages.append(processed_msg)
            
        except Exception as e:
            print(f"Error processing WhatsApp webhook: {e}")
        
        return processed_messages
    
    def _process_individual_message(self, message: Dict[str, Any], value: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Procesar mensaje individual"""
        
        try:
            msg_id = message.get('id')
            msg_type = message.get('type')
            from_phone = message.get('from')
            timestamp = message.get('timestamp')
            
            # Obtener contenido según el tipo de mensaje
            content = ''
            if msg_type == 'text':
                content = message.get('text', {}).get('body', '')
            elif msg_type == 'image':
                content = '[Imagen enviada]'
            elif msg_type == 'document':
                content = '[Documento enviado]'
            elif msg_type == 'audio':
                content = '[Audio enviado]'
            else:
                content = f'[Mensaje de tipo {msg_type}]'
            
            # Obtener información del contacto
            contacts = value.get('contacts', [])
            contact_name = ''
            if contacts:
                profile = contacts[0].get('profile', {})
                contact_name = profile.get('name', '')
            
            return {
                'id': msg_id,
                'type': msg_type,
                'from_phone': from_phone,
                'contact_name': contact_name,
                'content': content,
                'timestamp': timestamp
            }
            
        except Exception as e:
            print(f"Error processing individual message: {e}")
            return None

# Instancia global del servicio
whatsapp_service = WhatsAppService()

@shared_task(bind=True, max_retries=3)
def send_whatsapp_message(self, lead_id: int, message: str, message_type: str = 'text') -> Dict[str, Any]:
    """
    Tarea de Celery para enviar mensaje de WhatsApp
    
    Args:
        lead_id: ID del lead
        message: Contenido del mensaje
        message_type: Tipo de mensaje
        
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
            
            if not lead.phone:
                return {'success': False, 'error': 'Lead has no phone number'}
            
            # Enviar mensaje
            result = whatsapp_service.send_message(lead.phone, message, message_type)
            
            if result['success']:
                # Registrar conversación
                conversation = Conversation(
                    lead_id=lead_id,
                    message_type=MessageType.OUTGOING,
                    content=message,
                    channel=LeadChannel.WHATSAPP,
                    sender_name="Sistema WhatsApp",
                    external_id=result.get('message_id'),
                    metadata={
                        'whatsapp_result': result,
                        'phone_number': result.get('phone')
                    }
                )
                
                db.session.add(conversation)
                
                # Actualizar fecha de último contacto
                lead.last_contacted_at = datetime.utcnow()
                
                db.session.commit()
                
                return {
                    'success': True,
                    'message': f'WhatsApp message sent to {lead.phone}',
                    'lead_id': lead_id,
                    'message_id': result.get('message_id')
                }
            else:
                return {
                    'success': False,
                    'error': result.get('error'),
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
def send_whatsapp_welcome_message(lead_id: int) -> Dict[str, Any]:
    """Enviar mensaje de bienvenida por WhatsApp"""
    
    try:
        from app import create_app
        
        app = create_app()
        
        with app.app_context():
            lead = Lead.query.get(lead_id)
            
            if not lead or not lead.phone:
                return {'success': False, 'error': 'Lead not found or no phone'}
            
            # Generar mensaje personalizado
            try:
                message = generate_auto_response(lead.to_dict(), 'welcome')
            except Exception:
                name = lead.first_name or 'Cliente'
                message = f"""¡Hola {name}! 👋

Gracias por tu interés en nuestros servicios inmobiliarios.

Hemos recibido tu consulta y pronto uno de nuestros agentes se comunicará contigo para ayudarte a encontrar la propiedad perfecta.

¿Tienes alguna pregunta específica mientras tanto?"""
            
            # Enviar mensaje
            return send_whatsapp_message.delay(lead_id, message)
            
    except Exception as e:
        return {'success': False, 'error': str(e)}

def process_incoming_whatsapp_message(message_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Procesar mensaje entrante de WhatsApp y crear/actualizar lead
    
    Args:
        message_data: Datos del mensaje procesado
        
    Returns:
        Dict con resultado del procesamiento
    """
    
    try:
        from app import create_app
        from app.models import db
        from app.utils.classification_ai import classify_lead_urgency
        
        app = create_app()
        
        with app.app_context():
            phone = message_data.get('from_phone')
            content = message_data.get('content', '')
            contact_name = message_data.get('contact_name', '')
            external_id = message_data.get('id')
            
            # Buscar lead existente por teléfono
            lead = Lead.query.filter_by(phone=phone).first()
            
            if not lead:
                # Crear nuevo lead desde WhatsApp
                names = contact_name.split(' ', 1) if contact_name else ['Cliente', '']
                first_name = names[0] or 'Cliente'
                last_name = names[1] if len(names) > 1 else ''
                
                lead = Lead(
                    first_name=first_name,
                    last_name=last_name,
                    email=f'whatsapp_{phone}@placeholder.com',  # Email temporal
                    phone=phone,
                    channel=LeadChannel.WHATSAPP,
                    message=content,
                    raw_data={
                        'source': 'whatsapp_incoming',
                        'contact_name': contact_name,
                        'message_data': message_data
                    }
                )
                
                # Clasificar urgencia si hay contenido
                if content:
                    try:
                        urgency, classification = classify_lead_urgency(content, {
                            'channel': 'whatsapp',
                            'phone': phone
                        })
                        lead.urgency = urgency
                        lead.ai_classification = classification
                    except Exception as e:
                        print(f"Error en clasificación IA: {e}")
                
                db.session.add(lead)
                db.session.flush()  # Para obtener el ID
                
                is_new_lead = True
            else:
                is_new_lead = False
            
            # Registrar conversación
            conversation = Conversation(
                lead_id=lead.id,
                message_type=MessageType.INCOMING,
                content=content,
                channel=LeadChannel.WHATSAPP,
                sender_name=contact_name or f"WhatsApp {phone}",
                sender_phone=phone,
                external_id=external_id,
                metadata={'message_data': message_data}
            )
            
            db.session.add(conversation)
            db.session.commit()
            
            return {
                'success': True,
                'lead_id': lead.id,
                'is_new_lead': is_new_lead,
                'conversation_id': conversation.id,
                'message': f'WhatsApp message processed for lead {lead.id}'
            }
            
    except Exception as e:
        return {'success': False, 'error': str(e)}

@shared_task
def send_automated_whatsapp_response(lead_id: int, trigger: str = 'new_message') -> Dict[str, Any]:
    """
    Enviar respuesta automática por WhatsApp basada en el trigger
    
    Args:
        lead_id: ID del lead
        trigger: Trigger que activó la respuesta ('new_message', 'follow_up', etc.)
        
    Returns:
        Dict con resultado de la operación
    """
    
    try:
        from app import create_app
        
        app = create_app()
        
        with app.app_context():
            lead = Lead.query.get(lead_id)
            
            if not lead or not lead.phone:
                return {'success': False, 'error': 'Lead not found or no phone'}
            
            # Generar respuesta según el trigger
            if trigger == 'new_message':
                context = 'Respuesta automática a mensaje recibido'
                message_type = 'response'
            elif trigger == 'follow_up':
                context = 'Seguimiento automático'
                message_type = 'follow_up'
            else:
                context = 'Respuesta automática'
                message_type = 'response'
            
            try:
                message = generate_auto_response(lead.to_dict(), message_type, context)
            except Exception:
                name = lead.first_name or 'Cliente'
                if trigger == 'new_message':
                    message = f"Hola {name}, gracias por tu mensaje. En breve uno de nuestros agentes se comunicará contigo para ayudarte."
                else:
                    message = f"Hola {name}, queremos hacer seguimiento a tu consulta. ¿En qué podemos ayudarte?"
            
            # Enviar mensaje con delay para evitar spam
            result = send_whatsapp_message.apply_async(
                args=[lead_id, message],
                countdown=30  # Esperar 30 segundos antes de enviar
            )
            
            return {
                'success': True,
                'task_id': result.id,
                'message': f'Automated WhatsApp response scheduled for lead {lead_id}'
            }
            
    except Exception as e:
        return {'success': False, 'error': str(e)}

def get_whatsapp_templates() -> List[Dict[str, Any]]:
    """
    Obtener plantillas de WhatsApp disponibles
    
    Returns:
        Lista de plantillas disponibles
    """
    
    if not whatsapp_service.is_configured():
        return []
    
    url = f"https://graph.facebook.com/v18.0/{whatsapp_service.phone_number_id}/message_templates"
    headers = {'Authorization': f'Bearer {whatsapp_service.access_token}'}
    
    try:
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            templates = data.get('data', [])
            
            return [
                {
                    'name': template.get('name'),
                    'status': template.get('status'),
                    'language': template.get('language'),
                    'category': template.get('category'),
                    'components': template.get('components', [])
                }
                for template in templates
            ]
        else:
            print(f"Error fetching WhatsApp templates: {response.status_code}")
            return []
            
    except Exception as e:
        print(f"Error fetching WhatsApp templates: {e}")
        return []