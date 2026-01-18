import sys
import joblib
import pandas as pd # Necesario para crear la estructura de 2 columnas
import re
import os

from dotenv import load_dotenv
from pathlib import Path; sys.path.append(str(Path(__file__).parent.parent))

from settings import MODEL_OUTPUT_PATH

load_dotenv()

# ==========================================
# 1. FUNCIÓN DE PREPROCESAMIENTO (CRÍTICA)
# ==========================================
def preprocesar_input_para_modelo(texto_raw):
    """
    Transforma el string crudo que llega del usuario en el DataFrame
    de 2 columnas que el modelo espera ('texto_clean' y 'feature_email').
    """
    if not isinstance(texto_raw, str): 
        texto_raw = ""
        
    texto_raw = texto_raw.lower()
    
    # --- A) EXTRAER EL EMAIL (Misma lógica que el entrenamiento) ---
    emails = re.findall(r'([\w.-]+@[\w.-]+)', texto_raw)
    
    feature_email = "desconocido"
    if emails:
        clean_emails = []
        for em in emails:
            # Separamos usuario y dominio para que el modelo los entienda mejor
            parts = em.split('@')
            if len(parts) == 2:
                clean_emails.append(f"{parts[0]} {parts[1]}")
        feature_email = " ".join(clean_emails)

    # --- B) LIMPIAR EL CONTENIDO ---
    # 1. Borrar el email del texto (para que el contenido sea puro)
    texto_clean = re.sub(r'\S+@\S+', '', texto_raw)
    
    # 2. Limpieza de ruido (Firmas, direcciones, etc.)
    texto_clean = texto_clean.replace('<', ' ').replace('>', ' ').replace(':', ' ')
    texto_clean = re.sub(r'http\S+', '', texto_clean)
    texto_clean = re.sub(r'calle \d+.*', '', texto_clean) 
    texto_clean = re.sub(r'edificio e\d+', '', texto_clean)
    texto_clean = texto_clean.replace("renovación de la acreditación institucional", "")
    texto_clean = texto_clean.replace("en alta calidad", "")
    
    # --- C) RETORNAR DATAFRAME ---
    # El modelo espera EXACTAMENTE estas claves en el DataFrame
    return pd.DataFrame({
        'texto_clean': [texto_clean],
        'feature_email': [feature_email]
    })

# ==========================================
# 2. CARGAR MODELO
# ==========================================
# Ajuste de ruta para asegurar que encuentra el archivo
if os.path.isdir(MODEL_OUTPUT_PATH):
    archivo_modelo = os.path.join(MODEL_OUTPUT_PATH, "modelo_clasico.joblib")
else:
    # Si MODEL_OUTPUT_PATH ya tiene extensión o es el archivo directo
    base = os.path.splitext(MODEL_OUTPUT_PATH)[0]
    archivo_modelo = base + ".joblib"

print(f"📂 Cargando modelo desde: {archivo_modelo}")
try:
    modelo = joblib.load(archivo_modelo)
except FileNotFoundError:
    print("❌ Error: No se encuentra el archivo .joblib. Revisa la ruta en settings.py")
    sys.exit(1)

# ==========================================
# 3. TEXTO DE PRUEBA
# ==========================================
# Caso difícil: Texto de "Success" pero con correo que podría parecer otra cosa
texto_nuevo = "Hola, Intente registrar al estudiante en la plataforma pero salio un error"

print("-" * 50)
print(f"📝 Texto original: '{texto_nuevo}'")

# ==========================================
# 4. PREDICCIÓN
# ==========================================

# A) Preprocesamos (Convertimos string -> DataFrame de 2 columnas)
df_input = preprocesar_input_para_modelo(texto_nuevo)

print(f"⚙️  Texto procesado: '{df_input['texto_clean'].iloc[0]}'")
print(f"📧 Email extraído:  '{df_input['feature_email'].iloc[0]}'")

# B) Predecimos
prediccion = modelo.predict(df_input)[0]
probabilidades = modelo.predict_proba(df_input).max()

print("-" * 50)
print(f"🔮 PREDICCIÓN: {prediccion.upper()}")
print(f"📊 CONFIANZA:  {probabilidades:.2%}")
print("-" * 50)