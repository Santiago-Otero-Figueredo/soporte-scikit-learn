import os
import sys
import pandas as pd
import joblib
import warnings
import re
import shutil
from dotenv import load_dotenv
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import SGDClassifier
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.metrics import classification_report, accuracy_score
from sklearn.utils import resample

# 1. CONFIGURACIÓN
# ------------------------------------------------------------------
warnings.filterwarnings("ignore")
from pathlib import Path; sys.path.append(str(Path(__file__).parent.parent))

load_dotenv()
from settings import TRAINING_DATA_PATH, MODEL_OUTPUT_PATH

if os.path.isdir(MODEL_OUTPUT_PATH):
    MODEL_FILE_PATH = os.path.join(MODEL_OUTPUT_PATH, "modelo_clasico.joblib")
else:
    base = os.path.splitext(MODEL_OUTPUT_PATH)[0]
    MODEL_FILE_PATH = base + ".joblib"

# Ruta para Docker
BASE_DIR = Path(__file__).parent.parent
DOCKER_MODEL_PATH = os.path.join(BASE_DIR, "5_docker", "modelo_clasico.joblib")

# 2. STOPWORDS
STOPWORDS_ES = [
    'de', 'la', 'que', 'el', 'en', 'y', 'a', 'los', 'del', 'se', 'las', 'por', 'un', 'para', 
    'con', 'no', 'una', 'su', 'al', 'lo', 'como', 'más', 'pero', 'sus', 'le', 'ya', 'o', 
    'este', 'sí', 'porque', 'esta', 'entre', 'cuando', 'muy', 'sin', 'sobre', 'tambien',
    'me', 'te', 'mi', 'mis', 'nos', 'hola', 'buenos', 'dias', 'tardes', 'saludos', 'cordial',
    'atentamente', 'gracias', 'favor', 'agradezco', 'quedo', 'atento', 'colaboracion',
    'estimados', 'senores', 'respetuosamente'
]

# 3. FUNCIONES DE LIMPIEZA Y SEPARACIÓN
# ------------------------------------------------------------------
def separar_y_limpiar(row):
    """
    Toma la fila cruda y devuelve dos columnas limpias separadas:
    1. El texto del problema (sin emails)
    2. El remitente (extraído)
    """
    texto_raw = str(row['Asunto']) + " " + str(row['Consulta del usuario'])
    texto_raw = texto_raw.lower()
    
    # --- A) EXTRAER EL EMAIL (Feature Secundaria) ---
    # Buscamos el correo. Si hay varios, tomamos el primero o los unimos.
    emails = re.findall(r'([\w.-]+@[\w.-]+)', texto_raw)
    
    # Limpiamos el email para quedarnos solo con el usuario y dominio clave
    # ej: "juan.perez@correounivalle.edu.co" -> "juan.perez correounivalle"
    feature_email = ""
    if emails:
        clean_emails = []
        for em in emails:
            usuario = em.split('@')[0]
            dominio = em.split('@')[1]
            # Solo guardamos info si es univalle o externo conocido, para reducir ruido
            clean_emails.append(f"{usuario} {dominio}") 
        feature_email = " ".join(clean_emails)
    else:
        feature_email = "desconocido"

    # --- B) LIMPIAR EL CONTENIDO (Feature Principal) ---
    # Eliminamos los emails del texto para que el contenido sea puro
    texto_clean = re.sub(r'\S+@\S+', '', texto_raw)
    
    # Limpieza estándar de ruido
    texto_clean = texto_clean.replace('<', ' ').replace('>', ' ').replace(':', ' ')
    texto_clean = re.sub(r'http\S+', '', texto_clean)
    texto_clean = re.sub(r'calle \d+.*', '', texto_clean) 
    texto_clean = re.sub(r'edificio e\d+', '', texto_clean)
    texto_clean = texto_clean.replace("renovación de la acreditación institucional", "")
    texto_clean = texto_clean.replace("en alta calidad", "")
    
    return pd.Series([texto_clean, feature_email])

def limpiar_etiquetas(etiqueta_raw):
    if not isinstance(etiqueta_raw, str): return None
    partes = [p.strip() for p in etiqueta_raw.split(',')]
    validas = [t for t in partes if t not in ['Univalle', 'Unal', 'Sin etiquetas', 'Rollbar', 'Externado']]
    return validas[0] if validas else None

# 4. BALANCEO (OVERSAMPLING) ADAPTADO A DATAFRAMES
# ------------------------------------------------------------------
def balancear_datos(X_df, y_series):
    # Unimos todo para balancear filas completas
    df_full = pd.concat([X_df, y_series], axis=1)
    max_registros = y_series.value_counts().max()
    
    print(f"⚖️  Balanceando clases a {max_registros} registros...")
    
    dfs_bal = []
    for clase in df_full['label'].unique():
        df_clase = df_full[df_full['label'] == clase]
        df_upsampled = resample(df_clase, replace=True, n_samples=max_registros, random_state=42)
        dfs_bal.append(df_upsampled)
            
    df_final = pd.concat(dfs_bal).sample(frac=1, random_state=42).reset_index(drop=True)
    
    # Devolvemos X (DataFrame con 2 columnas) y y (Series)
    return df_final[['texto_clean', 'feature_email']], df_final['label']

# 5. CARGA Y PREPARACIÓN
# ------------------------------------------------------------------
print(f"📂 Cargando excel: {TRAINING_DATA_PATH}")
df = pd.read_excel(TRAINING_DATA_PATH)

print("🛠️  Separando Contenido vs. Email...")
# Aplicamos la función que crea las dos columnas
df[['texto_clean', 'feature_email']] = df.apply(separar_y_limpiar, axis=1)
df['label'] = df['Etiquetas'].apply(limpiar_etiquetas)
df_clean = df.dropna(subset=['label'])

# 6. SPLIT & BALANCEO
X_train_raw, X_test, y_train_raw, y_test = train_test_split(
    df_clean[['texto_clean', 'feature_email']], # Pasamos AMBAS columnas
    df_clean['label'], 
    test_size=0.2, 
    stratify=df_clean['label'], 
    random_state=42
)

X_train_bal, y_train_bal = balancear_datos(X_train_raw, y_train_raw)

# 7. DEFINICIÓN DEL PREPROCESADOR (AQUÍ ESTÁ LA MAGIA DE LOS PESOS)
# ------------------------------------------------------------------
print("⚙️  Configurando Pipeline con ColumnTransformer...")

preprocessor = ColumnTransformer(
    transformers=[
        # RAMA 1: EL CONTENIDO (ALTA DEFINICIÓN)
        ('body', TfidfVectorizer(
            stop_words=STOPWORDS_ES,
            ngram_range=(1, 3), # Unigramas, Bigramas, Trigramas
            min_df=2,
            max_df=0.6,
            sublinear_tf=True
        ), 'texto_clean'),
        
        # RAMA 2: EL EMAIL (BAJA DEFINICIÓN)
        ('mail', TfidfVectorizer(
            ngram_range=(1, 1), # Solo palabras simples (nombres de usuario)
            max_features=500,   # Limitamos el vocabulario del email
            binary=True         # Solo importa si aparece o no, no cuántas veces
        ), 'feature_email')
    ],
    # PESOS: Aquí controlas la relevancia.
    # El contenido vale 1.0, el email vale solo 0.2 (5 veces menos)
    transformer_weights={
        'body': 1.0,
        'mail': 0.2  
    }
)

pipeline = Pipeline([
    ('preprocessor', preprocessor),
    ('clf', SGDClassifier(
        loss='modified_huber',
        penalty='l2',
        alpha=1e-4,
        random_state=42,
        max_iter=1000
    )) 
])

# 8. ENTRENAMIENTO
print("🚀 Entrenando modelo...")
pipeline.fit(X_train_bal, y_train_bal)

# 9. PRUEBA DEL CASO DIFICIL
print("\n" + "="*50)
# Simulamos el DataFrame de entrada como lo haría la función de limpieza
caso_dificil = pd.DataFrame({
    'texto_clean': ["hola necesito modificar mi calendario para una sesion de consejeria"],
    'feature_email': ["juan.perez correounivalle"] # Un email cualquiera
})

pred = pipeline.predict(caso_dificil)[0]
prob = pipeline.predict_proba(caso_dificil).max()

print(f"Texto: '{caso_dificil['texto_clean'].iloc[0]}'")
print(f"Email: '{caso_dificil['feature_email'].iloc[0]}'")
print(f"Predicción: {pred.upper()}")
print(f"Confianza: {prob:.2%}")

# 10. EVALUACIÓN FINAL
print("-" * 60)
preds = pipeline.predict(X_test)
print(classification_report(y_test, preds, zero_division=0))

# Guardar modelo en ubicación original
joblib.dump(pipeline, MODEL_FILE_PATH, compress=0)
print(f"✅ Modelo guardado: {MODEL_FILE_PATH}")

# Copiar modelo a carpeta Docker
try:
    os.makedirs(os.path.dirname(DOCKER_MODEL_PATH), exist_ok=True)
    shutil.copy2(MODEL_FILE_PATH, DOCKER_MODEL_PATH)
    print(f"✅ Modelo copiado a Docker: {DOCKER_MODEL_PATH}")
except Exception as e:
    print(f"⚠️  Error al copiar modelo a Docker: {e}")