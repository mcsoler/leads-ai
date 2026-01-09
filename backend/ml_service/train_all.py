#!/usr/bin/env python3
"""
Script maestro para entrenar todos los modelos del sistema.
Entrena secuencialmente el clasificador y el generador.
"""

import sys
import os
from pathlib import Path

# Añadir paths al PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent / "training"))

import torch
import logging

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def train_all_models():
    """Entrena todos los modelos del sistema"""
    
    logger.info("="*60)
    logger.info("🚀 INICIANDO ENTRENAMIENTO DE MODELOS")
    logger.info("="*60)
    
    # Verificar dispositivo disponible
    device = "cuda" if torch.cuda.is_available() else "cpu"
    logger.info(f"🖥️  Dispositivo: {device}")
    
    if device == "cuda":
        gpu_name = torch.cuda.get_device_name(0)
        logger.info(f"🎮 GPU: {gpu_name}")
    else:
        logger.warning("⚠️  No hay GPU disponible. El entrenamiento será lento en CPU.")
    
    # Verificar que existan los datos
    data_dir = Path(__file__).parent / "data"
    train_file = data_dir / "train.json"
    responses_file = data_dir / "responses.json"
    
    if not train_file.exists():
        logger.error(f"❌ No se encontró {train_file}")
        logger.error("💡 Asegúrate de tener el archivo train.json con datos de entrenamiento")
        return False
    
    if not responses_file.exists():
        logger.error(f"❌ No se encontró {responses_file}")
        logger.error("💡 Asegúrate de tener el archivo responses.json con ejemplos de respuestas")
        return False
    
    logger.info(f"✅ Datos de entrenamiento encontrados")
    
    # ======================
    # 1. ENTRENAR CLASIFICADOR
    # ======================
    logger.info("\n" + "="*60)
    logger.info("📊 PASO 1/2: Entrenando Clasificador de Urgencia")
    logger.info("="*60)
    
    try:
        from training.train_classifier import LeadClassifierTrainer
        
        classifier_trainer = LeadClassifierTrainer(
            model_name="dccuchile/bert-base-spanish-wwm-cased",
            output_dir=str(Path(__file__).parent / "models" / "urgency_classifier"),
            data_path=str(train_file)
        )
        
        classifier_results = classifier_trainer.train(
            num_epochs=10,
            batch_size=4,
            learning_rate=2e-5
        )
        
        logger.info(f"✅ Clasificador entrenado: Accuracy = {classifier_results['eval_accuracy']:.4f}")
        
    except Exception as e:
        logger.error(f"❌ Error entrenando clasificador: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # ======================
    # 2. ENTRENAR GENERADOR
    # ======================
    logger.info("\n" + "="*60)
    logger.info("🤖 PASO 2/2: Entrenando Generador de Respuestas")
    logger.info("="*60)
    
    try:
        from training.train_generator import ResponseGeneratorTrainer
        
        generator_trainer = ResponseGeneratorTrainer(
            model_name="google/flan-t5-small",
            output_dir=str(Path(__file__).parent / "models" / "response_generator"),
            data_path=str(responses_file)
        )
        
        generator_results = generator_trainer.train(
            num_epochs=30,
            batch_size=2,
            learning_rate=3e-4
        )
        
        logger.info(f"✅ Generador entrenado: Loss = {generator_results['eval_loss']:.4f}")
        
    except Exception as e:
        logger.error(f"❌ Error entrenando generador: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # ======================
    # RESUMEN FINAL
    # ======================
    logger.info("\n" + "="*60)
    logger.info("🎉 ENTRENAMIENTO COMPLETADO")
    logger.info("="*60)
    logger.info(f"📊 Clasificador: Accuracy = {classifier_results['eval_accuracy']:.4f}")
    logger.info(f"🤖 Generador: Loss = {generator_results['eval_loss']:.4f}")
    logger.info("\n📁 Modelos guardados en:")
    logger.info(f"   - {Path(__file__).parent / 'models' / 'urgency_classifier'}")
    logger.info(f"   - {Path(__file__).parent / 'models' / 'response_generator'}")
    logger.info("\n🚀 Ahora puedes ejecutar el servicio de inferencia:")
    logger.info("   cd inference && python api.py")
    logger.info("="*60)
    
    return True


if __name__ == "__main__":
    success = train_all_models()
    sys.exit(0 if success else 1)
