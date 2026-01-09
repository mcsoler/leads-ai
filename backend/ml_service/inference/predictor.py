"""
Predictor para inferencia en tiempo real con los modelos entrenados.
"""

import torch
from transformers import (
    AutoModelForSequenceClassification,
    AutoModelForSeq2SeqLM,
    AutoTokenizer,
    pipeline
)
from typing import Dict, Optional
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LeadUrgencyClassifier:
    """Clasificador de urgencia de leads"""
    
    LABEL_MAP = {
        0: "URGENT",
        1: "HIGH",
        2: "MEDIUM",
        3: "LOW"
    }
    
    def __init__(self, model_path: str):
        """
        Args:
            model_path: Path al modelo entrenado
        """
        logger.info(f"Cargando clasificador de urgencia desde: {model_path}")
        
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Usando dispositivo: {self.device}")
        
        # Cargar modelo y tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_path)
        self.model.to(self.device)
        self.model.eval()
        
        logger.info("✅ Clasificador cargado correctamente")
    
    def predict(self, text: str) -> Dict:
        """
        Clasifica la urgencia de un lead
        
        Args:
            text: Mensaje del lead
            
        Returns:
            {
                'urgency': 'URGENT|HIGH|MEDIUM|LOW',
                'confidence': float (0-1),
                'probabilities': dict con todas las probabilidades
            }
        """
        # Tokenizar
        inputs = self.tokenizer(
            text,
            return_tensors="pt",
            truncation=True,
            max_length=256,
            padding=True
        )
        
        # Mover a dispositivo
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        # Inferencia
        with torch.no_grad():
            outputs = self.model(**inputs)
            logits = outputs.logits
            probabilities = torch.softmax(logits, dim=-1)[0]
        
        # Obtener predicción
        pred_idx = torch.argmax(probabilities).item()
        urgency = self.LABEL_MAP[pred_idx]
        confidence = probabilities[pred_idx].item()
        
        # Todas las probabilidades
        all_probs = {
            self.LABEL_MAP[i]: prob.item() 
            for i, prob in enumerate(probabilities)
        }
        
        return {
            'urgency': urgency,
            'confidence': round(confidence, 4),
            'probabilities': all_probs,
            'reasoning': self._get_reasoning(urgency, confidence, text)
        }
    
    def _get_reasoning(self, urgency: str, confidence: float, text: str) -> str:
        """Genera explicación de la clasificación"""
        reasons = {
            'URGENT': 'El mensaje contiene indicadores de urgencia extrema',
            'HIGH': 'El lead muestra alto interés y capacidad de compra',
            'MEDIUM': 'El lead tiene interés moderado, requiere seguimiento',
            'LOW': 'El lead está en fase exploratoria inicial'
        }
        
        base_reason = reasons.get(urgency, '')
        
        # Añadir palabras clave detectadas
        urgent_keywords = ['urgente', 'ya', 'rápido', 'inmediatamente', 'necesito']
        found_keywords = [kw for kw in urgent_keywords if kw in text.lower()]
        
        if found_keywords:
            base_reason += f". Palabras clave detectadas: {', '.join(found_keywords)}"
        
        return base_reason


class ResponseGenerator:
    """Generador de respuestas automáticas"""
    
    def __init__(self, model_path: str):
        """
        Args:
            model_path: Path al modelo entrenado
        """
        logger.info(f"Cargando generador de respuestas desde: {model_path}")
        
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        # Cargar modelo y tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(model_path)
        self.model.to(self.device)
        self.model.eval()
        
        logger.info("✅ Generador cargado correctamente")
    
    def generate(
        self,
        lead_message: str,
        lead_info: Dict,
        max_length: int = 256,
        temperature: float = 0.7
    ) -> str:
        """
        Genera una respuesta automática personalizada
        
        Args:
            lead_message: Mensaje original del lead
            lead_info: Información del lead (name, urgency, budget, etc)
            max_length: Longitud máxima de la respuesta
            temperature: Temperature para generación (0-1)
            
        Returns:
            str: Respuesta generada
        """
        # Construir prompt
        prompt = self._build_prompt(lead_message, lead_info)
        
        # Tokenizar
        inputs = self.tokenizer(
            prompt,
            return_tensors="pt",
            truncation=True,
            max_length=512
        )
        
        # Mover a dispositivo
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        # Generar
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_length=max_length,
                num_beams=4,
                temperature=temperature,
                do_sample=True if temperature > 0 else False,
                top_p=0.9,
                no_repeat_ngram_size=3,
                early_stopping=True
            )
        
        # Decodificar
        response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        return response
    
    def _build_prompt(self, message: str, lead_info: Dict) -> str:
        """Construye el prompt para el modelo"""
        prompt = f"""Genera una respuesta profesional para este lead inmobiliario:

Mensaje del lead: {message}
Nombre: {lead_info.get('name', 'Cliente')}
Nivel de urgencia: {lead_info.get('urgency', 'MEDIUM')}
Presupuesto: {lead_info.get('budget', 'No especificado')}
Ubicación: {lead_info.get('location', 'No especificada')}

Respuesta:"""
        
        return prompt


class LeadAIPredictor:
    """
    Predictor completo que combina clasificación y generación
    """
    
    def __init__(
        self,
        classifier_path: str = "../models/urgency_classifier",
        generator_path: str = "../models/response_generator"
    ):
        """
        Args:
            classifier_path: Path al clasificador entrenado
            generator_path: Path al generador entrenado
        """
        self.classifier = LeadUrgencyClassifier(classifier_path)
        self.generator = ResponseGenerator(generator_path)
        
        logger.info("✅ LeadAIPredictor inicializado correctamente")
    
    def process_lead(
        self,
        message: str,
        lead_info: Optional[Dict] = None
    ) -> Dict:
        """
        Procesa un lead completamente: clasifica urgencia y genera respuesta
        
        Args:
            message: Mensaje del lead
            lead_info: Información adicional del lead
            
        Returns:
            {
                'classification': {...},
                'response': str
            }
        """
        # 1. Clasificar urgencia
        classification = self.classifier.predict(message)
        
        # 2. Preparar info para el generador
        if lead_info is None:
            lead_info = {}
        
        lead_info['urgency'] = classification['urgency']
        
        # 3. Generar respuesta
        response = self.generator.generate(message, lead_info)
        
        return {
            'classification': classification,
            'generated_response': response
        }


# Instancia global del predictor (se carga al inicio del servicio)
_predictor: Optional[LeadAIPredictor] = None


def get_predictor() -> LeadAIPredictor:
    """
    Obtiene la instancia global del predictor (Singleton pattern)
    """
    global _predictor
    
    if _predictor is None:
        logger.info("Inicializando predictor global...")
        _predictor = LeadAIPredictor()
    
    return _predictor
