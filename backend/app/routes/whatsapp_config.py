"""
Rutas API para configuración de WhatsApp Business
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import User, SystemConfig, UserRole
from functools import wraps
import json

whatsapp_config_bp = Blueprint('whatsapp_config', __name__)

def admin_required(fn):
    """Decorator para requerir rol de administrador"""
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        
        if not user or user.role != UserRole.ADMIN:
            return jsonify({'error': 'Admin access required'}), 403
        
        return fn(*args, **kwargs)
    return wrapper


@whatsapp_config_bp.route('/config', methods=['GET'])
@admin_required
def get_whatsapp_config():
    """
    Obtener configuración de WhatsApp Business
    
    Returns:
        JSON con configuración (tokens ofuscados)
    """
    try:
        # Buscar configuraciones de WhatsApp
        access_token_config = SystemConfig.query.filter_by(key='whatsapp_access_token').first()
        phone_number_id_config = SystemConfig.query.filter_by(key='whatsapp_phone_number_id').first()
        verify_token_config = SystemConfig.query.filter_by(key='whatsapp_verify_token').first()
        business_id_config = SystemConfig.query.filter_by(key='whatsapp_business_id').first()
        
        config = {
            'access_token': access_token_config.value if access_token_config else '',
            'phone_number_id': phone_number_id_config.value if phone_number_id_config else '',
            'verify_token': verify_token_config.value if verify_token_config else '',
            'business_id': business_id_config.value if business_id_config else '',
            'is_configured': bool(access_token_config and phone_number_id_config and verify_token_config)
        }
        
        # Ofuscar tokens para seguridad
        if config['access_token']:
            config['access_token'] = config['access_token'][:10] + '...' + config['access_token'][-4:] if len(config['access_token']) > 14 else '***'
        if config['verify_token']:
            config['verify_token'] = config['verify_token'][:6] + '...' + config['verify_token'][-4:] if len(config['verify_token']) > 10 else '***'
        
        return jsonify(config), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@whatsapp_config_bp.route('/config', methods=['POST'])
@admin_required
def update_whatsapp_config():
    """
    Actualizar configuración de WhatsApp Business
    
    Body:
        {
            "access_token": str,
            "phone_number_id": str,
            "verify_token": str,
            "business_id": str (optional)
        }
    
    Returns:
        JSON con resultado de la operación
    """
    try:
        data = request.get_json()
        current_user_id = get_jwt_identity()
        
        # Validar datos requeridos
        if not data.get('access_token') or not data.get('phone_number_id') or not data.get('verify_token'):
            return jsonify({'error': 'access_token, phone_number_id and verify_token are required'}), 400
        
        # Actualizar o crear cada configuración
        configs_to_update = {
            'whatsapp_access_token': {
                'value': data['access_token'],
                'description': 'WhatsApp Business API Access Token',
                'is_encrypted': True
            },
            'whatsapp_phone_number_id': {
                'value': data['phone_number_id'],
                'description': 'WhatsApp Business Phone Number ID',
                'is_encrypted': False
            },
            'whatsapp_verify_token': {
                'value': data['verify_token'],
                'description': 'WhatsApp Webhook Verify Token',
                'is_encrypted': True
            }
        }
        
        # Business ID es opcional
        if data.get('business_id'):
            configs_to_update['whatsapp_business_id'] = {
                'value': data['business_id'],
                'description': 'WhatsApp Business Account ID',
                'is_encrypted': False
            }
        
        # Actualizar cada configuración
        for key, config_data in configs_to_update.items():
            config = SystemConfig.query.filter_by(key=key).first()
            
            if config:
                # Actualizar existente
                config.value = config_data['value']
                config.description = config_data['description']
                config.is_encrypted = config_data['is_encrypted']
                config.updated_by_user_id = current_user_id
            else:
                # Crear nueva
                config = SystemConfig(
                    key=key,
                    value=config_data['value'],
                    description=config_data['description'],
                    is_encrypted=config_data['is_encrypted'],
                    updated_by_user_id=current_user_id
                )
                db.session.add(config)
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'WhatsApp configuration updated successfully'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@whatsapp_config_bp.route('/config/test', methods=['POST'])
@admin_required
def test_whatsapp_connection():
    """
    Probar conexión con WhatsApp Business API
    
    Body:
        {
            "phone_number": str  # Número de prueba
        }
    
    Returns:
        JSON con resultado de la prueba
    """
    try:
        from app.utils.whatsapp_service import WhatsAppService
        
        data = request.get_json()
        phone_number = data.get('phone_number')
        
        if not phone_number:
            return jsonify({'error': 'phone_number is required'}), 400
        
        # Crear instancia del servicio con credenciales de BD
        access_token_config = SystemConfig.query.filter_by(key='whatsapp_access_token').first()
        phone_number_id_config = SystemConfig.query.filter_by(key='whatsapp_phone_number_id').first()
        
        if not access_token_config or not phone_number_id_config:
            return jsonify({'error': 'WhatsApp not configured'}), 400
        
        # Intentar enviar mensaje de prueba
        whatsapp_service = WhatsAppService()
        result = whatsapp_service.send_message(
            to_phone=phone_number,
            message="🤖 Mensaje de prueba desde Leads AI. ¡La configuración de WhatsApp está funcionando correctamente!"
        )
        
        if result.get('success'):
            return jsonify({
                'success': True,
                'message': 'Test message sent successfully',
                'message_id': result.get('message_id')
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': result.get('error', 'Unknown error'),
                'details': result
            }), 400
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@whatsapp_config_bp.route('/webhook/info', methods=['GET'])
@admin_required
def get_webhook_info():
    """
    Obtener información del webhook para configuración en Meta
    
    Returns:
        JSON con URL y token de verificación
    """
    try:
        from flask import request as flask_request
        
        verify_token_config = SystemConfig.query.filter_by(key='whatsapp_verify_token').first()
        
        # Construir URL del webhook
        base_url = flask_request.host_url.rstrip('/')
        webhook_url = f"{base_url}/api/whatsapp/webhook"
        
        return jsonify({
            'webhook_url': webhook_url,
            'verify_token': verify_token_config.value if verify_token_config else 'Not configured',
            'instructions': {
                'step_1': 'Go to Meta for Developers (developers.facebook.com)',
                'step_2': 'Select your app and navigate to WhatsApp > Configuration',
                'step_3': f'Set Callback URL to: {webhook_url}',
                'step_4': 'Set Verify Token to the token configured above',
                'step_5': 'Subscribe to webhooks: messages, messaging_postbacks'
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@whatsapp_config_bp.route('/templates', methods=['GET'])
@admin_required
def get_whatsapp_templates():
    """
    Obtener plantillas de WhatsApp disponibles
    
    Returns:
        JSON con lista de plantillas
    """
    try:
        from app.utils.whatsapp_service import WhatsAppService
        
        whatsapp_service = WhatsAppService()
        
        if not whatsapp_service.is_configured():
            return jsonify({'error': 'WhatsApp not configured'}), 400
        
        # Aquí podrías hacer una llamada a la API de WhatsApp para obtener plantillas
        # Por ahora retornamos plantillas de ejemplo
        templates = [
            {
                'name': 'welcome_message',
                'language': 'es',
                'category': 'TRANSACTIONAL',
                'status': 'APPROVED',
                'components': [
                    {
                        'type': 'BODY',
                        'text': 'Hola {{1}}, gracias por contactarnos. Estamos revisando tu solicitud.'
                    }
                ]
            },
            {
                'name': 'follow_up',
                'language': 'es',
                'category': 'MARKETING',
                'status': 'APPROVED',
                'components': [
                    {
                        'type': 'BODY',
                        'text': 'Hola {{1}}, te contactamos para dar seguimiento a tu interés en {{2}}.'
                    }
                ]
            }
        ]
        
        return jsonify({'templates': templates}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
