# 🤖 Leads AI - Servicio de Machine Learning

Servicio de ML personalizado para clasificación de urgencia de leads y generación automática de respuestas, sin depender de APIs externas como OpenAI, Claude o Gemini.

## 📋 Tabla de Contenidos

- [Características](#características)
- [Arquitectura](#arquitectura)
- [Instalación](#instalación)
- [Entrenamiento](#entrenamiento)
- [Uso](#uso)
- [API Endpoints](#api-endpoints)
- [Integración con Backend](#integración-con-backend)

## ✨ Características

### 🎯 Modelo 1: Clasificador de Urgencia
- **Tipo**: BERT fine-tuned para clasificación
- **Modelo base**: `dccuchile/bert-base-spanish-wwm-cased`
- **Clases**: URGENT, HIGH, MEDIUM, LOW
- **Inferencia**: ~50ms en CPU, ~20ms en GPU
- **Accuracy esperado**: >85% con dataset completo

### 🤖 Modelo 2: Generador de Respuestas
- **Tipo**: T5 fine-tuned para seq2seq
- **Modelo base**: `google/flan-t5-small`
- **Función**: Genera respuestas personalizadas automáticas
- **Inferencia**: ~200ms en CPU, ~80ms en GPU

### 🔒 Ventajas

| Ventaja | Descripción |
|---------|-------------|
| **Privacidad** | Tus datos nunca salen de tu infraestructura |
| **Costo cero** | Sin gastos recurrentes por API calls |
| **Baja latencia** | Inferencia local más rápida que APIs remotas |
| **Personalización** | Modelo entrenado específicamente para tu dominio |
| **Sin límites** | No hay rate limits ni cuotas |

## 🏗️ Arquitectura

```
┌─────────────────────────────────────────────┐
│         Backend Principal (Flask)           │
│              Puerto: 5001                   │
└──────────────────┬──────────────────────────┘
                   │ HTTP Requests
                   │
┌──────────────────┴──────────────────────────┐
│      ML Service (FastAPI)                   │
│              Puerto: 8000                   │
│                                             │
│  ┌──────────────┐      ┌─────────────────┐ │
│  │ Clasificador │      │   Generador     │ │
│  │   (BERT)     │      │     (T5)        │ │
│  │              │      │                 │ │
│  │ 4 clases     │      │ Seq2Seq         │ │
│  │ Urgencia     │      │ Respuestas      │ │
│  └──────────────┘      └─────────────────┘ │
│                                             │
│  📁 Modelos almacenados localmente          │
└─────────────────────────────────────────────┘
```

## 📦 Instalación

### Opción 1: Instalación local (para desarrollo/entrenamiento)

```bash
cd backend/ml_service

# Crear entorno virtual
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate

# Instalar dependencias
pip install -r requirements.txt
```

### Opción 2: Docker (para producción)

```bash
cd backend/ml_service

# Construir imagen
docker build -t leads-ai-ml-service .

# Ejecutar (requiere modelos pre-entrenados)
docker run -p 8000:8000 \
  -v $(pwd)/models:/app/models \
  leads-ai-ml-service
```

## 🎓 Entrenamiento

### Paso 1: Preparar Datos

Los datos de entrenamiento ya están en `data/`:
- `train.json` - 20 ejemplos de clasificación (expandir a 100+ recomendado)
- `responses.json` - 8 ejemplos de respuestas (expandir a 50+ recomendado)

**⚠️ IMPORTANTE**: Para mejores resultados, añade más ejemplos reales de tu negocio.

#### Formato de train.json
```json
[
  {
    "text": "Necesito vender mi casa urgentemente...",
    "label": "URGENT",
    "metadata": {
      "budget": 250000,
      "property_type": "casa"
    }
  }
]
```

#### Formato de responses.json
```json
[
  {
    "lead_message": "Mensaje del lead...",
    "lead_info": {
      "name": "Cliente",
      "urgency": "HIGH",
      "budget": 300000
    },
    "response": "Respuesta profesional..."
  }
]
```

### Paso 2: Entrenar Modelos

#### Entrenar ambos modelos automáticamente

```bash
cd backend/ml_service
python train_all.py
```

Este script:
1. ✅ Descarga modelos base de HuggingFace
2. ✅ Entrena clasificador de urgencia (~10 minutos en CPU)
3. ✅ Entrena generador de respuestas (~15 minutos en CPU)
4. ✅ Guarda modelos en `models/`

#### Entrenar individualmente

**Clasificador:**
```bash
cd training
python train_classifier.py
```

**Generador:**
```bash
cd training
python train_generator.py
```

### Paso 3: Verificar Modelos Entrenados

```bash
ls -lh models/

# Deberías ver:
# models/
# ├── urgency_classifier/
# │   ├── config.json
# │   ├── model.safetensors
# │   ├── tokenizer_config.json
# │   └── ...
# └── response_generator/
#     ├── config.json
#     ├── model.safetensors
#     └── ...
```

## 🚀 Uso

### Iniciar Servicio ML

```bash
cd backend/ml_service/inference
python api.py
```

El servicio estará disponible en: http://localhost:8000

### Documentación Interactiva

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 📡 API Endpoints

### 1. Health Check

```bash
curl http://localhost:8000/health
```

**Response:**
```json
{
  "status": "healthy",
  "models_loaded": true,
  "device": "cpu"
}
```

### 2. Clasificar Urgencia

```bash
curl -X POST http://localhost:8000/classify \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Necesito vender mi casa urgentemente por traslado"
  }'
```

**Response:**
```json
{
  "urgency": "URGENT",
  "confidence": 0.9234,
  "probabilities": {
    "URGENT": 0.9234,
    "HIGH": 0.0543,
    "MEDIUM": 0.0189,
    "LOW": 0.0034
  },
  "reasoning": "El mensaje contiene indicadores de urgencia extrema. Palabras clave detectadas: urgentemente, necesito"
}
```

### 3. Generar Respuesta

```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Estoy buscando un piso en Madrid",
    "lead_info": {
      "name": "Laura",
      "urgency": "HIGH",
      "budget": 300000,
      "location": "Madrid centro"
    },
    "temperature": 0.7
  }'
```

**Response:**
```json
{
  "response": "Hola Laura, gracias por contactarnos. Tenemos varias opciones de pisos en el centro de Madrid que se ajustan a tu presupuesto de 300.000€..."
}
```

### 4. Procesar Lead Completo

```bash
curl -X POST http://localhost:8000/process \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Me caso en 3 meses y necesito piso YA",
    "lead_info": {
      "name": "María",
      "budget": 220000
    }
  }'
```

**Response:**
```json
{
  "classification": {
    "urgency": "URGENT",
    "confidence": 0.8912,
    "probabilities": {...},
    "reasoning": "..."
  },
  "generated_response": "Hola María, ¡felicidades por tu próxima boda! Entiendo que necesitan encontrar su hogar pronto..."
}
```

## 🔗 Integración con Backend

### Actualizar classification_ai.py

Reemplaza el método de clasificación en `backend/app/utils/classification_ai.py`:

```python
import requests

class LeadClassifier:
    def __init__(self):
        self.ml_service_url = "http://localhost:8000"  # o ml-service:8000 en Docker
    
    def classify_urgency(self, lead_data):
        """Clasifica usando el modelo local"""
        message = f"{lead_data.get('message', '')} Presupuesto: {lead_data.get('budget', 'N/A')}"
        
        response = requests.post(
            f"{self.ml_service_url}/classify",
            json={"message": message},
            timeout=5
        )
        
        result = response.json()
        
        return {
            'urgency': result['urgency'],
            'confidence': result['confidence'],
            'reasoning': result['reasoning']
        }
    
    def generate_response(self, lead_data, context=None):
        """Genera respuesta usando el modelo local"""
        response = requests.post(
            f"{self.ml_service_url}/generate",
            json={
                "message": lead_data.get('message', ''),
                "lead_info": {
                    "name": lead_data.get('name', 'Cliente'),
                    "urgency": lead_data.get('urgency', 'MEDIUM'),
                    "budget": lead_data.get('budget'),
                    "location": lead_data.get('location')
                }
            },
            timeout=10
        )
        
        return response.json()['response']
```

## 🐳 Docker Compose

Añade el servicio ML al `docker-compose.yml`:

```yaml
services:
  # ... otros servicios ...
  
  ml-service:
    build:
      context: ./backend/ml_service
      dockerfile: Dockerfile
    container_name: leads-ai-ml-service
    ports:
      - "8000:8000"
    volumes:
      - ./backend/ml_service/models:/app/models:ro
    environment:
      - PYTHONUNBUFFERED=1
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
```

## 📊 Mejora Continua

### Recolectar Feedback

En el backend, guarda las predicciones y feedback:

```python
# En routes/ai.py
@ai_bp.route('/classify-lead', methods=['POST'])
@jwt_required()
def classify_lead():
    # ... clasificar lead ...
    
    # Guardar para reentrenamiento
    feedback = AIFeedback(
        lead_id=lead.id,
        predicted_urgency=result['urgency'],
        confidence=result['confidence'],
        correct=None  # Se actualiza después con feedback del usuario
    )
    db.session.add(feedback)
    db.session.commit()
```

### Reentrenar con Datos Nuevos

1. Exporta leads con feedback confirmado
2. Añádelos a `train.json` y `responses.json`
3. Re-ejecuta `python train_all.py`
4. Reinicia el servicio ML

## 🔧 Optimización

### Quantization (reducir tamaño y acelerar)

```python
from transformers import AutoModelForSequenceClassification
from optimum.onnxruntime import ORTModelForSequenceClassification

# Convertir a ONNX
model = AutoModelForSequenceClassification.from_pretrained("models/urgency_classifier")
ort_model = ORTModelForSequenceClassification.from_pretrained(
    "models/urgency_classifier",
    export=True
)
ort_model.save_pretrained("models/urgency_classifier_optimized")
```

### GPU en Producción

Si tienes GPU disponible:

```yaml
# docker-compose.yml
ml-service:
  # ...
  deploy:
    resources:
      reservations:
        devices:
          - driver: nvidia
            count: 1
            capabilities: [gpu]
```

## 📈 Métricas Esperadas

| Métrica | Valor Inicial | Con Más Datos |
|---------|---------------|---------------|
| Accuracy Clasificador | 75-85% | 90-95% |
| Latencia Clasificación | 50ms CPU | 20ms GPU |
| Latencia Generación | 200ms CPU | 80ms GPU |
| Tamaño Modelos | ~500MB | ~500MB |

## 🐛 Troubleshooting

### Error: "Modelos no encontrados"

```bash
# Verifica que los modelos estén entrenados
ls backend/ml_service/models/

# Si no existen, entrena:
cd backend/ml_service
python train_all.py
```

### Error: Out of Memory

Reduce `batch_size` en los scripts de entrenamiento:

```python
# En train_classifier.py y train_generator.py
results = trainer.train(
    batch_size=2,  # Reducir de 4 a 2
    # ...
)
```

### Inferencia muy lenta

- Verifica que uses GPU si está disponible
- Considera usar ONNX para optimización
- Aumenta memoria asignada al contenedor

## 📚 Recursos

- [HuggingFace Transformers](https://huggingface.co/docs/transformers)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [BERT Paper](https://arxiv.org/abs/1810.04805)
- [T5 Paper](https://arxiv.org/abs/1910.10683)

---

**Desarrollado con ❤️ para Leads AI**
