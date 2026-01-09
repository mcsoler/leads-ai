"""
Script para entrenar el modelo de clasificación de urgencia de leads.
Usa BERT pre-entrenado en español y fine-tuning para 4 clases: URGENT, HIGH, MEDIUM, LOW
"""

import json
import os
from pathlib import Path
from typing import Dict, List

import torch
import numpy as np
from datasets import Dataset
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    DataCollatorWithPadding,
    Trainer,
    TrainingArguments,
)


class LeadClassifierTrainer:
    """Entrena el modelo de clasificación de urgencia de leads"""
    
    # Mapeo de etiquetas a IDs
    LABEL_MAP = {
        "URGENT": 0,
        "HIGH": 1,
        "MEDIUM": 2,
        "LOW": 3
    }
    
    ID_TO_LABEL = {v: k for k, v in LABEL_MAP.items()}
    
    def __init__(
        self,
        model_name: str = "dccuchile/bert-base-spanish-wwm-cased",
        output_dir: str = "../models/urgency_classifier",
        data_path: str = "../data/train.json"
    ):
        """
        Args:
            model_name: Nombre del modelo pre-entrenado en HuggingFace
            output_dir: Directorio donde guardar el modelo entrenado
            data_path: Path al archivo JSON con datos de entrenamiento
        """
        self.model_name = model_name
        self.output_dir = output_dir
        self.data_path = data_path
        
        # Crear directorio de salida
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        # Cargar tokenizer
        print(f"Cargando tokenizer: {model_name}")
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        
        # Cargar modelo
        print(f"Cargando modelo: {model_name}")
        self.model = AutoModelForSequenceClassification.from_pretrained(
            model_name,
            num_labels=len(self.LABEL_MAP),
            id2label=self.ID_TO_LABEL,
            label2id=self.LABEL_MAP
        )
        
    def load_data(self) -> tuple:
        """Carga y procesa los datos de entrenamiento"""
        print(f"Cargando datos desde: {self.data_path}")
        
        with open(self.data_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Extraer textos y etiquetas
        texts = [item['text'] for item in data]
        labels = [self.LABEL_MAP[item['label']] for item in data]
        
        print(f"Total de ejemplos: {len(texts)}")
        print(f"Distribución de clases: {dict(zip(*np.unique(labels, return_counts=True)))}")
        
        # Split train/validation (80/20)
        train_texts, val_texts, train_labels, val_labels = train_test_split(
            texts, labels, test_size=0.2, random_state=42, stratify=labels
        )
        
        # Crear datasets
        train_dataset = Dataset.from_dict({
            'text': train_texts,
            'label': train_labels
        })
        
        val_dataset = Dataset.from_dict({
            'text': val_texts,
            'label': val_labels
        })
        
        # Tokenizar
        train_dataset = train_dataset.map(
            self._tokenize_function,
            batched=True,
            remove_columns=['text']
        )
        
        val_dataset = val_dataset.map(
            self._tokenize_function,
            batched=True,
            remove_columns=['text']
        )
        
        return train_dataset, val_dataset
    
    def _tokenize_function(self, examples):
        """Tokeniza los textos"""
        return self.tokenizer(
            examples['text'],
            padding='max_length',
            truncation=True,
            max_length=256
        )
    
    def compute_metrics(self, eval_pred):
        """Calcula métricas de evaluación"""
        predictions, labels = eval_pred
        predictions = predictions.argmax(axis=-1)
        
        accuracy = accuracy_score(labels, predictions)
        
        return {"accuracy": accuracy}
    
    def train(
        self,
        num_epochs: int = 5,
        batch_size: int = 8,
        learning_rate: float = 2e-5
    ):
        """Entrena el modelo"""
        print("\n=== Iniciando entrenamiento ===")
        
        # Cargar datos
        train_dataset, val_dataset = self.load_data()
        
        # Configurar argumentos de entrenamiento
        training_args = TrainingArguments(
            output_dir=self.output_dir,
            num_train_epochs=num_epochs,
            per_device_train_batch_size=batch_size,
            per_device_eval_batch_size=batch_size,
            learning_rate=learning_rate,
            weight_decay=0.01,
            eval_strategy="epoch",
            save_strategy="epoch",
            load_best_model_at_end=True,
            metric_for_best_model="accuracy",
            push_to_hub=False,
            logging_dir=f"{self.output_dir}/logs",
            logging_steps=10,
            warmup_steps=100,
        )
        
        # Data collator para padding dinámico
        data_collator = DataCollatorWithPadding(tokenizer=self.tokenizer)
        
        # Crear Trainer
        trainer = Trainer(
            model=self.model,
            args=training_args,
            train_dataset=train_dataset,
            eval_dataset=val_dataset,
            data_collator=data_collator,
            compute_metrics=self.compute_metrics,
        )
        
        # Entrenar
        print("\nEntrenando modelo...")
        trainer.train()
        
        # Evaluar
        print("\nEvaluando modelo...")
        results = trainer.evaluate()
        print(f"Resultados de validación: {results}")
        
        # Guardar modelo final
        print(f"\nGuardando modelo en: {self.output_dir}")
        trainer.save_model(self.output_dir)
        self.tokenizer.save_pretrained(self.output_dir)
        
        # Generar reporte de clasificación detallado
        predictions = trainer.predict(val_dataset)
        pred_labels = predictions.predictions.argmax(axis=-1)
        true_labels = predictions.label_ids
        
        report = classification_report(
            true_labels,
            pred_labels,
            target_names=list(self.LABEL_MAP.keys()),
            digits=4
        )
        
        print("\n=== Reporte de Clasificación ===")
        print(report)
        
        # Guardar reporte
        with open(f"{self.output_dir}/classification_report.txt", 'w') as f:
            f.write(report)
        
        print("\n✅ Entrenamiento completado!")
        
        return results


def main():
    """Función principal"""
    import numpy as np
    
    # Verificar si hay GPU disponible
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Usando dispositivo: {device}")
    
    # Crear trainer
    trainer = LeadClassifierTrainer(
        model_name="dccuchile/bert-base-spanish-wwm-cased",
        output_dir="../models/urgency_classifier",
        data_path="../data/train.json"
    )
    
    # Entrenar
    results = trainer.train(
        num_epochs=10,  # Más épocas para dataset pequeño
        batch_size=4,   # Batch pequeño por dataset pequeño
        learning_rate=2e-5
    )
    
    print(f"\n🎯 Accuracy final: {results['eval_accuracy']:.4f}")


if __name__ == "__main__":
    main()
