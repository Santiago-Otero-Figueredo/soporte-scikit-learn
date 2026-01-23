"""
Configuración centralizada del proyecto - Estilo Django
Maneja rutas absolutas automáticamente y variables de entorno
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Directorio base del proyecto (donde está el settings.py)
BASE_DIR = Path(__file__).resolve().parent

def get_absolute_path(*path_parts):
    """
    Convierte rutas relativas a absolutas basadas en BASE_DIR
    
    Args:
        *path_parts: Partes de la ruta a unir
        
    Returns:
        str: Ruta absoluta
    """
    return str(BASE_DIR / Path(*path_parts))

# ===============================================
# CONFIGURACIÓN DE FRESHDESK API
# ===============================================
FRESHDESK_DOMAIN = os.getenv('FRESHDESK_DOMAIN', 'tu-dominio.freshdesk.com')
FRESHDESK_API_KEY = os.getenv('FRESHDESK_API_KEY', '')

# ===============================================
# RUTAS DE DATOS (TODAS ABSOLUTAS)
# ===============================================
RAW_DATA_PATH = get_absolute_path('1_data_collection', 'data', 'raw')
PROCESSED_DATA_PATH = get_absolute_path('1_data_collection', 'data', 'processed')
CONTACTS_PATH = get_absolute_path('1_data_collection', 'data', 'contacts', 'contactos.csv')
TICKETS_CLEAN_PATH = get_absolute_path('1_data_collection', 'data', 'processed', 'tickets_limpios.xlsx')
TICKETS_INFO_COMPLETA_PATH = get_absolute_path('1_data_collection', 'data', 'raw', 'tickets_info_completa.xlsx')
INPUT_TICKETS_PATH = get_absolute_path('1_data_collection', 'data', 'raw', 'tickets_freshdesk.xlsx')

# ===============================================
# RUTAS DE MODELOS (TODAS ABSOLUTAS)
# ===============================================
MODELS_PATH = get_absolute_path('2_training', 'models', 'trained')
MODEL_OUTPUT_PATH = get_absolute_path('2_training', 'models', 'trained', 'ticket_classifier')
TRAINING_DATA_PATH = get_absolute_path('1_data_collection', 'data', 'processed', 'tickets_limpios.xlsx')

# ===============================================
# CONFIGURACIÓN DE FECHAS
# ===============================================
FECHA_INICIO = os.getenv('FECHA_INICIO', '2025-01-01')
FECHA_FIN = os.getenv('FECHA_FIN', None)