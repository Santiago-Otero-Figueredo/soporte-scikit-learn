# Fase 3: Predicción

Scripts para realizar predicciones con el modelo entrenado.

## Archivos

- `predict.py` - Demo de predicción

## Uso

```bash
python 3_prediction/predict.py
```

## Uso Programático

```python
import joblib
import pandas as pd
import sys
sys.path.append('..')
from settings import MODEL_OUTPUT_PATH

# Cargar modelo
model = joblib.load(f'{MODEL_OUTPUT_PATH}/modelo_clasico.joblib')

# Preparar datos
texto = "No puedo acceder a mi cuenta"
email = "usuario@example.com"
datos = pd.DataFrame({
    'consulta_busqueda': [texto.lower()],
    'email_contacto': [email.lower()]
})

# Predecir
categoria = model.predict(datos)[0]
confianza = max(model.predict_proba(datos)[0])
```

## Formato de Entrada

DataFrame con 2 columnas:
- `consulta_busqueda`: Texto (string, lowercase)
- `email_contacto`: Email (string, lowercase)

## Formato de Salida

- **Categoría**: String con la etiqueta predicha
- **Confianza**: Float 0-1 (probabilidad máxima)

## Notas

- Preprocesamiento idéntico al entrenamiento
- Vectorización TF-IDF automática por el modelo