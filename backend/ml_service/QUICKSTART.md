# 🚀 Guía Rápida - ML Service

## ⚡ TL;DR - Comandos Rápidos

```bash
# 1. Instalar dependencias
cd backend/ml_service
pip install -r requirements.txt

# 2. Entrenar modelos (toma ~25 minutos)
python train_all.py

# 3. Iniciar servicio ML
cd inference
python api.py

# 4. Probar en otra terminal
curl http://localhost:8000/health
```

## 📋 Checklist de 5 Minutos

- [ ] ✅ Python 3.11+ instalado
- [ ] ✅ 4GB+ RAM disponible
- [ ] ✅ Dependencias instaladas (`pip install -r requirements.txt`)
- [ ] ✅ Modelos entrenados (ver carpeta `models/`)
- [ ] ✅ Servicio corriendo en puerto 8000

## 🎯 Paso a Paso

### 1️⃣ Preparación (2 min)

```bash
cd /home/soler/leads-ai/backend/ml_service

# Crear entorno virtual (opcional pero recomendado)
python3 -m venv venv
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt
```

**Progreso esperado:**
```
Installing collected packages: torch, transformers, ...
Successfully installed ...
```

### 2️⃣ Entrenar Modelos (20-30 min)

```bash
python train_all.py
```

**Salida esperada:**
```
============================================================
🚀 INICIANDO ENTRENAMIENTO DE MODELOS
============================================================
🖥️  Dispositivo: cpu
✅ Datos de entrenamiento encontrados

============================================================
📊 PASO 1/2: Entrenando Clasificador de Urgencia
============================================================
Cargando tokenizer: dccuchile/bert-base-spanish-wwm-cased
Cargando modelo: dccuchile/bert-base-spanish-wwm-cased
...
✅ Clasificador entrenado: Accuracy = 0.8750

============================================================
🤖 PASO 2/2: Entrenando Generador de Respuestas
============================================================
...
✅ Generador entrenado: Loss = 1.2345

============================================================
🎉 ENTRENAMIENTO COMPLETADO
============================================================
```

### 3️⃣ Verificar Modelos (30 seg)

```bash
ls -lh models/

# Deberías ver:
# models/
# ├── urgency_classifier/       (~250MB)
# └── response_generator/       (~300MB)
```

### 4️⃣ Iniciar Servicio (10 seg)

```bash
cd inference
python api.py
```

**Salida esperada:**
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
🚀 Iniciando servicio ML...
Cargando clasificador de urgencia desde: ../models/urgency_classifier
Usando dispositivo: cpu
✅ Clasificador cargado correctamente
Cargando generador de respuestas desde: ../models/response_generator
✅ Generador cargado correctamente
✅ LeadAIPredictor inicializado correctamente
✅ Modelos cargados correctamente
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 5️⃣ Probar Servicio (1 min)

**Test 1: Health Check**
```bash
curl http://localhost:8000/health
```

**Respuesta esperada:**
```json
{
  "status": "healthy",
  "models_loaded": true,
  "device": "cpu"
}
```

**Test 2: Clasificar Urgencia**
```bash
curl -X POST http://localhost:8000/classify \
  -H "Content-Type: application/json" \
  -d '{"message": "Necesito vender mi casa URGENTE por traslado"}'
```

**Respuesta esperada:**
```json
{
  "urgency": "URGENT",
  "confidence": 0.92,
  "probabilities": {
    "URGENT": 0.92,
    "HIGH": 0.05,
    "MEDIUM": 0.02,
    "LOW": 0.01
  },
  "reasoning": "El mensaje contiene indicadores de urgencia extrema. Palabras clave: urgente, necesito"
}
```

**Test 3: Generar Respuesta**
```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Busco piso en Madrid",
    "lead_info": {
      "name": "Laura",
      "urgency": "HIGH",
      "budget": 300000
    }
  }'
```

**Test 4: Procesar Lead Completo**
```bash
curl -X POST http://localhost:8000/process \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Me caso en 3 meses y necesito piso YA",
    "lead_info": {"name": "María", "budget": 220000}
  }'
```

## 🌐 Documentación Interactiva

Una vez iniciado el servicio, visita:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

Aquí puedes probar todos los endpoints interactivamente.

## 🐳 Opción Docker (Alternativa)

Si prefieres usar Docker:

```bash
# Construir imagen
docker build -t leads-ai-ml .

# Ejecutar
docker run -p 8000:8000 \
  -v $(pwd)/models:/app/models \
  leads-ai-ml
```

## 🔗 Integrar con Backend Principal

Actualiza `backend/app/utils/classification_ai.py`:

```python
import requests
import os

class LeadClassifier:
    def __init__(self):
        # En Docker: ml-service:8000, en local: localhost:8000
        self.ml_service_url = os.getenv('ML_SERVICE_URL', 'http://localhost:8000')
    
    def classify_urgency(self, lead_data):
        """Usa el modelo local en vez de OpenAI/Claude"""
        try:
            response = requests.post(
                f"{self.ml_service_url}/classify",
                json={"message": lead_data.get('message', '')},
                timeout=5
            )
            result = response.json()
            
            return {
                'urgency': result['urgency'],
                'confidence': result['confidence'],
                'reasoning': result['reasoning']
            }
        except Exception as e:
            # Fallback en caso de error
            return {
                'urgency': 'MEDIUM',
                'confidence': 0.5,
                'reasoning': f'Error en ML service: {e}'
            }
```

## 🎨 Ejemplos de Uso

### Python
```python
import requests

# Clasificar
response = requests.post(
    'http://localhost:8000/classify',
    json={'message': 'Necesito vender urgente'}
)
print(response.json())

# Generar respuesta
response = requests.post(
    'http://localhost:8000/generate',
    json={
        'message': 'Busco casa en Valencia',
        'lead_info': {'name': 'Pedro', 'urgency': 'HIGH'}
    }
)
print(response.json()['response'])
```

### JavaScript (Node.js)
```javascript
const axios = require('axios');

// Clasificar
const classify = async (message) => {
  const response = await axios.post('http://localhost:8000/classify', {
    message: message
  });
  return response.data;
};

// Usar
classify('Necesito vender mi casa YA').then(console.log);
```

### cURL
```bash
# Clasificar
curl -X POST http://localhost:8000/classify \
  -H "Content-Type: application/json" \
  -d '{"message": "Tu mensaje aquí"}'

# Generar
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Tu mensaje",
    "lead_info": {"name": "Nombre", "urgency": "HIGH"}
  }'
```

## 📊 Mejorar los Modelos

### 1. Añadir más datos de entrenamiento

Edita `data/train.json`:
```json
[
  {
    "text": "Tu ejemplo real de lead",
    "label": "URGENT",
    "metadata": {"budget": 200000}
  },
  // ... añadir 50-100 ejemplos más
]
```

### 2. Reentrenar
```bash
python train_all.py
```

### 3. Reiniciar servicio
```bash
cd inference
python api.py
```

## ❓ Troubleshooting Rápido

| Problema | Solución |
|----------|----------|
| `ModuleNotFoundError: transformers` | `pip install -r requirements.txt` |
| `Modelos no encontrados` | Ejecuta `python train_all.py` |
| `Port 8000 already in use` | Cambia puerto: `uvicorn api:app --port 8001` |
| `Out of memory` | Reduce batch_size en train scripts |
| Servicio muy lento | Considera usar GPU o quantization |

## 📞 Obtener Ayuda

- 📖 Ver README completo: `less README.md`
- 🐛 Revisar logs del servicio
- 💬 Issues en el repo

## ✅ Próximos Pasos

1. ✅ Entrena con más datos reales de tu negocio
2. ✅ Integra con el backend Flask principal
3. ✅ Añade al docker-compose.yml
4. ✅ Configura mejora continua con feedback
5. ✅ Monitorea métricas de precisión

---

**¡Listo! Tu sistema ahora usa IA 100% local y personalizada** 🎉
