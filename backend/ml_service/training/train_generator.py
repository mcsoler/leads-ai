"""
Script para entrenar el modelo generativo de respuestas automáticas.
Usa T5 pre-entrenado en español para generar respuestas personalizadas.
"""

import json
from pathlib import Path
from typing import Dict, List

import torch
from datasets import Dataset
from transformers import (
    AutoModelForSeq2SeqLM,
    AutoTokenizer,
    DataCollatorForSeq2Seq,
    Seq2SeqTrainer,
    Seq2SeqTrainingArguments,
)


class ResponseGeneratorTrainer:
    """Entrena el modelo de generación de respuestas automáticas"""
    
    def __init__(
        self,
        model_name: str = "google/flan-t5-small",
        output_dir: str = "../models/response_generator",
        data_path: str = "../data/responses.json"
    ):
        """
        Args:
            model_name: Modelo pre-entrenado (T5, mT5, BART)
            output_dir: Directorio de salida
            data_path: Path a datos de entrenamiento
        """
        self.model_name = model_name
        self.output_dir = output_dir
        self.data_path = data_path
        
        # Crear directorio
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        # Cargar tokenizer y modelo
        print(f"Cargando tokenizer: {model_name}")
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        
        print(f"Cargando modelo: {model_name}")
        self.model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
        
    def load_data(self) -> Dataset:
        """Carga y prepara los datos de entrenamiento"""
        print(f"Cargando datos desde: {self.data_path}")
        
        with open(self.data_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Construir prompts estructurados
        inputs = []
        outputs = []
        
        for item in data:
            # Crear prompt con información del lead
            lead_info = item['lead_info']
            
            prompt = f"""Genera una respuesta profesional para este lead inmobiliario:

Mensaje del lead: {item['lead_message']}
Nombre: {lead_info.get('name', 'Cliente')}
Nivel de urgencia: {lead_info.get('urgency', 'MEDIUM')}
Presupuesto: {lead_info.get('budget', 'No especificado')}
Ubicación: {lead_info.get('location', 'No especificada')}

Respuesta:"""
            
            inputs.append(prompt)
            outputs.append(item['response'])
        
        print(f"Total de ejemplos: {len(inputs)}")
        
        # Crear dataset
        dataset = Dataset.from_dict({
            'input_text': inputs,
            'output_text': outputs
        })
        
        # Tokenizar
        dataset = dataset.map(
            self._preprocess_function,
            batched=True,
            remove_columns=['input_text', 'output_text']
        )
        
        return dataset
    
    def _preprocess_function(self, examples):
        """Preprocesa y tokeniza los datos"""
        # Tokenizar inputs
        model_inputs = self.tokenizer(
            examples['input_text'],
            max_length=512,
            truncation=True,
            padding='max_length'
        )
        
        # Tokenizar outputs
        labels = self.tokenizer(
            examples['output_text'],
            max_length=256,
            truncation=True,
            padding='max_length'
        )
        
        model_inputs['labels'] = labels['input_ids']
        return model_inputs
    
    def train(
        self,
        num_epochs: int = 20,
        batch_size: int = 2,
        learning_rate: float = 3e-4
    ):
        """Entrena el modelo generativo"""
        print("\n=== Iniciando entrenamiento del generador ===")
        
        # Cargar datos
        dataset = self.load_data()
        
        # Split train/val (90/10 porque el dataset es pequeño)
        split_dataset = dataset.train_test_split(test_size=0.1, seed=42)
        train_dataset = split_dataset['train']
        val_dataset = split_dataset['test']
        
        print(f"Training samples: {len(train_dataset)}")
        print(f"Validation samples: {len(val_dataset)}")
        
        # Argumentos de entrenamiento
        training_args = Seq2SeqTrainingArguments(
            output_dir=self.output_dir,
            num_train_epochs=num_epochs,
            per_device_train_batch_size=batch_size,
            per_device_eval_batch_size=batch_size,
            learning_rate=learning_rate,
            weight_decay=0.01,
            eval_strategy="epoch",
            save_strategy="epoch",
            load_best_model_at_end=True,
            metric_for_best_model="loss",
            predict_with_generate=True,
            generation_max_length=256,
            logging_dir=f"{self.output_dir}/logs",
            logging_steps=5,
            warmup_steps=50,
            fp16=torch.cuda.is_available(),  # Mixed precision si hay GPU
        )
        
        # Data collator
        data_collator = DataCollatorForSeq2Seq(
            tokenizer=self.tokenizer,
            model=self.model
        )
        
        # Trainer
        trainer = Seq2SeqTrainer(
            model=self.model,
            args=training_args,
            train_dataset=train_dataset,
            eval_dataset=val_dataset,
            data_collator=data_collator,
        )
        
        # Entrenar
        print("\nEntrenando modelo...")
        trainer.train()
        
        # Evaluar
        print("\nEvaluando modelo...")
        results = trainer.evaluate()
        print(f"Resultados de validación: {results}")
        
        # Guardar modelo
        print(f"\nGuardando modelo en: {self.output_dir}")
        trainer.save_model(self.output_dir)
        self.tokenizer.save_pretrained(self.output_dir)
        
        # Probar generación
        print("\n=== Prueba de Generación ===")
        self._test_generation()
        
        print("\n✅ Entrenamiento del generador completado!")
        
        return results
    
    def _test_generation(self):
        """Prueba el modelo con ejemplos"""
        test_prompts = [
            {
                "message": "Necesito vender mi casa urgente",
                "name": "Juan",
                "urgency": "URGENT"
            },
            {
                "message": "Estoy buscando un piso en Madrid",
                "name": "María",
                "urgency": "HIGH",
                "budget": 250000
            }
        ]
        
        for prompt_data in test_prompts:
            prompt = f"""Genera una respuesta profesional para este lead inmobiliario:

Mensaje del lead: {prompt_data['message']}
Nombre: {prompt_data['name']}
Nivel de urgencia: {prompt_data['urgency']}
Presupuesto: {prompt_data.get('budget', 'No especificado')}

Respuesta:"""
            
            inputs = self.tokenizer(prompt, return_tensors="pt", max_length=512, truncation=True)
            
            # Mover a GPU si está disponible
            if torch.cuda.is_available():
                inputs = {k: v.cuda() for k, v in inputs.items()}
                self.model = self.model.cuda()
            
            # Generar
            outputs = self.model.generate(
                **inputs,
                max_length=256,
                num_beams=4,
                temperature=0.7,
                do_sample=True,
                top_p=0.9
            )
            
            response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            print(f"\n📩 Mensaje: {prompt_data['message']}")
            print(f"🤖 Respuesta generada: {response}")


def main():
    """Función principal"""
    # Verificar GPU
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Usando dispositivo: {device}")
    
    # Crear trainer
    trainer = ResponseGeneratorTrainer(
        model_name="google/flan-t5-small",  # Usar flan-t5-base para mejor calidad
        output_dir="../models/response_generator",
        data_path="../data/responses.json"
    )
    
    # Entrenar
    results = trainer.train(
        num_epochs=30,  # Más épocas por dataset pequeño
        batch_size=2,   # Batch pequeño
        learning_rate=3e-4
    )
    
    print(f"\n🎯 Loss final: {results['eval_loss']:.4f}")


if __name__ == "__main__":
    main()
