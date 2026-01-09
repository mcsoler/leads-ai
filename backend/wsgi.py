import os
from app import create_app

# Determinar el entorno
config_name = os.environ.get('FLASK_CONFIG', 'development')

# Crear la aplicación
app = create_app(config_name)

if __name__ == '__main__':
    # Configuración para desarrollo
    debug = config_name == 'development'
    port = int(os.environ.get('PORT', 5000))
    host = os.environ.get('HOST', '0.0.0.0')
    
    app.run(
        debug=debug,
        host=host,
        port=port
    )