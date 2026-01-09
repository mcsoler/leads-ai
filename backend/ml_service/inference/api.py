"""
API FastAPI para servir los modelos de ML de forma independiente.
Este microservicio se comunica con el backend principal.
"""

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict
import logging
from contextlib import asynccontextmanager

from predictor import get_predictor, LeadAIPredictor

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Variable global para el predictor
predictor: Optional[LeadAIPredictor] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestión del ciclo de vida de la aplicación"""
    global predictor
    
    # Startup: Cargar modelos
    logger.info("🚀 Iniciando servicio ML...")
    try:
        predictor = get_predictor()
        logger.info("✅ Modelos cargados correctamente")
    except Exception as e:
        logger.error(f"❌ Error cargando modelos: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("🛑 Cerrando servicio ML...")


# Crear aplicación FastAPI
app = FastAPI(
    title="Leads AI - ML Service",
    description="Servicio de Machine Learning para clasificación y generación de respuestas",
    version="1.0.0",
    lifespan=lifespan
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, especificar dominios
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Modelos Pydantic para requests/responses
class ClassifyRequest(BaseModel):
    """Request para clasificación de urgencia"""
    message: str = Field(..., description="Mensaje del lead", min_length=5)
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Necesito vender mi casa urgentemente. Tengo que mudarme en 2 semanas."
            }
        }


class ClassifyResponse(BaseModel):
    """Response de clasificación"""
    urgency: str = Field(..., description="Nivel de urgencia: URGENT, HIGH, MEDIUM, LOW")
    confidence: float = Field(..., description="Confianza de la predicción (0-1)")
    probabilities: Dict[str, float] = Field(..., description="Probabilidades de cada clase")
    reasoning: str = Field(..., description="Explicación de la clasificación")


class GenerateRequest(BaseModel):
    """Request para generación de respuesta"""
    message: str = Field(..., description="Mensaje del lead")
    lead_info: Dict = Field(
        default_factory=dict,
        description="Información adicional del lead"
    )
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Temperature para generación"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Estoy buscando un piso en Madrid centro",
                "lead_info": {
                    "name": "Laura",
                    "urgency": "HIGH",
                    "budget": 300000,
                    "location": "Madrid centro"
                },
                "temperature": 0.7
            }
        }


class GenerateResponse(BaseModel):
    """Response de generación"""
    response: str = Field(..., description="Respuesta generada")


class ProcessLeadRequest(BaseModel):
    """Request para procesamiento completo de lead"""
    message: str = Field(..., description="Mensaje del lead")
    lead_info: Optional[Dict] = Field(
        default=None,
        description="Información adicional del lead"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Necesito vender mi propiedad urgente por traslado",
                "lead_info": {
                    "name": "Carlos",
                    "budget": 250000
                }
            }
        }


class ProcessLeadResponse(BaseModel):
    """Response de procesamiento completo"""
    classification: ClassifyResponse
    generated_response: str


class HealthResponse(BaseModel):
    """Response de health check"""
    status: str
    models_loaded: bool
    device: str


# Endpoints
@app.get("/", tags=["Info"])
async def root():
    """Endpoint raíz con información del servicio"""
    return {
        "service": "Leads AI - ML Service",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "health": "/health",
            "classify": "/classify",
            "generate": "/generate",
            "process": "/process"
        }
    }


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Health check endpoint"""
    import torch
    
    if predictor is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Modelos no cargados"
        )
    
    return {
        "status": "healthy",
        "models_loaded": True,
        "device": "cuda" if torch.cuda.is_available() else "cpu"
    }


@app.post("/classify", response_model=ClassifyResponse, tags=["Classification"])
async def classify_urgency(request: ClassifyRequest):
    """
    Clasifica la urgencia de un lead basándose en su mensaje
    
    - **message**: El mensaje del lead a clasificar
    
    Retorna la urgencia predicha con su confianza y probabilidades
    """
    if predictor is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Modelos no disponibles"
        )
    
    try:
        result = predictor.classifier.predict(request.message)
        return ClassifyResponse(**result)
    
    except Exception as e:
        logger.error(f"Error en clasificación: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error procesando clasificación: {str(e)}"
        )


@app.post("/generate", response_model=GenerateResponse, tags=["Generation"])
async def generate_response(request: GenerateRequest):
    """
    Genera una respuesta automática personalizada para un lead
    
    - **message**: Mensaje del lead
    - **lead_info**: Información adicional (nombre, urgencia, presupuesto, etc)
    - **temperature**: Control de creatividad (0-1)
    
    Retorna la respuesta generada
    """
    if predictor is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Modelos no disponibles"
        )
    
    try:
        response = predictor.generator.generate(
            lead_message=request.message,
            lead_info=request.lead_info,
            temperature=request.temperature
        )
        
        return GenerateResponse(response=response)
    
    except Exception as e:
        logger.error(f"Error en generación: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generando respuesta: {str(e)}"
        )


@app.post("/process", response_model=ProcessLeadResponse, tags=["Processing"])
async def process_lead(request: ProcessLeadRequest):
    """
    Procesa un lead completamente: clasifica urgencia y genera respuesta
    
    - **message**: Mensaje del lead
    - **lead_info**: Información adicional del lead (opcional)
    
    Retorna tanto la clasificación como la respuesta generada
    """
    if predictor is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Modelos no disponibles"
        )
    
    try:
        result = predictor.process_lead(
            message=request.message,
            lead_info=request.lead_info
        )
        
        return ProcessLeadResponse(
            classification=ClassifyResponse(**result['classification']),
            generated_response=result['generated_response']
        )
    
    except Exception as e:
        logger.error(f"Error en procesamiento: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error procesando lead: {str(e)}"
        )


@app.get("/models/info", tags=["Info"])
async def models_info():
    """Información sobre los modelos cargados"""
    if predictor is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Modelos no disponibles"
        )
    
    import torch
    
    return {
        "classifier": {
            "type": "BERT-based Sequence Classification",
            "classes": ["URGENT", "HIGH", "MEDIUM", "LOW"],
            "base_model": "dccuchile/bert-base-spanish-wwm-cased"
        },
        "generator": {
            "type": "T5-based Seq2Seq",
            "base_model": "google/flan-t5-small"
        },
        "device": "cuda" if torch.cuda.is_available() else "cpu",
        "ready": True
    }


if __name__ == "__main__":
    import uvicorn
    
    # Ejecutar servidor
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=False,  # Desactivar en producción
        log_level="info"
    )
