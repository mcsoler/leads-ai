from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.models import db, Lead, User, SystemConfig
from app.utils.classification_ai import classify_lead_urgency, generate_auto_response, analyze_sentiment

ai_bp = Blueprint('ai', __name__)

@ai_bp.route('/classify-lead', methods=['POST'])
@jwt_required()
def classify_lead():
    """Clasificar urgencia de un lead manualmente"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return {'error': 'User not found'}, 404
        
        data = request.get_json()
        if not data:
            return {'error': 'No data provided'}, 400
        
        message = data.get('message')
        lead_data = data.get('lead_data', {})
        
        if not message:
            return {'error': 'Message is required'}, 400
        
        # Clasificar con IA
        urgency, classification = classify_lead_urgency(message, lead_data)
        
        return {
            'urgency': urgency,
            'classification': classification,
            'message': 'Lead classified successfully'
        }
        
    except Exception as e:
        return {'error': f'Classification failed: {str(e)}'}, 500

@ai_bp.route('/generate-response', methods=['POST'])
@jwt_required()
def generate_response():
    """Generar respuesta automática para un lead"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return {'error': 'User not found'}, 404
        
        data = request.get_json()
        if not data:
            return {'error': 'No data provided'}, 400
        
        lead_id = data.get('lead_id')
        message_type = data.get('message_type', 'welcome')  # welcome, follow_up, response
        custom_context = data.get('context', '')
        
        if not lead_id:
            return {'error': 'Lead ID is required'}, 400
        
        lead = Lead.query.get_or_404(lead_id)
        
        # Verificar permisos
        if user.role.value != 'admin' and lead.assigned_agent_id and lead.assigned_agent_id != user.id:
            return {'error': 'Access denied'}, 403
        
        # Generar respuesta
        response = generate_auto_response(
            lead=lead.to_dict(),
            message_type=message_type,
            context=custom_context
        )
        
        return {
            'response': response,
            'message': 'Response generated successfully'
        }
        
    except Exception as e:
        return {'error': f'Response generation failed: {str(e)}'}, 500

@ai_bp.route('/analyze-sentiment', methods=['POST'])
@jwt_required()
def analyze_message_sentiment():
    """Analizar sentimiento de un mensaje"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return {'error': 'User not found'}, 404
        
        data = request.get_json()
        if not data:
            return {'error': 'No data provided'}, 400
        
        message = data.get('message')
        
        if not message:
            return {'error': 'Message is required'}, 400
        
        # Analizar sentimiento
        sentiment_result = analyze_sentiment(message)
        
        return {
            'sentiment': sentiment_result,
            'message': 'Sentiment analyzed successfully'
        }
        
    except Exception as e:
        return {'error': f'Sentiment analysis failed: {str(e)}'}, 500

@ai_bp.route('/bulk-classify', methods=['POST'])
@jwt_required()
def bulk_classify_leads():
    """Clasificar múltiples leads en lote"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user or user.role.value != 'admin':
            return {'error': 'Admin access required'}, 403
        
        data = request.get_json()
        if not data:
            return {'error': 'No data provided'}, 400
        
        lead_ids = data.get('lead_ids', [])
        
        if not lead_ids:
            return {'error': 'Lead IDs are required'}, 400
        
        results = []
        updated_count = 0
        
        for lead_id in lead_ids:
            try:
                lead = Lead.query.get(lead_id)
                if not lead:
                    results.append({
                        'lead_id': lead_id,
                        'status': 'error',
                        'message': 'Lead not found'
                    })
                    continue
                
                if not lead.message:
                    results.append({
                        'lead_id': lead_id,
                        'status': 'skipped',
                        'message': 'No message to classify'
                    })
                    continue
                
                # Clasificar
                urgency, classification = classify_lead_urgency(lead.message, lead.to_dict())
                
                # Actualizar lead
                lead.urgency = urgency
                lead.ai_classification = classification
                
                results.append({
                    'lead_id': lead_id,
                    'status': 'success',
                    'urgency': urgency,
                    'classification': classification
                })
                updated_count += 1
                
            except Exception as e:
                results.append({
                    'lead_id': lead_id,
                    'status': 'error',
                    'message': str(e)
                })
        
        db.session.commit()
        
        return {
            'message': f'Bulk classification completed. Updated {updated_count} leads.',
            'results': results,
            'updated_count': updated_count,
            'total_processed': len(lead_ids)
        }
        
    except Exception as e:
        db.session.rollback()
        return {'error': f'Bulk classification failed: {str(e)}'}, 500

@ai_bp.route('/config', methods=['GET'])
@jwt_required()
def get_ai_config():
    """Obtener configuración de IA"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user or user.role.value != 'admin':
            return {'error': 'Admin access required'}, 403
        
        # Obtener configuraciones de IA
        ai_configs = SystemConfig.query.filter(
            SystemConfig.key.like('ai_%')
        ).all()
        
        config_dict = {}
        for config in ai_configs:
            config_dict[config.key] = {
                'value': config.value if not config.is_encrypted else '***',
                'description': config.description,
                'is_encrypted': config.is_encrypted
            }
        
        return {
            'config': config_dict,
            'message': 'AI configuration retrieved successfully'
        }
        
    except Exception as e:
        return {'error': 'Failed to get AI config'}, 500

@ai_bp.route('/config', methods=['PUT'])
@jwt_required()
def update_ai_config():
    """Actualizar configuración de IA"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user or user.role.value != 'admin':
            return {'error': 'Admin access required'}, 403
        
        data = request.get_json()
        if not data:
            return {'error': 'No data provided'}, 400
        
        updated_configs = []
        
        for key, value in data.items():
            if not key.startswith('ai_'):
                continue
                
            config = SystemConfig.query.filter_by(key=key).first()
            
            if config:
                config.value = value
                config.updated_by_user_id = user.id
            else:
                # Crear nueva configuración
                config = SystemConfig(
                    key=key,
                    value=value,
                    updated_by_user_id=user.id,
                    is_encrypted=key.endswith('_key') or key.endswith('_token')
                )
                db.session.add(config)
            
            updated_configs.append(key)
        
        db.session.commit()
        
        return {
            'message': f'Updated {len(updated_configs)} AI configurations',
            'updated_configs': updated_configs
        }
        
    except Exception as e:
        db.session.rollback()
        return {'error': 'Failed to update AI config'}, 500

@ai_bp.route('/test-connection', methods=['POST'])
@jwt_required()
def test_ai_connection():
    """Probar conexión con API de IA"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user or user.role.value != 'admin':
            return {'error': 'Admin access required'}, 403
        
        data = request.get_json()
        provider = data.get('provider', 'openai')  # openai, claude, gemini
        
        # Mensaje de prueba
        test_message = "Hola, estoy interesado en comprar una casa de 3 habitaciones en zona norte, mi presupuesto es de $200,000"
        
        try:
            urgency, classification = classify_lead_urgency(
                test_message, 
                {'property_type': 'house', 'budget': 200000},
                provider=provider
            )
            
            return {
                'status': 'success',
                'message': 'AI connection successful',
                'test_result': {
                    'input': test_message,
                    'urgency': urgency,
                    'classification': classification
                },
                'provider': provider
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'message': f'AI connection failed: {str(e)}',
                'provider': provider
            }, 400
            
    except Exception as e:
        return {'error': 'Test failed'}, 500

@ai_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_ai_stats():
    """Obtener estadísticas de uso de IA"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return {'error': 'User not found'}, 404
        
        # Estadísticas de clasificación
        total_leads = Lead.query.count()
        classified_leads = Lead.query.filter(Lead.ai_classification.isnot(None)).count()
        
        # Distribución por urgencia
        from app.models import LeadUrgency
        urgency_distribution = {}
        for urgency in LeadUrgency:
            count = Lead.query.filter(Lead.urgency == urgency).count()
            urgency_distribution[urgency.value] = count
        
        # Precisión de clasificación (simulada - en producción vendría de métricas reales)
        classification_accuracy = 85.5  # Porcentaje
        
        return {
            'stats': {
                'total_leads': total_leads,
                'classified_leads': classified_leads,
                'classification_rate': round((classified_leads / total_leads * 100) if total_leads > 0 else 0, 2),
                'urgency_distribution': urgency_distribution,
                'classification_accuracy': classification_accuracy
            },
            'message': 'AI stats retrieved successfully'
        }
        
    except Exception as e:
        return {'error': 'Failed to get AI stats'}, 500