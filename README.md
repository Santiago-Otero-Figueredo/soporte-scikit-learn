# Freshdesk Ticket Classification Project

Sistema de clasificación automática de etiquetas para tickets de soporte usando Machine Learning.

## 📁 Estructura del Proyecto

```
freshdesk-ticket-classification/
├── 1_data_collection/          # Fase 1: Obtención y limpieza de datos
│   ├── data_processing.py      # Cliente API Freshdesk + limpieza
│   ├── data/
│   │   ├── raw/                # Datos originales de Freshdesk
│   │   ├── processed/          # Datos procesados para ML
│   │   └── contacts/           # Información de contactos
│   └── README.md
│
├── 2_training/                 # Fase 2: Entrenamiento del modelo
│   ├── train_model.py          # Script de entrenamiento scikit-learn
│   ├── models/
│   │   └── trained/
│   │       └── ticket_classifier/
│   │           ├── modelo_clasico.joblib  # Modelo entrenado (3.4 MB)
│   │           └── lambda_function.py     # Handler para Lambda/API
│   └── README.md
│
├── 3_prediction/               # Fase 3: Predicción
│   ├── predict.py              # Script de predicción
│   └── README.md
│
├── 4_testing/                  # Fase 4: Evaluación y testing
│   ├── test_model.py           # Evaluación de métricas
│   └── README.md
│
├── 5_docker/                   # Fase 5: Empaquetado Docker
│   ├── requirements_docker.txt # Dependencias para Docker
│   ├── modelo_clasico.joblib   # Copia del modelo
│   ├── lambda_function.py      # Copia del handler
│   ├── .dockerignore
│   └── README.md
│
├── config/                     # Configuraciones
├── ambiente/                   # Virtualenv local (desarrollo)
├── settings.py                 # Config centralizada (rutas, env vars)
├── main.py                     # Orquestador del pipeline completo
├── run.py                      # Wrapper para ejecutar módulos
├── requirements.txt            # Dependencias Python
├── .env                        # Variables de entorno (no commiteado)
├── .env.example               # Ejemplo de variables de entorno
└── README.md                  # Este archivo
```

## 🚀 Instalación

1. **Clonar el repositorio**
```bash
git clone <repo-url>
cd freshdesk-ticket-classification
```

2. **Crear entorno virtual**
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows
```

3. **Instalar dependencias**
```bash
pip install -r requirements.txt
```

4. **Configurar variables de entorno**
```bash
cp .env.example .env
# Editar .env con tus credenciales de Freshdesk
```

## ⚙️ Configuración

### Variables de entorno (.env)
```env
# API Freshdesk
FRESHDESK_DOMAIN=tu-dominio.freshdesk.com
FRESHDESK_API_KEY=tu_api_key

# Rutas de datos
RAW_DATA_PATH=data/raw/
PROCESSED_DATA_PATH=data/processed/
CONTACTS_PATH=data/contacts/contactos.csv
TICKETS_CLEAN_PATH=data/processed/tickets_limpios.xlsx

# Rutas de modelos
MODELS_PATH=models/trained/
CHECKPOINTS_PATH=models/checkpoints/
MODEL_OUTPUT_PATH=models/trained/ticket_classifier/
```

## 🔄 Flujo de Trabajo

### Pipeline completo automatizado
```bash
python main.py
```

### Ejecutar fases individualmente

#### 1. Obtener y procesar datos
```bash
python 1_data_collection/data_processing.py
```

#### 2. Entrenar modelo
```bash
python 2_training/train_model.py
```

#### 3. Realizar predicciones
```bash
python 3_prediction/predict.py
```

#### 4. Evaluar modelo
```bash
python 4_testing/test_model.py
```

#### 5. Construir Docker (opcional)
```bash
cd 5_docker
# Ver README.md en 5_docker/ para instrucciones
```

### Personalizar pipeline
Edita `main.py` para activar/desactivar procesos:
```python
PROCESOS = {
    'OBTENER_DATOS': True,       # Descargar datos
    'ENTRENAR_MODELO': True,     # Entrenar modelo
    'EVALUAR_MODELO': True,      # Evaluar precisión
    'DEMO_PREDICCION': True      # Demo de predicción
}
```

## 📊 Uso del Modelo

### Predicción simple
```python
import joblib
import pandas as pd

# Cargar modelo
model = joblib.load('2_training/models/trained/ticket_classifier/modelo_clasico.joblib')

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
print(f"Categoría: {categoria} (Confianza: {confianza:.2%})")
```

## 🧪 Testing

Ejecutar evaluación completa del modelo:
```bash
python tests/test_model.py
```

Ejecutar tests unitarios:
```bash
python -m pytest tests/ -v
```

## 📋 Características

- **Clasificación automática** de tickets por etiquetas
- **Procesamiento inteligente** de texto en español
- **Evaluación completa** con métricas detalladas
- **Configuración flexible** via variables de entorno
- **Estructura modular** y escalable

## 🔧 Tecnologías

- **scikit-learn** - Machine Learning (SGDClassifier, TF-IDF)
- **Pandas** - Manipulación de datos
- **NumPy** - Cálculos numéricos
- **Joblib** - Serialización de modelos
- **Freshdesk API** - Obtención de datos

## 📖 Documentación

Cada fase contiene un README.md específico:
- [1_data_collection/README.md](1_data_collection/README.md) - Recolección y procesamiento de datos
- [2_training/README.md](2_training/README.md) - Entrenamiento del modelo
- [3_prediction/README.md](3_prediction/README.md) - Predicción
- [4_testing/README.md](4_testing/README.md) - Testing y evaluación
- [5_docker/README.md](5_docker/README.md) - Empaquetado Docker

## 🚨 Notas Importantes

- El proyecto está organizado en fases numeradas (1-5) para facilitar el seguimiento
- El modelo actual (modelo_clasico.joblib) tiene 3.4 MB
- Las carpetas data/ son ignoradas por git (configurado en .gitignore)
- Las credenciales nunca deben commitearse (.env está en .gitignore)
- La carpeta `ambiente/` contiene el virtualenv para desarrollo local