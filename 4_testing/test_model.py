import pandas as pd
import os
import json
import sys

from dotenv import load_dotenv
from setfit import SetFitModel
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

from pathlib import Path; sys.path.append(str(Path(__file__).parent.parent))

from settings import TICKETS_CLEAN_PATH, MODEL_OUTPUT_PATH

# Cargar variables de entorno
load_dotenv()

# ==========================================
# 1. PREPARACIÓN DE DATOS
# ==========================================
def limpiar_etiquetas(etiqueta_raw):
    if not isinstance(etiqueta_raw, str): return None
    partes = [p.strip() for p in etiqueta_raw.split(',')]
    validas = [t for t in partes if t not in ['Univalle', 'Unal', 'Sin etiquetas', 'Rollbar']]
    return validas[0] if validas else None

print("📊 Cargando y procesando datos originales...")
input_tickets = TICKETS_CLEAN_PATH
df = pd.read_excel(input_tickets)

# Limpieza idéntica
df['text'] = df['Asunto'].fillna('') + " " + df['Consulta del usuario'].fillna('')
df['label'] = df['Etiquetas'].apply(limpiar_etiquetas)
df_clean = df.dropna(subset=['label'])

# Generar IDs numéricos
etiquetas_unicas = df_clean['label'].unique()
label2id = {label: i for i, label in enumerate(etiquetas_unicas)}
df_clean['label_id'] = df_clean['label'].map(label2id)

# Recrear el split exacto
_, test_df = train_test_split(
    df_clean,
    test_size=0.2,
    random_state=42,
    stratify=df_clean['label_id']
)

print(f"✅ Datos de prueba aislados: {len(test_df)} registros")
print("-" * 50)

# ==========================================
# 2. CARGAR EL MODELO Y ETIQUETAS
# ==========================================
model_path = MODEL_OUTPUT_PATH
print(f"📂 Cargando modelo desde: {model_path}")

try:
    model = SetFitModel.from_pretrained(model_path)
    
    with open(os.path.join(model_path, "labels.json"), "r") as f:
        id2label = {int(k): v for k, v in json.load(f).items()}
        
except Exception as e:
    print(f"❌ Error cargando modelo: {e}")
    exit()

# ==========================================
# 3. EJECUTAR EL EXAMEN
# ==========================================
print("🧠 El modelo está resolviendo el examen... espera un momento.")

textos_prueba = test_df['text'].tolist()
etiquetas_reales_texto = test_df['label'].tolist()

preds_ids = model.predict(textos_prueba)
preds_texto = [id2label[int(pid)] for pid in preds_ids]

# ==========================================
# 4. RESULTADOS Y METRICAS
# ==========================================

# A) Calcular métricas
tasa_exito = accuracy_score(etiquetas_reales_texto, preds_texto)

print("\n" + "="*50)
print(f"🏆 TASA DE ÉXITO GLOBAL (ACCURACY): {tasa_exito * 100:.2f}%")
print("="*50)

# B) Imprimir reporte en consola
print("\nDesglose por Categoría:")
print(classification_report(etiquetas_reales_texto, preds_texto, zero_division=0))

# ==========================================
# 5. GENERAR EXCEL DE ERRORES (NUEVO BLOQUE)
# ==========================================
print("-" * 50)
print("📝 Generando archivo Excel de reporte...")

# 5.1 Recopilar los errores
lista_errores = []
errores_contador = 0

for i, (real, pred) in enumerate(zip(etiquetas_reales_texto, preds_texto)):
    if real != pred:
        errores_contador += 1
        lista_errores.append({
            "Texto del Ticket": textos_prueba[i],
            "Etiqueta Real": real,
            "Etiqueta Predicha (Error)": pred
        })

# 5.2 Preparar DataFrames para Excel
# Hoja 1: Resumen de Métricas
reporte_dict = classification_report(etiquetas_reales_texto, preds_texto, output_dict=True, zero_division=0)
df_metricas = pd.DataFrame(reporte_dict).transpose()

# Hoja 2: Detalle de Errores
df_errores = pd.DataFrame(lista_errores)

# 5.3 Definir ruta de salida (Misma carpeta que este script)
directorio_actual = os.path.dirname(os.path.abspath(__file__))
nombre_archivo = "reporte_evaluacion_modelo.xlsx"
ruta_completa = os.path.join(directorio_actual, nombre_archivo)

# 5.4 Guardar el Excel con múltiples hojas
try:
    with pd.ExcelWriter(ruta_completa, engine='openpyxl') as writer:
        df_metricas.to_excel(writer, sheet_name="Resumen Métricas")
        
        if not df_errores.empty:
            df_errores.to_excel(writer, sheet_name="Errores Detallados", index=False)
        else:
            # Si el modelo es perfecto, creamos una hoja vacía con un mensaje
            pd.DataFrame({"Info": ["No hubo errores, modelo perfecto"]}).to_excel(writer, sheet_name="Errores Detallados")
            
    print(f"\n✅ EXCEL GENERADO EXITOSAMENTE:")
    print(f"   📂 Ruta: {ruta_completa}")
    print(f"   📊 Total de errores registrados: {errores_contador}")

except Exception as e:
    print(f"\n❌ Error al guardar el Excel: {e}")