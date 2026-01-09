#!/usr/bin/env python3
"""
Script para crear usuario administrador inicial
"""

from app import create_app, db
from app.models import User

def create_admin_user():
    app = create_app()
    
    with app.app_context():
        # Verificar si ya existe un admin
        existing_admin = User.query.filter_by(email='admin@leads-ai.com').first()
        
        if existing_admin:
            print('❌ El usuario admin@leads-ai.com ya existe')
            print(f'   Rol: {existing_admin.role}')
            print(f'   Nombre: {existing_admin.full_name}')
            return
        
        # Crear nuevo administrador
        admin = User(
            email='admin@leads-ai.com',
            full_name='Administrador',
            role='admin'
        )
        admin.set_password('admin123')
        
        db.session.add(admin)
        db.session.commit()
        
        print('✅ Usuario administrador creado exitosamente!')
        print('')
        print('📧 Email:    admin@leads-ai.com')
        print('🔑 Password: admin123')
        print('')
        print('⚠️  IMPORTANTE: Cambia la contraseña después de iniciar sesión')
        print('   Ve a: Perfil > Cambiar Contraseña')

if __name__ == '__main__':
    create_admin_user()
