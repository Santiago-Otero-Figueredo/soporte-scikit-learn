#!/usr/bin/env python3
"""
Main script para ejecutar el pipeline completo de clasificación de tickets.
Permite activar/desactivar cada proceso independientemente.
"""

import os
import sys
import subprocess
from datetime import datetime
from dotenv import load_dotenv
from settings import FRESHDESK_DOMAIN, FRESHDESK_API_KEY

# Cargar variables de entorno
load_dotenv()

# ===============================================
# CONFIGURACIÓN DE PROCESOS
# ===============================================
# Cambiar a True/False para activar/desactivar cada proceso
PROCESOS = {
    'OBTENER_DATOS': True,       # Descargar y procesar datos desde Freshdesk
    'ENTRENAR_MODELO': True,     # Entrenar modelo de clasificación  
    'EVALUAR_MODELO': True,      # Ejecutar tests y evaluación
    'DEMO_PREDICCION': True      # Mostrar demo de predicción
}

# ===============================================
# CONFIGURACIÓN ADICIONAL
# ===============================================
# Filtro de fechas para obtención de datos (opcional)
FECHA_INICIO = '2025-01-01'  # Formato YYYY-MM-DD, None para todos los datos
FECHA_FIN = None             # Formato YYYY-MM-DD, None para sin límite

def print_header(mensaje):
    """Imprime un header llamativo para cada sección"""
    print("\n" + "="*60)
    print(f"  {mensaje}")
    print("="*60)

def print_step(step, total, mensaje):
    """Imprime el progreso del paso actual"""
    print(f"\n[{step}/{total}] {mensaje}")
    print("-" * 40)

def ejecutar_script(script_path, descripcion):
    """
    Ejecuta un script Python y maneja errores
    
    Args:
        script_path: Ruta al script a ejecutar
        descripcion: Descripción del proceso para logs
        
    Returns:
        bool: True si exitoso, False si falló
    """
    try:
        print(f"🚀 Ejecutando: {descripcion}")
        print(f"📁 Script: {script_path}")
        
        # Verificar que el archivo existe
        if not os.path.exists(script_path):
            print(f"❌ Error: No se encontró el archivo {script_path}")
            return False
        
        # Ejecutar script
        resultado = subprocess.run([
            sys.executable, script_path
        ], capture_output=True, text=True, cwd=os.getcwd())
        
        # Mostrar salida
        if resultado.stdout:
            print("📄 Salida:")
            print(resultado.stdout)
            
        if resultado.stderr:
            print("⚠️ Advertencias/Errores:")
            print(resultado.stderr)
            
        if resultado.returncode == 0:
            print(f"✅ {descripcion} completado exitosamente")
            return True
        else:
            print(f"❌ {descripcion} falló con código: {resultado.returncode}")
            return False
            
    except Exception as e:
        print(f"❌ Error ejecutando {descripcion}: {e}")
        return False

def verificar_configuracion():
    """Verifica que las variables de entorno estén configuradas"""
    print("\n🔧 Verificando configuración...")
    
    # Verificar configuración usando settings
    config_vars = [
        ('FRESHDESK_DOMAIN', FRESHDESK_DOMAIN),
        ('FRESHDESK_API_KEY', FRESHDESK_API_KEY)
    ]
    
    faltantes = []
    for nombre, valor in config_vars:
        if not valor or valor == 'tu-dominio.freshdesk.com':
            faltantes.append(nombre)
            print(f"❌ {nombre}")
        else:
            # Ocultar API key por seguridad
            valor_mostrar = valor
            if 'API_KEY' in nombre:
                valor_mostrar = valor[:8] + "..." if len(valor) > 8 else "***"
            print(f"✅ {nombre}: {valor_mostrar}")
    
    if faltantes:
        print(f"\n⚠️ Variables de entorno faltantes: {', '.join(faltantes)}")
        print("Configura el archivo .env con tus credenciales")
        return False
    
    return True

def main():
    """Función principal que ejecuta el pipeline completo"""
    
    print_header("🤖 PIPELINE DE CLASIFICACIÓN DE TICKETS FRESHDESK")
    print(f"⏰ Iniciado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Verificar configuración
    if not verificar_configuracion():
        print("\n❌ Configuración incompleta. Abortando.")
        return False
    
    # Contar procesos activos
    procesos_activos = sum(1 for activo in PROCESOS.values() if activo)
    proceso_actual = 0
    
    print(f"\n📋 Procesos configurados: {procesos_activos} de {len(PROCESOS)} activos")
    for nombre, activo in PROCESOS.items():
        estado = "✅ ACTIVO" if activo else "⏸️ DESACTIVADO"
        print(f"   {nombre}: {estado}")
    
    if procesos_activos == 0:
        print("\n⚠️ Ningún proceso está activado. Revisa la configuración en main.py")
        return True
    
    exitos = 0
    fallos = 0
    
    # ===============================================
    # PROCESO 1: OBTENER Y PROCESAR DATOS
    # ===============================================
    if PROCESOS['OBTENER_DATOS']:
        proceso_actual += 1
        print_step(proceso_actual, procesos_activos, "Obtención y procesamiento de datos")

        if ejecutar_script('1_data_collection/data_processing.py', 'Obtención de datos desde Freshdesk'):
            exitos += 1
        else:
            fallos += 1
            print("⚠️ Continuando con el siguiente proceso...")

    # ===============================================
    # PROCESO 2: ENTRENAR MODELO
    # ===============================================
    if PROCESOS['ENTRENAR_MODELO']:
        proceso_actual += 1
        print_step(proceso_actual, procesos_activos, "Entrenamiento del modelo")

        if ejecutar_script('2_training/train_model.py', 'Entrenamiento de modelo de clasificación'):
            exitos += 1
        else:
            fallos += 1
            print("⚠️ Continuando con el siguiente proceso...")

    # ===============================================
    # PROCESO 3: EVALUAR MODELO
    # ===============================================
    if PROCESOS['EVALUAR_MODELO']:
        proceso_actual += 1
        print_step(proceso_actual, procesos_activos, "Evaluación y testing del modelo")

        if ejecutar_script('4_testing/test_model.py', 'Evaluación de precisión del modelo'):
            exitos += 1
        else:
            fallos += 1
            print("⚠️ Continuando con el siguiente proceso...")

    # ===============================================
    # PROCESO 4: DEMO DE PREDICCIÓN
    # ===============================================
    if PROCESOS['DEMO_PREDICCION']:
        proceso_actual += 1
        print_step(proceso_actual, procesos_activos, "Demo de predicción")

        if ejecutar_script('3_prediction/predict.py', 'Demo de predicción de tickets'):
            exitos += 1
        else:
            fallos += 1
    
    # ===============================================
    # RESUMEN FINAL
    # ===============================================
    print_header("📊 RESUMEN DE EJECUCIÓN")
    print(f"⏰ Finalizado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"✅ Procesos exitosos: {exitos}")
    print(f"❌ Procesos fallidos: {fallos}")
    print(f"📈 Tasa de éxito: {(exitos/(exitos+fallos)*100):.1f}%" if (exitos+fallos) > 0 else "📈 No se ejecutaron procesos")
    
    if fallos == 0:
        print("\n🎉 ¡PIPELINE COMPLETADO EXITOSAMENTE!")
        print("🤖 Tu modelo de clasificación está listo para usar")
    else:
        print(f"\n⚠️ Pipeline completado con {fallos} errores")
        print("🔧 Revisa los logs anteriores para más detalles")
    
    return fallos == 0

if __name__ == "__main__":
    """Punto de entrada del script"""
    try:
        exito = main()
        sys.exit(0 if exito else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️ Pipeline interrumpido por el usuario")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Error inesperado: {e}")
        sys.exit(1)