import os
import json
import requests
from datetime import datetime
from typing import Dict, Any, Tuple, Optional

# Para usar diferentes proveedores de IA
try:
    import openai
except ImportError:
    openai = None

def get_ai_provider_config():
    """Obtener configuración del proveedor de IA"""
    return {
        'openai': {
            'api_key': os.environ.get('OPENAI_API_KEY'),
            'model': 'gpt-3.5-turbo',
            'available': bool(openai and os.environ.get('OPENAI_API_KEY'))
        },
        'claude': {
            'api_key': os.environ.get('CLAUDE_API_KEY'),
            'model': 'claude-3-sonnet-20240229',
            'available': bool(os.environ.get('CLAUDE_API_KEY'))
        },
        'gemini': {
            'api_key': os.environ.get('GEMINI_API_KEY'),
            'model': 'gemini-pro',
            'available': bool(os.environ.get('GEMINI_API_KEY'))
        }
    }

def classify_lead_urgency(message: str, lead_data: Dict[str, Any], provider: str = 'auto') -> Tuple[str, str]:
    """
    Clasificar la urgencia de un lead usando IA
    
    Args:
        message: Mensaje del lead
        lead_data: Datos adicionales del lead
        provider: Proveedor de IA ('auto', 'openai', 'claude', 'gemini')
        
    Returns:
        Tuple con (urgency_level, classification_explanation)
    """
    
    # Configurar proveedor
    config = get_ai_provider_config()
    
    if provider == 'auto':
        # Seleccionar primer proveedor disponible
        for prov, conf in config.items():
            if conf['available']:
                provider = prov
                break
        else:
            # Fallback a clasificación simple si no hay IA
            return _simple_classification(message, lead_data)
    
    if provider not in config or not config[provider]['available']:
        return _simple_classification(message, lead_data)
    
    # Construir prompt
    prompt = _build_classification_prompt(message, lead_data)
    
    try:
        if provider == 'openai':
            return _classify_with_openai(prompt, config[provider])
        elif provider == 'claude':
            return _classify_with_claude(prompt, config[provider])
        elif provider == 'gemini':
            return _classify_with_gemini(prompt, config[provider])
        else:
            return _simple_classification(message, lead_data)
            
    except Exception as e:
        print(f"Error en clasificación IA ({provider}): {e}")
        return _simple_classification(message, lead_data)

def _build_classification_prompt(message: str, lead_data: Dict[str, Any]) -> str:
    """Construir prompt para clasificación"""
    
    prompt = f"""
Eres un experto en clasificación de leads inmobiliarios. Analiza el siguiente mensaje y datos del lead para determinar su nivel de urgencia.

MENSAJE DEL LEAD:
{message}

DATOS ADICIONALES:
- Canal: {lead_data.get('channel', 'N/A')}
- Tipo de propiedad: {lead_data.get('property_type', 'N/A')}
- Presupuesto: {lead_data.get('budget', 'N/A')}
- Ubicación: {lead_data.get('location', 'N/A')}
- Teléfono proporcionado: {'Sí' if lead_data.get('phone') else 'No'}

CRITERIOS DE CLASIFICACIÓN:
- URGENT: Cliente listo para comprar/rentar inmediatamente, menciona plazos específicos cortos, presupuesto definido alto
- HIGH: Cliente muy interesado, presupuesto definido, menciona plazos específicos
- MEDIUM: Cliente interesado, consulta específica, algunos detalles proporcionados
- LOW: Consulta general, sin urgencia aparente, información limitada

Responde ÚNICAMENTE en formato JSON:
{{
    "urgency": "urgent|high|medium|low",
    "classification": "Explicación detallada de por qué se asignó esta urgencia, mencionando factores clave del mensaje",
    "confidence": 0.85
}}
"""
    
    return prompt

def _classify_with_openai(prompt: str, config: Dict[str, Any]) -> Tuple[str, str]:
    """Clasificar usando OpenAI"""
    if not openai:
        raise ImportError("OpenAI library not available")
    
    openai.api_key = config['api_key']
    
    response = openai.ChatCompletion.create(
        model=config['model'],
        messages=[
            {"role": "system", "content": "Eres un experto clasificador de leads inmobiliarios."},
            {"role": "user", "content": prompt}
        ],
        max_tokens=300,
        temperature=0.3
    )
    
    result = response.choices[0].message.content.strip()
    return _parse_ai_response(result)

def _classify_with_claude(prompt: str, config: Dict[str, Any]) -> Tuple[str, str]:
    """Clasificar usando Claude (Anthropic)"""
    
    headers = {
        'Content-Type': 'application/json',
        'X-API-Key': config['api_key'],
        'anthropic-version': '2023-06-01'
    }
    
    data = {
        'model': config['model'],
        'max_tokens': 300,
        'messages': [
            {
                'role': 'user',
                'content': prompt
            }
        ]
    }
    
    response = requests.post(
        'https://api.anthropic.com/v1/messages',
        headers=headers,
        json=data
    )
    
    if response.status_code != 200:
        raise Exception(f"Claude API error: {response.status_code}")
    
    result = response.json()['content'][0]['text']
    return _parse_ai_response(result)

def _classify_with_gemini(prompt: str, config: Dict[str, Any]) -> Tuple[str, str]:
    """Clasificar usando Gemini"""
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key={config['api_key']}"
    
    data = {
        "contents": [{
            "parts": [{
                "text": prompt
            }]
        }],
        "generationConfig": {
            "temperature": 0.3,
            "maxOutputTokens": 300
        }
    }
    
    response = requests.post(url, json=data)
    
    if response.status_code != 200:
        raise Exception(f"Gemini API error: {response.status_code}")
    
    result = response.json()['candidates'][0]['content']['parts'][0]['text']
    return _parse_ai_response(result)

def _parse_ai_response(response: str) -> Tuple[str, str]:
    """Parsear respuesta de IA"""
    try:
        # Buscar JSON en la respuesta
        start = response.find('{')
        end = response.rfind('}') + 1
        
        if start == -1 or end == 0:
            raise ValueError("No JSON found in response")
        
        json_str = response[start:end]
        data = json.loads(json_str)
        
        urgency = data.get('urgency', 'medium').lower()
        classification = data.get('classification', 'Clasificado automáticamente')
        
        # Validar urgency
        if urgency not in ['urgent', 'high', 'medium', 'low']:
            urgency = 'medium'
        
        return urgency, classification
        
    except Exception as e:
        print(f"Error parsing AI response: {e}")
        return 'medium', f'Error en clasificación IA: {str(e)}'

def _simple_classification(message: str, lead_data: Dict[str, Any]) -> Tuple[str, str]:
    """Clasificación simple basada en reglas si no hay IA disponible"""
    
    message_lower = message.lower()
    score = 0
    factors = []
    
    # Palabras de urgencia
    urgent_words = ['urgente', 'inmediatamente', 'hoy', 'ya', 'rápido', 'necesito ya']
    high_words = ['pronto', 'esta semana', 'interesado', 'comprar', 'decidir']
    
    for word in urgent_words:
        if word in message_lower:
            score += 3
            factors.append(f"Palabra urgente: '{word}'")
    
    for word in high_words:
        if word in message_lower:
            score += 2
            factors.append(f"Palabra de interés: '{word}'")
    
    # Presupuesto definido
    budget = lead_data.get('budget')
    if budget and budget > 0:
        score += 2
        factors.append(f"Presupuesto definido: ${budget:,.2f}")
    
    # Teléfono proporcionado
    if lead_data.get('phone'):
        score += 1
        factors.append("Teléfono proporcionado")
    
    # Información específica
    if lead_data.get('property_type') and lead_data.get('location'):
        score += 1
        factors.append("Información específica proporcionada")
    
    # Determinar urgencia
    if score >= 6:
        urgency = 'urgent'
        explanation = f"URGENTE - Puntuación: {score}. Factores: {', '.join(factors)}"
    elif score >= 4:
        urgency = 'high'
        explanation = f"ALTA - Puntuación: {score}. Factores: {', '.join(factors)}"
    elif score >= 2:
        urgency = 'medium' 
        explanation = f"MEDIA - Puntuación: {score}. Factores: {', '.join(factors)}"
    else:
        urgency = 'low'
        explanation = f"BAJA - Puntuación: {score}. Factores: {', '.join(factors) if factors else 'Consulta general'}"
    
    return urgency, explanation

def generate_auto_response(lead: Dict[str, Any], message_type: str = 'welcome', context: str = '') -> str:
    """
    Generar respuesta automática personalizada
    
    Args:
        lead: Datos del lead
        message_type: Tipo de mensaje ('welcome', 'follow_up', 'response')
        context: Contexto adicional
    """
    
    config = get_ai_provider_config()
    provider = None
    
    # Buscar proveedor disponible
    for prov, conf in config.items():
        if conf['available']:
            provider = prov
            break
    
    if not provider:
        return _generate_template_response(lead, message_type)
    
    try:
        prompt = _build_response_prompt(lead, message_type, context)
        
        if provider == 'openai':
            return _generate_response_openai(prompt, config[provider])
        elif provider == 'claude':
            return _generate_response_claude(prompt, config[provider])
        elif provider == 'gemini':
            return _generate_response_gemini(prompt, config[provider])
        else:
            return _generate_template_response(lead, message_type)
            
    except Exception as e:
        print(f"Error generando respuesta IA: {e}")
        return _generate_template_response(lead, message_type)

def _build_response_prompt(lead: Dict[str, Any], message_type: str, context: str) -> str:
    """Construir prompt para generación de respuesta"""
    
    name = lead.get('first_name', 'Cliente')
    property_type = lead.get('property_type', 'propiedad')
    location = lead.get('location', 'zona de interés')
    budget = f"${lead['budget']:,.2f}" if lead.get('budget') else 'presupuesto indicado'
    
    if message_type == 'welcome':
        prompt = f"""
Genera una respuesta de bienvenida personalizada para un lead inmobiliario:

INFORMACIÓN DEL LEAD:
- Nombre: {name}
- Email: {lead.get('email', '')}
- Teléfono: {lead.get('phone', 'No proporcionado')}
- Tipo de propiedad: {property_type}
- Ubicación: {location}
- Presupuesto: {budget}
- Mensaje original: {lead.get('message', '')}

INSTRUCCIONES:
- Saluda cordialmente usando su nombre
- Agradece su interés
- Confirma los detalles que proporcionó
- Ofrece ayuda específica
- Invita a contactar para más información
- Tono profesional pero cálido
- Máximo 150 palabras
- Incluye tu nombre como "Equipo de Ventas"

Respuesta:
"""
    
    elif message_type == 'follow_up':
        prompt = f"""
Genera un mensaje de seguimiento para un lead inmobiliario:

INFORMACIÓN DEL LEAD:
- Nombre: {name}
- Tipo de propiedad buscada: {property_type}
- Ubicación: {location}
- Presupuesto: {budget}

CONTEXTO ADICIONAL: {context}

INSTRUCCIONES:
- Mensaje amigable de seguimiento
- Pregunta sobre el progreso de su búsqueda
- Ofrece opciones disponibles
- Propone reunión o llamada
- Tono consultivo y servicial
- Máximo 120 palabras

Respuesta:
"""
    
    else:  # response
        prompt = f"""
Genera una respuesta personalizada para un lead inmobiliario:

INFORMACIÓN DEL LEAD:
- Nombre: {name}
- Tipo de propiedad: {property_type}
- Ubicación: {location}
- Presupuesto: {budget}

CONTEXTO: {context}

INSTRUCCIONES:
- Respuesta específica al contexto
- Información útil y relevante
- Tono profesional
- Llamada a la acción
- Máximo 130 palabras

Respuesta:
"""
    
    return prompt

def _generate_response_openai(prompt: str, config: Dict[str, Any]) -> str:
    """Generar respuesta con OpenAI"""
    openai.api_key = config['api_key']
    
    response = openai.ChatCompletion.create(
        model=config['model'],
        messages=[
            {"role": "system", "content": "Eres un experto agente inmobiliario que genera respuestas personalizadas y profesionales."},
            {"role": "user", "content": prompt}
        ],
        max_tokens=200,
        temperature=0.7
    )
    
    return response.choices[0].message.content.strip()

def _generate_response_claude(prompt: str, config: Dict[str, Any]) -> str:
    """Generar respuesta con Claude"""
    headers = {
        'Content-Type': 'application/json',
        'X-API-Key': config['api_key'],
        'anthropic-version': '2023-06-01'
    }
    
    data = {
        'model': config['model'],
        'max_tokens': 200,
        'messages': [{'role': 'user', 'content': prompt}]
    }
    
    response = requests.post(
        'https://api.anthropic.com/v1/messages',
        headers=headers,
        json=data
    )
    
    if response.status_code != 200:
        raise Exception(f"Claude API error: {response.status_code}")
    
    return response.json()['content'][0]['text']

def _generate_response_gemini(prompt: str, config: Dict[str, Any]) -> str:
    """Generar respuesta con Gemini"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key={config['api_key']}"
    
    data = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 200
        }
    }
    
    response = requests.post(url, json=data)
    
    if response.status_code != 200:
        raise Exception(f"Gemini API error: {response.status_code}")
    
    return response.json()['candidates'][0]['content']['parts'][0]['text']

def _generate_template_response(lead: Dict[str, Any], message_type: str) -> str:
    """Generar respuesta con plantilla fija"""
    
    name = lead.get('first_name', 'Cliente')
    property_type = lead.get('property_type', 'propiedad')
    
    if message_type == 'welcome':
        return f"""Hola {name},

¡Gracias por tu interés en nuestros servicios inmobiliarios! 

Hemos recibido tu consulta sobre {property_type} y nuestro equipo estará encantado de ayudarte a encontrar la propiedad perfecta para ti.

En las próximas horas nos pondremos en contacto contigo para conocer mejor tus necesidades y mostrarte las mejores opciones disponibles.

Saludos cordiales,
Equipo de Ventas"""
    
    elif message_type == 'follow_up':
        return f"""Hola {name},

Espero que te encuentres bien. Quería hacer seguimiento a tu búsqueda de {property_type}.

¿Has tenido oportunidad de revisar las opciones que te enviamos? Me encantaría conocer tus impresiones y ayudarte con cualquier pregunta que tengas.

¿Te parece si coordinamos una llamada esta semana para revisar juntos las propiedades disponibles?

Saludos,
Equipo de Ventas"""
    
    else:
        return f"""Hola {name},

Gracias por ponerte en contacto con nosotros.

Nuestro equipo revisará tu consulta y te responderemos a la brevedad con información detallada sobre las opciones que mejor se ajusten a tus necesidades.

Mientras tanto, no dudes en contactarnos si tienes alguna pregunta adicional.

Saludos cordiales,
Equipo de Ventas"""

def analyze_sentiment(message: str) -> Dict[str, Any]:
    """Analizar sentimiento del mensaje"""
    
    # Análisis simple basado en palabras
    positive_words = ['excelente', 'bueno', 'interesado', 'perfecto', 'genial', 'feliz', 'contento']
    negative_words = ['malo', 'terrible', 'problema', 'molesto', 'enojado', 'frustrado', 'decepcionado']
    neutral_words = ['consulta', 'información', 'pregunta', 'disponible']
    
    message_lower = message.lower()
    
    positive_count = sum(1 for word in positive_words if word in message_lower)
    negative_count = sum(1 for word in negative_words if word in message_lower)
    neutral_count = sum(1 for word in neutral_words if word in message_lower)
    
    total_words = len(message.split())
    
    if positive_count > negative_count:
        sentiment = 'positive'
        confidence = min(0.9, 0.5 + (positive_count / total_words * 2))
    elif negative_count > positive_count:
        sentiment = 'negative'
        confidence = min(0.9, 0.5 + (negative_count / total_words * 2))
    else:
        sentiment = 'neutral'
        confidence = 0.6
    
    return {
        'sentiment': sentiment,
        'confidence': round(confidence, 2),
        'positive_indicators': positive_count,
        'negative_indicators': negative_count,
        'neutral_indicators': neutral_count
    }