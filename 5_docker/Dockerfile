# ============================================================================
# Dockerfile para AWS Lambda - Clasificador de Tickets
# ============================================================================
# Imagen base optimizada para funciones Lambda en Python 3.10
# ============================================================================

# 1. Usamos la imagen base oficial de AWS para Python 3.10
FROM public.ecr.aws/lambda/python:3.10

# 2. Variables de entorno para configuración
ENV JOBLIB_TEMP_FOLDER=/tmp \
    LOG_LEVEL=INFO \
    PYTHONUNBUFFERED=1 \
    MODEL_PATH=modelo_clasico.joblib

# 3. Copiamos el archivo de requisitos
COPY requirements.txt ${LAMBDA_TASK_ROOT}

# 4. INSTALACIÓN CONTROLADA (Configuración optimizada para AWS Lambda)
# - Eliminamos --target (Docker instala en el sistema directamente)
# - Mantenemos --only-binary=:all: (evita compilación, usa wheels precompilados)
# - Mantenemos --no-cache-dir (reduce tamaño de la imagen)
# - Mantenemos --upgrade (asegura versiones más recientes compatibles)
RUN pip install \
    -r requirements.txt \
    --only-binary=:all: \
    --upgrade \
    --no-cache-dir

# 5. Copiamos el código de la función Lambda y el modelo entrenado
COPY lambda_function.py ${LAMBDA_TASK_ROOT}
COPY modelo_clasico.joblib ${LAMBDA_TASK_ROOT}

# 6. Verificar que los archivos se copiaron correctamente
RUN ls -lh ${LAMBDA_TASK_ROOT} && \
    python -c "import joblib; print('✅ Joblib instalado correctamente')" && \
    python -c "import pandas; print('✅ Pandas instalado correctamente')" && \
    python -c "import sklearn; print('✅ Scikit-learn instalado correctamente')"

# 7. Comando de arranque - Define el handler de la función Lambda
# Formato: nombre_archivo.nombre_funcion
CMD [ "lambda_function.lambda_handler" ]
