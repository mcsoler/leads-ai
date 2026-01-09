# 🤖 Leads AI - Sistema de Gestión Inteligente de Leads

Sistema completo de automatización y gestión de leads con inteligencia artificial integrada. Captura, clasifica y responde automáticamente a leads provenientes de múltiples canales (WhatsApp, formularios web, portales inmobiliarios) utilizando modelos de IA avanzados.

## 📋 Tabla de Contenidos

- [Características Principales](#-características-principales)
- [Arquitectura del Sistema](#-arquitectura-del-sistema)
- [Estructura del Proyecto](#-estructura-del-proyecto)
- [Servicios y Componentes](#-servicios-y-componentes)
- [Instalación](#-instalación-y-configuración)
- [Docker Deployment](#-docker-deployment)
- [API Documentation](#-api-endpoints)
- [Funcionalidades de IA](#-funcionalidades-de-ia)
- [Seguridad](#-seguridad)

## 🎯 Características Principales

### 🧠 Inteligencia Artificial Integrada
- **Clasificación Automática** de leads por urgencia usando OpenAI, Claude o Gemini
- **Respuestas Automáticas** personalizadas según el contexto del lead
- **Análisis de Sentimientos** en tiempo real
- **Detección de Intenciones** para mejor segmentación

### 📊 Dashboard Completo
- **Panel de Control** con estadísticas en tiempo real
- **Gráficos Interactivos** de conversiones y rendimiento
- **Alertas Inteligentes** para leads urgentes
- **Métricas de IA** y precisión de clasificación

### 📱 Múltiples Canales
- **Formularios Web** con captura automática
- **WhatsApp Business API** integrado
- **Portales Inmobiliarios** (sincronización)
- **Llamadas Telefónicas** (registro manual)
- **Chatbot** con respuestas automáticas

### ⚡ Automatización Completa
- **Emails Automáticos** de bienvenida y seguimiento
- **Programación de Seguimientos** basada en urgencia
- **Notificaciones Push** para leads importantes
- **Reactivación Automática** de leads inactivos

## 🏭 Arquitectura del Sistema

### Diagrama de Arquitectura

```
┌────────────────────────────────────┐
│          FRONTEND (React)             │
│   - Material-UI Components            │
│   - Recharts Dashboards              │
│   - JWT Authentication               │
└─────────────┬───────────────────────┘
               │ HTTP/REST API
               │
┌──────────────┴───────────────────────┐
│        NGINX (Reverse Proxy)          │
│   - Load Balancing                   │
│   - Static File Serving              │
└──────────────┬───────────────────────┘
               │
┌──────────────┴───────────────────────┐
│      BACKEND API (Flask + Gunicorn)   │
│   - JWT Authentication               │
│   - RESTful Endpoints                │
│   - Business Logic                   │
└──────┬────────────┬─────────────────────┘
       │              │
       │              │
   ┌───┴───┐      ┌────┴──────────┐
   │  MySQL  │      │   Redis Queue  │
   │   DB   │      │   + Cache     │
   └────────┘      └────┬─────────┘
                         │
              ┌──────────┴─────────┐
              │                    │
        ┌─────┴─────┐      ┌────┴──────┐
        │   Celery   │      │  Celery   │
        │   Worker   │      │   Beat    │
        │ (Async   │      │ (Cron    │
        │  Tasks)   │      │  Jobs)    │
        └──────────┘      └───────────┘
              │
              │ External APIs
              │
    ┌─────────┴─────────────┐
    │  - OpenAI / Claude    │
    │  - WhatsApp Business  │
    │  - Email SMTP         │
    │  - ActiveCampaign     │
    └───────────────────────┘
```

### Stack Tecnológico

**Backend:**
- Python 3.11 + Flask 2.3
- SQLAlchemy 2.0 (ORM)
- MySQL 8.0
- Redis 7.0
- Celery 5.3 (Task Queue)
- Gunicorn (WSGI Server)
- JWT Authentication

**Frontend:**
- React 18
- Vite 5.0 (Build Tool)
- Material-UI v5
- Recharts (Visualizaciones)
- Axios (HTTP Client)
- React Router v6

**DevOps:**
- Docker + Docker Compose
- Nginx (Reverse Proxy)
- Multi-stage builds

---

## 📁 Estructura del Proyecto

```
leads-ai/
├── backend/                    # Backend Flask API
│   ├── app/
│   │   ├── __init__.py          # Factory Pattern Application
│   │   ├── models.py            # SQLAlchemy Models
│   │   │                          # - User (Admin/Agent/Viewer)
│   │   │                          # - Lead (Contact Information)
│   │   │                          # - AIClassification (History)
│   │   │                          # - Interaction (Timeline)
│   │   │
│   │   ├── routes/              # API Endpoints
│   │   │   ├── __init__.py
│   │   │   ├── leads.py         # CRUD Leads
│   │   │   │                      # GET/POST/PUT/DELETE /api/leads
│   │   │   │                      # GET /api/leads/dashboard (stats)
│   │   │   │
│   │   │   ├── users.py         # Auth & Users
│   │   │   │                      # POST /api/users/register
│   │   │   │                      # POST /api/users/login
│   │   │   │                      # GET/PUT /api/users/profile
│   │   │   │
│   │   │   ├── ai.py            # AI Services
│   │   │   │                      # POST /api/ai/classify-lead
│   │   │   │                      # POST /api/ai/generate-response
│   │   │   │                      # POST /api/ai/analyze-sentiment
│   │   │   │                      # GET /api/ai/stats
│   │   │   │
│   │   │   └── whatsapp.py      # WhatsApp Webhook
│   │   │                        # GET/POST /api/whatsapp/webhook
│   │   │
│   │   ├── utils/               # Business Logic Services
│   │   │   ├── __init__.py
│   │   │   ├── classification_ai.py
│   │   │   │                      # LeadClassifier class
│   │   │   │                      # - classify_urgency()
│   │   │   │                      # - generate_response()
│   │   │   │                      # - analyze_sentiment()
│   │   │   │                      # Supports: OpenAI, Claude, Gemini
│   │   │   │
│   │   │   ├── email_service.py
│   │   │   │                      # EmailService class
│   │   │   │                      # - send_welcome_email()
│   │   │   │                      # - send_followup_email()
│   │   │   │                      # - send_alert_email()
│   │   │   │
│   │   │   ├── whatsapp_service.py
│   │   │   │                      # WhatsAppService class
│   │   │   │                      # - send_message()
│   │   │   │                      # - send_template()
│   │   │   │                      # - handle_webhook()
│   │   │   │
│   │   │   ├── activecampaign_service.py
│   │   │   │                      # ActiveCampaignService
│   │   │   │                      # - sync_contact()
│   │   │   │                      # - add_to_campaign()
│   │   │   │
│   │   │   └── serviceform_service.py
│   │   │                        # ServiceFormService
│   │   │                        # - fetch_leads()
│   │   │                        # - webhook_handler()
│   │   │
│   │   └── celery_worker.py     # Celery Tasks
│   │                            # - classify_lead_async()
│   │                            # - send_email_async()
│   │                            # - sync_crm_daily()
│   │                            # - reactivate_cold_leads()
│   │
│   ├── config.py                # App Configuration
│   ├── wsgi.py                  # WSGI Entry Point
│   ├── requirements.txt         # Python Dependencies
│   ├── Dockerfile               # Backend Docker Image
│   └── docker-entrypoint.sh     # Startup Script
│
├── frontend/                   # React Frontend
│   ├── src/
│   │   ├── components/          # Reusable UI Components
│   │   │   ├── Layout/
│   │   │   │   ├── Navbar.jsx      # Top Navigation Bar
│   │   │   │   │                     # - User menu
│   │   │   │   │                     # - Notifications
│   │   │   │   │                     # - Search
│   │   │   │   │
│   │   │   │   └── Sidebar.jsx     # Side Navigation
│   │   │   │                       # - Dashboard
│   │   │   │                       # - Leads
│   │   │   │                       # - Users (Admin)
│   │   │   │                       # - AI Config
│   │   │   │                       # - Profile
│   │   │   │
│   │   │   ├── leads/
│   │   │   │   ├── LeadCard.jsx    # Lead Summary Card
│   │   │   │   ├── LeadFilters.jsx # Filter Component
│   │   │   │   ├── LeadForm.jsx    # Create/Edit Form
│   │   │   │   └── LeadTimeline.jsx # Interaction History
│   │   │   │
│   │   │   ├── dashboard/
│   │   │   │   ├── StatsCard.jsx   # Metric Cards
│   │   │   │   ├── ConversionChart.jsx # Charts
│   │   │   │   └── LeadsByChannel.jsx  # Pie Charts
│   │   │   │
│   │   │   └── ProtectedRoute.jsx  # Auth Guard
│   │   │
│   │   ├── pages/               # Application Pages
│   │   │   ├── Login.jsx
│   │   │   ├── Dashboard.jsx    # Main Dashboard
│   │   │   ├── LeadsPage.jsx    # Leads List + CRUD
│   │   │   ├── LeadDetail.jsx   # Single Lead View
│   │   │   ├── UsersPage.jsx    # User Management
│   │   │   ├── AIConfigPage.jsx # AI Settings
│   │   │   └── ProfilePage.jsx  # User Profile
│   │   │
│   │   ├── contexts/
│   │   │   └── AuthContext.jsx  # Authentication State
│   │   │                       # - login()
│   │   │                       # - logout()
│   │   │                       # - register()
│   │   │                       # - user state
│   │   │
│   │   ├── services/
│   │   │   └── apiService.js    # HTTP Client
│   │   │                       # - Axios interceptors
│   │   │                       # - Token refresh
│   │   │                       # - Error handling
│   │   │
│   │   ├── App.jsx              # Root Component
│   │   └── main.jsx             # Entry Point
│   │
│   ├── package.json             # NPM Dependencies
│   ├── vite.config.js           # Vite Configuration
│   ├── Dockerfile               # Frontend Docker Image
│   └── nginx.conf               # Nginx Config
│
├── docker-compose.yml          # Orchestration
├── .env                        # Environment Variables
├── init.sql                    # MySQL Init Script
└── README.md                   # Documentation
```

---

## ⚙️ Servicios y Componentes

### 1️⃣ **Backend API (Flask)**

**Puerto:** 5001 (mapped from 5000)
**Tecnología:** Python 3.11 + Flask + Gunicorn

**Responsabilidades:**
- Servir API REST para el frontend
- Autenticación y autorización JWT
- Lógica de negocio y validaciones
- Integración con servicios externos
- Gestión de base de datos (SQLAlchemy ORM)

**Endpoints principales:**
- `/api/users/*` - Gestión de usuarios
- `/api/leads/*` - CRUD de leads
- `/api/ai/*` - Servicios de inteligencia artificial
- `/api/whatsapp/*` - Webhook de WhatsApp

**Workers:** 4 Gunicorn workers para alta disponibilidad

---

### 2️⃣ **MySQL Database**

**Puerto:** 3307 (mapped from 3306)
**Versión:** MySQL 8.0

**Base de datos:** `leads_ai_db`

**Tablas principales:**

**users**
- `id` (PK)
- `email` (unique)
- `password_hash`
- `full_name`
- `role` (admin/agent/viewer)
- `created_at`, `updated_at`

**leads**
- `id` (PK)
- `name`, `email`, `phone`
- `source` (whatsapp/web/portal/phone)
- `status` (new/contacted/qualified/converted/lost)
- `urgency` (urgent/high/medium/low)
- `budget`, `property_type`, `location`
- `message` (initial inquiry)
- `assigned_to` (FK to users)
- `created_at`, `updated_at`

**ai_classifications**
- `id` (PK)
- `lead_id` (FK)
- `urgency_score`
- `confidence_score`
- `sentiment`
- `ai_provider` (openai/claude/gemini)
- `created_at`

**interactions**
- `id` (PK)
- `lead_id` (FK)
- `user_id` (FK)
- `type` (email/call/whatsapp/note)
- `content`
- `created_at`

**Volumen persistente:** `/var/lib/mysql` montado en `mysql_data`

---

### 3️⃣ **Redis Cache & Queue**

**Puerto:** 6380 (mapped from 6379)
**Versión:** Redis 7.0 Alpine

**Usos:**
1. **Cola de tareas (Celery Broker)**
   - Tareas de clasificación de IA
   - Envío de emails
   - Sincronización con CRM

2. **Cache de aplicación**
   - Resultados de clasificación IA
   - Estadísticas del dashboard
   - Sesión de usuario

3. **Result Backend (Celery)**
   - Almacena resultados de tareas asíncronas

**Volumen persistente:** `/data` montado en `redis_data`

---

### 4️⃣ **Celery Worker**

**Tecnología:** Celery 5.3.6 + Python 3.11

**Funciones:**
- Procesa tareas asíncronas en background
- Ejecuta jobs de la cola Redis
- Escala horizontalmente (puede tener múltiples workers)

**Tareas implementadas:**

```python
@celery.task
def classify_lead_async(lead_id):
    # Clasificar lead con IA de forma asíncrona
    # Evita bloquear la API durante 2-5 segundos
    pass

@celery.task
def send_email_async(to, subject, body):
    # Envío de emails en background
    pass

@celery.task
def send_whatsapp_async(phone, message):
    # Envío de WhatsApp sin bloquear
    pass

@celery.task
def sync_activecampaign_contact(lead_id):
    # Sincronización con CRM externo
    pass
```

**Logs:** `/app/logs/celery_worker.log`

---

### 5️⃣ **Celery Beat (Scheduler)**

**Tecnología:** Celery Beat + Python 3.11

**Funciones:**
- Ejecuta tareas programadas (cron jobs)
- Envía tareas periódicas a los workers

**Tareas programadas:**

```python
# Cada día a las 9:00 AM
@celery.task
def daily_report():
    # Reporte diario de leads nuevos
    # Envía email a administradores
    pass

# Cada hora
@celery.task
def sync_crm_hourly():
    # Sincronizar leads con ActiveCampaign
    pass

# Cada semana
@celery.task
def reactivate_cold_leads():
    # Enviar mensaje a leads sin actividad por 7 días
    pass

# Cada 5 minutos
@celery.task
def check_urgent_leads():
    # Alertar sobre leads urgentes no atendidos
    pass
```

**Schedule persistente:** `/app/celerybeat-schedule` montado en `celery_beat_data`

---

### 6️⃣ **Frontend (React + Nginx)**

**Puerto:** 3001 (mapped from 80)
**Tecnología:** React 18 + Vite + Material-UI

**Build process:**
1. **Stage 1 (Builder):** Compila React app con Vite
   - `npm ci` instala dependencias
   - `npm run build` genera bundle optimizado
   - Output: `/app/dist`

2. **Stage 2 (Production):** Sirve con Nginx
   - Copia archivos estáticos de `/dist`
   - Configura reverse proxy a backend
   - Habilita gzip compression
   - Caching de assets

**Nginx configuration:**
```nginx
server {
    listen 80;
    
    # Frontend static files
    location / {
        root /usr/share/nginx/html;
        try_files $uri $uri/ /index.html;
    }
    
    # Backend API proxy
    location /api {
        proxy_pass http://backend:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

**Features del Frontend:**
- SPA (Single Page Application)
- Client-side routing (React Router)
- JWT authentication con refresh tokens
- Responsive design (mobile-first)
- Dark/Light theme toggle
- Real-time notifications
- Charts y dashboards interactivos

---

### 7️⃣ **Servicios de IA**

**LeadClassifier** (`classification_ai.py`)

Soporta múltiples providers:
- **OpenAI** (GPT-4, GPT-3.5-turbo)
- **Anthropic Claude** (Claude-3)
- **Google Gemini** (Gemini-Pro)

**Métodos principales:**

```python
class LeadClassifier:
    def classify_urgency(self, lead_data):
        """
        Clasifica urgencia del lead usando IA
        
        Input: {
            'name': str,
            'message': str,
            'budget': float,
            'property_type': str,
            'location': str
        }
        
        Output: {
            'urgency': 'URGENT|HIGH|MEDIUM|LOW',
            'confidence': 0.0-1.0,
            'reasoning': str
        }
        """
        pass
    
    def generate_response(self, lead_data, context):
        """
        Genera respuesta personalizada automática
        
        Returns: str (mensaje para enviar al lead)
        """
        pass
    
    def analyze_sentiment(self, message):
        """
        Analiza sentimiento del mensaje
        
        Returns: {
            'sentiment': 'positive|neutral|negative',
            'score': -1.0 to 1.0,
            'emotions': ['interested', 'urgent', ...]
        }
        """
        pass
```

**Prompt Engineering:**
Los prompts están optimizados para:
- Extraer intención de compra
- Detectar urgencia real vs curiosidad
- Identificar presupuesto implícito
- Evaluar probabilidad de conversión

---

### 8️⃣ **Email Service**

**EmailService** (`email_service.py`)

**Configuración:** SMTP (Gmail, SendGrid, etc.)

**Tipos de email:**

1. **Welcome Email** - Confirmación de recepción
2. **Follow-up Email** - Recordatorio programado
3. **Alert Email** - Notificación a agentes
4. **Reactivation Email** - Re-engagement de leads fríos

**Templates:** HTML con personalización dinámica

---

### 9️⃣ **WhatsApp Business Integration**

**WhatsAppService** (`whatsapp_service.py`)

**API:** WhatsApp Business API (Meta)

**Funcionalidades:**
- Recibir mensajes vía webhook
- Enviar mensajes automáticos
- Usar templates pre-aprobados
- Enviar multimedia (imágenes, PDFs)

**Webhook Flow:**
```
WhatsApp → Webhook → Backend → Redis Queue → Celery Worker
                                        ↓
                                  Clasificación IA
                                        ↓
                                  Respuesta Automática
                                        ↓
                                  WhatsApp Send API
```

---

### 🔌 **Integraciones Externas**

**ActiveCampaign** (`activecampaign_service.py`)
- Sincroniza contactos bidireccional
- Añade leads a campañas automáticas
- Actualiza custom fields

**ServiceForm** (`serviceform_service.py`)
- Captura leads de formularios web
- Webhook para leads en tiempo real
- Sincronización periódica

---

## 🚀 Instalación y Configuración

### 🐳 Docker Deployment (Recomendado)

**Requisitos:**
- Docker 20.10+
- Docker Compose 2.0+

#### 1. Clonar Repositorio

```bash
git clone https://github.com/tu-usuario/leads-ai.git
cd leads-ai
```

#### 2. Configurar Variables de Entorno

Edita el archivo `.env` en la raíz del proyecto:

```bash
nano .env
```

**Variables obligatorias:**
```env
# Seguridad
SECRET_KEY=tu_secret_key_super_seguro_cambialo
JWT_SECRET_KEY=tu_jwt_secret_key_cambialo

# Base de datos
DB_HOST=mysql
DB_PORT=3306
DB_NAME=leads_ai_db
DB_USER=leads_user
DB_PASSWORD=secure_password_123  # CAMBIAR EN PRODUCCIÓN

# Redis
REDIS_HOST=redis
REDIS_PORT=6379

# API de IA (al menos una)
OPENAI_API_KEY=sk-...            # Obtener en platform.openai.com
CLAUDE_API_KEY=sk-ant-...        # Obtener en console.anthropic.com
GEMINI_API_KEY=AI...             # Obtener en makersuite.google.com
```

**Variables opcionales (para funcionalidades avanzadas):**
```env
# Email (para notificaciones)
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=tu_email@gmail.com
MAIL_PASSWORD=tu_app_password
MAIL_DEFAULT_SENDER=tu_email@gmail.com

# WhatsApp Business
WHATSAPP_TOKEN=tu_whatsapp_token
WHATSAPP_PHONE_NUMBER_ID=tu_phone_number_id
WHATSAPP_VERIFY_TOKEN=tu_verify_token

# ActiveCampaign
ACTIVECAMPAIGN_API_KEY=tu_api_key
ACTIVECAMPAIGN_BASE_URL=https://tuaccount.api-us1.com

# ServiceForm
SERVICEFORM_API_KEY=tu_api_key
```

#### 3. Construir y Levantar Servicios

```bash
docker-compose up -d
```

Esto iniciará:
- ✅ MySQL (puerto 3307)
- ✅ Redis (puerto 6380)
- ✅ Backend API (puerto 5001)
- ✅ Celery Worker
- ✅ Celery Beat
- ✅ Frontend Nginx (puerto 3001)

#### 4. Verificar Estado de Contenedores

```bash
docker-compose ps
```

Deberías ver 6 servicios corriendo:
```
NAME                    STATUS
leads-ai-backend        Up
leads-ai-celery-beat    Up
leads-ai-celery-worker  Up
leads-ai-frontend       Up
leads-ai-mysql          Up (healthy)
leads-ai-redis          Up
```

#### 5. Ver Logs

```bash
# Todos los servicios
docker-compose logs -f

# Servicio específico
docker-compose logs -f backend
docker-compose logs -f celery-worker
```

#### 6. Acceder a la Aplicación
- **Frontend:** http://localhost:3001
- **Backend API:** http://localhost:5001/api
- **API Docs:** http://localhost:5001/api/docs (si está habilitado)

#### 7. Crear Usuario Administrador

Conecta al contenedor del backend:

```bash
docker-compose exec backend python -c "
from app import create_app, db
from app.models import User
app = create_app()
with app.app_context():
    admin = User(
        email='admin@leads-ai.com',
        full_name='Administrador',
        role='admin'
    )
    admin.set_password('admin123')  # CAMBIAR DESPUÉS
    db.session.add(admin)
    db.session.commit()
    print('Usuario admin creado')
"
```

#### 8. Comandos Útiles Docker

```bash
# Detener todos los servicios
docker-compose down

# Detener y eliminar volúmenes (CUIDADO: borra datos)
docker-compose down -v

# Reconstruir imágenes
docker-compose build

# Reiniciar un servicio específico
docker-compose restart backend

# Escalar workers (múltiples workers Celery)
docker-compose up -d --scale celery-worker=3

# Ver uso de recursos
docker stats
```

#### 9. Backup de Base de Datos

```bash
# Exportar backup
docker-compose exec mysql mysqldump -u leads_user -p leads_ai_db > backup.sql

# Importar backup
docker-compose exec -T mysql mysql -u leads_user -p leads_ai_db < backup.sql
```

#### 10. Puertos Utilizados

| Servicio | Puerto Interno | Puerto Externo | Descripción |
|----------|---------------|----------------|-------------|
| Frontend | 80 | 3001 | Interfaz web React |
| Backend | 5000 | 5001 | API REST |
| MySQL | 3306 | 3307 | Base de datos |
| Redis | 6379 | 6380 | Cache y cola |

> **Nota:** Los puertos externos (3001, 5001, 3307, 6380) están configurados para evitar conflictos con servicios existentes en tu sistema.

---

### 💻 Instalación Local (Sin Docker)

**Prerrequisitos:**
- Python 3.11+
- Node.js 18+
- MySQL 8.0+
- Redis 6.0+

### 1. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

pip install -r requirements.txt
```

### 2. Variables de Entorno

Crear `.env` en la raíz del backend:

```env
# Base de datos
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=tu_password
MYSQL_DATABASE=leads_ai

# Redis
REDIS_URL=redis://localhost:6379/0

# JWT
SECRET_KEY=tu_secret_key_super_seguro
JWT_SECRET_KEY=tu_jwt_secret_key

# Email (Gmail SMTP)
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=tu_email@gmail.com
MAIL_PASSWORD=tu_app_password
MAIL_DEFAULT_SENDER=tu_email@gmail.com

# APIs de IA (elegir al menos una)
OPENAI_API_KEY=sk-...
CLAUDE_API_KEY=sk-ant-...
GEMINI_API_KEY=AI...

# WhatsApp Business (opcional)
WHATSAPP_TOKEN=tu_whatsapp_token
WHATSAPP_PHONE_NUMBER_ID=tu_phone_number_id
WHATSAPP_VERIFY_TOKEN=tu_verify_token

# ActiveCampaign (opcional)
ACTIVECAMPAIGN_API_KEY=tu_api_key
ACTIVECAMPAIGN_BASE_URL=https://tuaccount.api-us1.com

# Serviceform (opcional)
SERVICEFORM_API_KEY=tu_api_key
```

### 3. Inicializar Base de Datos

```bash
python -c "from app import create_app; from app.models import db; app = create_app(); app.app_context().push(); db.create_all()"
```

### 4. Frontend Setup

```bash
cd frontend
npm install
```

### 5. Ejecutar en Desarrollo

**Backend:**
```bash
cd backend
python wsgi.py
```

**Worker de Celery:**
```bash
cd backend
celery -A app.celery_worker.celery worker --loglevel=info
```

**Celery Beat (tareas programadas):**
```bash
cd backend
celery -A app.celery_worker.celery beat --loglevel=info
```

**Frontend:**
```bash
cd frontend
npm run dev
```

## 📡 API Endpoints

### Autenticación
- `POST /api/users/login` - Iniciar sesión
- `POST /api/users/register` - Registrar usuario
- `GET /api/users/profile` - Obtener perfil
- `PUT /api/users/profile` - Actualizar perfil

### Leads
- `GET /api/leads` - Listar leads (con filtros)
- `POST /api/leads` - Crear lead
- `GET /api/leads/{id}` - Obtener lead específico
- `PUT /api/leads/{id}` - Actualizar lead
- `DELETE /api/leads/{id}` - Eliminar lead
- `GET /api/leads/dashboard` - Estadísticas dashboard

### Inteligencia Artificial
- `POST /api/ai/classify-lead` - Clasificar lead manualmente
- `POST /api/ai/generate-response` - Generar respuesta automática
- `POST /api/ai/analyze-sentiment` - Analizar sentimiento
- `POST /api/ai/bulk-classify` - Clasificación en lote
- `GET /api/ai/stats` - Estadísticas de IA

## 🧪 Funcionalidades de IA

### Clasificación de Urgencia
El sistema analiza automáticamente cada lead y lo clasifica en:
- **URGENT**: Cliente listo para comprar inmediatamente
- **HIGH**: Cliente muy interesado con presupuesto definido
- **MEDIUM**: Cliente interesado con consulta específica
- **LOW**: Consulta general sin urgencia aparente

### Respuestas Automáticas
Genera respuestas personalizadas basadas en:
- Información del lead (nombre, ubicación, presupuesto)
- Tipo de propiedad buscada
- Canal de origen
- Historial de conversaciones

### Análisis de Sentimientos
- Detecta el tono emocional de los mensajes
- Identifica leads satisfechos o frustrados
- Ajusta las respuestas según el sentimiento

## 🔧 Configuración Avanzada

### Webhooks de WhatsApp
Para recibir mensajes entrantes, configura el webhook:
```
URL: https://tu-dominio.com/api/whatsapp/webhook
Token de verificación: tu_verify_token
```

### Integración con CRM
El sistema puede sincronizar con:
- **ActiveCampaign**: Contactos y campañas
- **Serviceform**: Formularios y leads

### Personalización de Prompts
Los prompts de IA son totalmente personalizables desde el panel de administración.

## 📈 Métricas y Analytics

### Dashboard Principal
- Total de leads por período
- Tasa de conversión
- Distribución por canal
- Leads por estado
- Rendimiento de IA

### Reportes Automáticos
- Reporte diario de nuevos leads
- Alertas de leads urgentes
- Estadísticas de respuesta automática

## 🔒 Seguridad

- **Autenticación JWT** con tokens de acceso y refresh
- **Roles de usuario**: Admin, Agent, Viewer
- **Validación de datos** en frontend y backend
- **Encriptación de contraseñas** con bcrypt
- **Variables de entorno** para datos sensibles

## 📱 Responsive Design

- Interfaz completamente responsive
- Sidebar plegable en móviles
- Componentes optimizados para touch
- Experiencia fluida en todos los dispositivos

## 🛠️ Tecnologías Utilizadas

### Backend
- **Flask** - Framework web
- **SQLAlchemy** - ORM de base de datos
- **MySQL** - Base de datos principal
- **Redis** - Cache y colas de tareas
- **Celery** - Tareas asíncronas
- **JWT** - Autenticación
- **OpenAI/Claude/Gemini** - APIs de IA

### Frontend
- **React 18** - Biblioteca de UI
- **Vite** - Build tool y dev server
- **Material-UI** - Componentes de interfaz
- **Recharts** - Gráficos y visualizaciones
- **Axios** - Cliente HTTP
- **React Hook Form** - Manejo de formularios

## 🤝 Contribución

1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/NuevaFuncionalidad`)
3. Commit tus cambios (`git commit -m 'Agrega nueva funcionalidad'`)
4. Push a la rama (`git push origin feature/NuevaFuncionalidad`)
5. Abre un Pull Request

## 📄 Licencia

Este proyecto está bajo la licencia MIT. Ver el archivo `LICENSE` para más detalles.

## 📞 Soporte

Para soporte técnico o consultas:
- Email: soporte@leads-ai.com
- Documentación: [docs.leads-ai.com](https://docs.leads-ai.com)
- Issues: [GitHub Issues](https://github.com/tu-usuario/leads-ai/issues)

---

**Desarrollado con ❤️ para automatizar y optimizar la gestión de leads inmobiliarios**