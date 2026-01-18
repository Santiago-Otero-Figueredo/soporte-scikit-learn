# Fase 2: Entrenamiento del Modelo

Entrena un modelo SGDClassifier con scikit-learn usando vectorización TF-IDF sobre texto y emails.

## Archivos

- `train_model.py` - Script de entrenamiento
- `models/trained/ticket_classifier/modelo_clasico.joblib` - Modelo entrenado (3.4 MB)
- `models/trained/ticket_classifier/lambda_function.py` - Handler para Lambda/API

## Uso

```bash
python 2_training/train_model.py
```

## Pipeline de Entrenamiento

1. Carga datos de `1_data_collection/data/processed/tickets_limpios.xlsx`
2. Limpieza adicional y extracción de features
3. Split 80/20 estratificado
4. Oversampling de clases desbalanceadas
5. Feature Engineering:
   - TF-IDF sobre texto (1-3 gramas, stopwords español) - 80% peso
   - TF-IDF sobre email - 20% peso
   - Combinación via ColumnTransformer
6. Entrenamiento SGDClassifier (loss='modified_huber')
7. Guardado en formato joblib

## Salida

- `models/trained/ticket_classifier/modelo_clasico.joblib` - Modelo completo

## Dependencias

- scikit-learn==1.7.2
- pandas
- numpy
- joblib