from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token
import enum

db = SQLAlchemy()

class UserRole(enum.Enum):
    ADMIN = "admin"
    AGENT = "agent"
    VIEWER = "viewer"

class LeadChannel(enum.Enum):
    WEB_FORM = "web_form"
    REAL_ESTATE_PORTAL = "real_estate_portal"
    CHATBOT = "chatbot"
    PHONE_CALL = "phone_call"
    WHATSAPP = "whatsapp"

class LeadStatus(enum.Enum):
    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    PROPOSAL_SENT = "proposal_sent"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"

class LeadUrgency(enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

class User(db.Model):
    """Modelo de usuario del sistema"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.Enum(UserRole), default=UserRole.AGENT, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relaciones
    leads_assigned = db.relationship('Lead', backref='assigned_agent', lazy=True)
    
    def set_password(self, password):
        """Establece la contraseña hasheada"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verifica la contraseña"""
        return check_password_hash(self.password_hash, password)
    
    def generate_token(self):
        """Genera un token JWT"""
        return create_access_token(identity=self.id)
    
    def to_dict(self):
        """Convierte el usuario a diccionario"""
        return {
            'id': self.id,
            'email': self.email,
            'full_name': self.full_name,
            'role': self.role.value,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

class Lead(db.Model):
    """Modelo de lead/prospecto"""
    __tablename__ = 'leads'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Información básica del lead
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50))
    email = db.Column(db.String(120), nullable=False, index=True)
    phone = db.Column(db.String(20))
    
    # Canal y origen
    channel = db.Column(db.Enum(LeadChannel), nullable=False)
    source_url = db.Column(db.String(500))  # URL del formulario o portal
    utm_source = db.Column(db.String(100))
    utm_medium = db.Column(db.String(100))
    utm_campaign = db.Column(db.String(100))
    
    # Información del inmueble/consulta
    property_type = db.Column(db.String(50))  # casa, departamento, oficina, etc.
    budget = db.Column(db.Float)
    location = db.Column(db.String(200))
    message = db.Column(db.Text)  # Mensaje original del lead
    
    # Estado y clasificación
    status = db.Column(db.Enum(LeadStatus), default=LeadStatus.NEW, nullable=False)
    urgency = db.Column(db.Enum(LeadUrgency), default=LeadUrgency.MEDIUM, nullable=False)
    ai_classification = db.Column(db.Text)  # Análisis de IA del lead
    tags = db.Column(db.String(500))  # Tags separados por comas
    
    # Asignación y fechas
    assigned_agent_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_contacted_at = db.Column(db.DateTime)
    next_follow_up_at = db.Column(db.DateTime, index=True)
    
    # Información adicional
    raw_data = db.Column(db.JSON)  # Datos completos del formulario original
    
    # Relaciones
    conversations = db.relationship('Conversation', backref='lead', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        """Convierte el lead a diccionario"""
        return {
            'id': self.id,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'email': self.email,
            'phone': self.phone,
            'channel': self.channel.value,
            'source_url': self.source_url,
            'utm_source': self.utm_source,
            'utm_medium': self.utm_medium,
            'utm_campaign': self.utm_campaign,
            'property_type': self.property_type,
            'budget': self.budget,
            'location': self.location,
            'message': self.message,
            'status': self.status.value,
            'urgency': self.urgency.value,
            'ai_classification': self.ai_classification,
            'tags': self.tags.split(',') if self.tags else [],
            'assigned_agent_id': self.assigned_agent_id,
            'assigned_agent': self.assigned_agent.to_dict() if self.assigned_agent else None,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'last_contacted_at': self.last_contacted_at.isoformat() if self.last_contacted_at else None,
            'next_follow_up_at': self.next_follow_up_at.isoformat() if self.next_follow_up_at else None,
            'raw_data': self.raw_data,
            'conversations_count': len(self.conversations)
        }

class MessageType(enum.Enum):
    INCOMING = "incoming"
    OUTGOING = "outgoing"
    AUTOMATED = "automated"
    SYSTEM = "system"

class Conversation(db.Model):
    """Modelo de conversación/mensaje con el lead"""
    __tablename__ = 'conversations'
    
    id = db.Column(db.Integer, primary_key=True)
    lead_id = db.Column(db.Integer, db.ForeignKey('leads.id'), nullable=False)
    
    # Contenido del mensaje
    message_type = db.Column(db.Enum(MessageType), nullable=False)
    content = db.Column(db.Text, nullable=False)
    channel = db.Column(db.Enum(LeadChannel), nullable=False)
    
    # Metadatos
    sender_name = db.Column(db.String(100))
    sender_email = db.Column(db.String(120))
    sender_phone = db.Column(db.String(20))
    
    # Usuario del sistema que envió (si aplica)
    sent_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
    # Estado del mensaje
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    sent_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    delivered_at = db.Column(db.DateTime)
    read_at = db.Column(db.DateTime)
    
    # Información adicional
    external_id = db.Column(db.String(100))  # ID del mensaje en sistema externo
    message_metadata = db.Column(db.JSON)  # Datos adicionales del mensaje
    
    # Relaciones
    sent_by_user = db.relationship('User', backref='messages_sent')
    
    def to_dict(self):
        """Convierte la conversación a diccionario"""
        return {
            'id': self.id,
            'lead_id': self.lead_id,
            'message_type': self.message_type.value,
            'content': self.content,
            'channel': self.channel.value,
            'sender_name': self.sender_name,
            'sender_email': self.sender_email,
            'sender_phone': self.sender_phone,
            'sent_by_user_id': self.sent_by_user_id,
            'sent_by_user': self.sent_by_user.to_dict() if self.sent_by_user else None,
            'is_read': self.is_read,
            'sent_at': self.sent_at.isoformat(),
            'delivered_at': self.delivered_at.isoformat() if self.delivered_at else None,
            'read_at': self.read_at.isoformat() if self.read_at else None,
            'external_id': self.external_id,
            'metadata': self.message_metadata
        }

class SystemConfig(db.Model):
    """Modelo para configuraciones del sistema"""
    __tablename__ = 'system_config'
    
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False, index=True)
    value = db.Column(db.Text)
    description = db.Column(db.String(255))
    is_encrypted = db.Column(db.Boolean, default=False)
    updated_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'key': self.key,
            'value': self.value if not self.is_encrypted else '***',
            'description': self.description,
            'is_encrypted': self.is_encrypted,
            'updated_by_user_id': self.updated_by_user_id,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }