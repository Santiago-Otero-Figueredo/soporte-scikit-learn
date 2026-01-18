#!/usr/bin/env python3
"""
Script wrapper para ejecutar cualquier módulo del proyecto con el PYTHONPATH correcto
Uso: python run.py [módulo]

Ejemplos:
  python run.py main                      # Ejecuta main.py
  python run.py src.models.train_model    # Ejecuta src/models/train_model.py
  python run.py src.data.data_processing  # Ejecuta src/data/data_processing.py
"""

import sys
import os
from pathlib import Path

# Añadir directorio actual al PYTHONPATH automáticamente
project_root = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_root))

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python run.py [módulo]")
        print("\nEjemplos disponibles:")
        print("  python run.py main")
        print("  python run.py 2_training.train_model")
        print("  python run.py 1_data_collection.data_processing")
        print("  python run.py 3_prediction.predict")
        print("  python run.py 4_testing.test_model")
        sys.exit(1)
    
    module_name = sys.argv[1]
    
    try:
        # Importar y ejecutar el módulo
        __import__(module_name)
    except ImportError as e:
        print(f"Error: No se pudo importar '{module_name}'")
        print(f"Detalle: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error ejecutando '{module_name}': {e}")
        sys.exit(1)