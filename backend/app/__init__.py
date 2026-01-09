from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate

from app.models import db
from config import config

def create_app(config_name='default'):
    """Factory para crear la aplicación Flask"""
    app = Flask(__name__)
    
    # Configuración
    app.config.from_object(config[config_name])
    
    # Inicializar extensiones
    db.init_app(app)
    migrate = Migrate(app, db)
    jwt = JWTManager(app)
    
    # Configurar CORS
    CORS(app, origins=app.config.get('CORS_ORIGINS', ['*']))
    
    # Registrar blueprints
    from app.routes.users import users_bp
    from app.routes.leads import leads_bp  
    from app.routes.ai import ai_bp
    from app.routes.whatsapp_config import whatsapp_config_bp
    
    app.register_blueprint(users_bp, url_prefix='/api/users')
    app.register_blueprint(leads_bp, url_prefix='/api/leads')
    app.register_blueprint(ai_bp, url_prefix='/api/ai')
    app.register_blueprint(whatsapp_config_bp, url_prefix='/api/whatsapp-config')
    
    # Endpoint de salud
    @app.route('/api/health')
    def health():
        return {'status': 'healthy', 'message': 'Leads AI API is running'}
    
    # Manejo de errores
    @app.errorhandler(404)
    def not_found(error):
        return {'error': 'Resource not found'}, 404
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return {'error': 'Internal server error'}, 500
    
    # JWT Error handlers
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return {'error': 'Token has expired'}, 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return {'error': 'Invalid token'}, 401
    
    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return {'error': 'Authorization token is required'}, 401
    
    return app