from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, create_access_token
from email_validator import validate_email, EmailNotValidError
from sqlalchemy.exc import IntegrityError

from app.models import db, User, UserRole

users_bp = Blueprint('users', __name__)

@users_bp.route('/register', methods=['POST'])
def register():
    """Registro de nuevo usuario"""
    data = request.get_json()
    
    if not data:
        return {'error': 'No data provided'}, 400
    
    # Validar campos requeridos
    required_fields = ['email', 'password', 'first_name', 'last_name']
    for field in required_fields:
        if not data.get(field):
            return {'error': f'{field} is required'}, 400
    
    # Validar email
    try:
        validate_email(data['email'])
    except EmailNotValidError:
        return {'error': 'Invalid email format'}, 400
    
    # Validar contraseña
    if len(data['password']) < 6:
        return {'error': 'Password must be at least 6 characters long'}, 400
    
    try:
        # Crear nuevo usuario
        user = User(
            email=data['email'].lower().strip(),
            first_name=data['first_name'].strip(),
            last_name=data['last_name'].strip(),
            role=UserRole(data.get('role', 'agent'))
        )
        user.set_password(data['password'])
        
        db.session.add(user)
        db.session.commit()
        
        # Generar token
        access_token = create_access_token(identity=str(user.id))
        
        return {
            'message': 'User created successfully',
            'user': user.to_dict(),
            'access_token': access_token
        }, 201
        
    except IntegrityError:
        db.session.rollback()
        return {'error': 'Email already exists'}, 409
    except ValueError as e:
        db.session.rollback()
        return {'error': str(e)}, 400
    except Exception as e:
        db.session.rollback()
        return {'error': 'Failed to create user'}, 500

@users_bp.route('/login', methods=['POST'])
def login():
    """Inicio de sesión"""
    data = request.get_json()
    
    if not data:
        return {'error': 'No data provided'}, 400
    
    email = data.get('email')
    password = data.get('password')
    
    if not email or not password:
        return {'error': 'Email and password are required'}, 400
    
    try:
        # Buscar usuario
        user = User.query.filter_by(email=email.lower().strip()).first()
        
        if not user or not user.check_password(password):
            return {'error': 'Invalid email or password'}, 401
        
        if not user.is_active:
            return {'error': 'Account is deactivated'}, 401
        
        # Generar token
        access_token = create_access_token(identity=str(user.id))
        
        return {
            'message': 'Login successful',
            'user': user.to_dict(),
            'access_token': access_token
        }
        
    except Exception as e:
        return {'error': 'Login failed'}, 500

@users_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Obtener perfil del usuario actual"""
    try:
        user_id = int(get_jwt_identity())
        user = User.query.get(user_id)
        
        if not user:
            return {'error': 'User not found'}, 404
        
        return {'user': user.to_dict()}
        
    except Exception as e:
        return {'error': 'Failed to get profile'}, 500

@users_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """Actualizar perfil del usuario actual"""
    try:
        user_id = int(get_jwt_identity())
        user = User.query.get(user_id)
        
        if not user:
            return {'error': 'User not found'}, 404
        
        data = request.get_json()
        if not data:
            return {'error': 'No data provided'}, 400
        
        # Actualizar campos permitidos
        allowed_fields = ['first_name', 'last_name']
        for field in allowed_fields:
            if field in data:
                setattr(user, field, data[field].strip())
        
        # Validar y actualizar email si se proporciona
        if 'email' in data:
            try:
                validate_email(data['email'])
                user.email = data['email'].lower().strip()
            except EmailNotValidError:
                return {'error': 'Invalid email format'}, 400
        
        db.session.commit()
        
        return {
            'message': 'Profile updated successfully',
            'user': user.to_dict()
        }
        
    except IntegrityError:
        db.session.rollback()
        return {'error': 'Email already exists'}, 409
    except Exception as e:
        db.session.rollback()
        return {'error': 'Failed to update profile'}, 500

@users_bp.route('/change-password', methods=['PUT'])
@jwt_required()
def change_password():
    """Cambiar contraseña del usuario actual"""
    try:
        user_id = int(get_jwt_identity())
        user = User.query.get(user_id)
        
        if not user:
            return {'error': 'User not found'}, 404
        
        data = request.get_json()
        if not data:
            return {'error': 'No data provided'}, 400
        
        current_password = data.get('current_password')
        new_password = data.get('new_password')
        
        if not current_password or not new_password:
            return {'error': 'Current password and new password are required'}, 400
        
        # Verificar contraseña actual
        if not user.check_password(current_password):
            return {'error': 'Current password is incorrect'}, 401
        
        # Validar nueva contraseña
        if len(new_password) < 6:
            return {'error': 'New password must be at least 6 characters long'}, 400
        
        # Actualizar contraseña
        user.set_password(new_password)
        db.session.commit()
        
        return {'message': 'Password changed successfully'}
        
    except Exception as e:
        db.session.rollback()
        return {'error': 'Failed to change password'}, 500

@users_bp.route('/', methods=['GET'])
@jwt_required()
def get_users():
    """Obtener lista de usuarios (solo para admins)"""
    try:
        user_id = int(get_jwt_identity())
        current_user = User.query.get(user_id)
        
        if not current_user or current_user.role != UserRole.ADMIN:
            return {'error': 'Admin access required'}, 403
        
        # Parámetros de paginación
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        
        # Filtros
        role = request.args.get('role')
        is_active = request.args.get('is_active')
        search = request.args.get('search')
        
        query = User.query
        
        # Aplicar filtros
        if role:
            try:
                query = query.filter(User.role == UserRole(role))
            except ValueError:
                return {'error': 'Invalid role'}, 400
        
        if is_active is not None:
            query = query.filter(User.is_active == (is_active.lower() == 'true'))
        
        if search:
            search_term = f'%{search}%'
            query = query.filter(
                db.or_(
                    User.first_name.ilike(search_term),
                    User.last_name.ilike(search_term),
                    User.email.ilike(search_term)
                )
            )
        
        # Ordenar y paginar
        query = query.order_by(User.created_at.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        return {
            'users': [user.to_dict() for user in pagination.items],
            'pagination': {
                'page': page,
                'pages': pagination.pages,
                'per_page': per_page,
                'total': pagination.total
            }
        }
        
    except Exception as e:
        return {'error': 'Failed to get users'}, 500

@users_bp.route('/<int:user_id>', methods=['PUT'])
@jwt_required()
def update_user(user_id):
    """Actualizar usuario (solo para admins)"""
    try:
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)
        
        if not current_user or current_user.role != UserRole.ADMIN:
            return {'error': 'Admin access required'}, 403
        
        user = User.query.get_or_404(user_id)
        data = request.get_json()
        
        if not data:
            return {'error': 'No data provided'}, 400
        
        # Actualizar campos permitidos
        allowed_fields = ['first_name', 'last_name', 'is_active']
        for field in allowed_fields:
            if field in data:
                setattr(user, field, data[field])
        
        # Actualizar rol si se proporciona
        if 'role' in data:
            try:
                user.role = UserRole(data['role'])
            except ValueError:
                return {'error': 'Invalid role'}, 400
        
        # Actualizar email si se proporciona
        if 'email' in data:
            try:
                validate_email(data['email'])
                user.email = data['email'].lower().strip()
            except EmailNotValidError:
                return {'error': 'Invalid email format'}, 400
        
        db.session.commit()
        
        return {
            'message': 'User updated successfully',
            'user': user.to_dict()
        }
        
    except IntegrityError:
        db.session.rollback()
        return {'error': 'Email already exists'}, 409
    except Exception as e:
        db.session.rollback()
        return {'error': 'Failed to update user'}, 500