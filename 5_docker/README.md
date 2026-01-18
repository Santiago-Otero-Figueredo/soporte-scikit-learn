# 🐳 Docker para AWS Lambda - Clasificador de Tickets

## 📝 Descripción
Esta carpeta contiene todo lo necesario para construir y desplegar una imagen Docker del clasificador de tickets de Freshdesk en AWS Lambda.

## 📦 Archivos
- `Dockerfile` - Definición de la imagen Docker para AWS Lambda
- `docker-compose.yml` - Configuración de Docker Compose
- `Makefile` - Comandos automatizados para desarrollo y despliegue
- `requirements.txt` - Dependencias Python optimizadas para Lambda
- `.env.example` - Plantilla de variables de entorno
- `modelo_clasico.joblib` - Modelo entrenado (copiado automáticamente desde `2_training/`)
- `lambda_function.py` - Handler de predicción para AWS Lambda
- `.dockerignore` - Archivos excluidos del contexto de build
- `BUILD.md` - Guía detallada de construcción y despliegue
- `AWS_SETUP.md` - **⭐ Guía de configuración de credenciales AWS**

## 🚀 Inicio Rápido

### Opción 1: Makefile (Más rápido)

```bash
cd 5_docker

# Ver comandos disponibles
make help

# Configurar entorno
make env

# Construir y ejecutar
make build
make up

# Probar
make test

# Ver logs
make logs

# Detener
make down
```

### Opción 2: Docker Compose (Recomendado)

```bash
cd 5_docker

# 1. Configurar variables de entorno
cp .env.example .env

# 2. Construir y ejecutar
docker-compose up -d

# 3. Ver logs
docker-compose logs -f

# 4. Probar
curl -XPOST "http://localhost:9000/2015-03-31/functions/function/invocations" -d '{
  "consulta_busqueda": "necesito modificar mi calendario",
  "info_ticket": {
    "email_contacto": "juan.perez@correounivalle.edu.co"
  }
}'

# 5. Detener
docker-compose down
```

### Opción 3: Docker directo

```bash
cd 5_docker

# 1. Construir la imagen
docker build -t ticket-classifier:latest .

# 2. Ejecutar (Emulador de AWS Lambda)
docker run -p 9000:8080 ticket-classifier:latest

# 3. Probar (en otra terminal)
curl -XPOST "http://localhost:9000/2015-03-31/functions/function/invocations" -d '{
  "consulta_busqueda": "necesito modificar mi calendario",
  "info_ticket": {
    "email_contacto": "juan.perez@correounivalle.edu.co"
  }
}'
```

### Configurar Credenciales AWS
Antes de desplegar a AWS, configura tus credenciales:

**👉 Consulta la guía completa: [AWS_SETUP.md](./AWS_SETUP.md)**

Pasos rápidos:
```bash
# 1. Obtener tu AWS Account ID
aws sts get-caller-identity --query Account --output text

# 2. Crear archivo .env
make env

# 3. Editar .env con tus credenciales
# AWS_ACCOUNT_ID=123456789012
# AWS_REGION=us-east-1

# 4. Verificar configuración
make check-aws-vars
```

### Desplegar a AWS Lambda
Para instrucciones detalladas de despliegue en AWS, consulta **[BUILD.md](./BUILD.md)**

```bash
# Flujo completo de despliegue
make build        # Construir imagen
make ecr-create   # Crear repositorio (solo primera vez)
make deploy       # Subir a ECR y actualizar Lambda
```

## 📚 Dependencias Incluidas
- `pandas` >= 1.5.0 - Manipulación de datos
- `numpy` >= 1.24.0 - Cálculos numéricos
- `scipy` >= 1.10.0 - Funciones científicas
- `scikit-learn` == 1.7.2 - Machine learning
- `joblib` == 1.5.2 - Serialización de modelos
- `threadpoolctl` >= 3.1.0 - Gestión de threads

## 📊 Tamaño Estimado
- Imagen base AWS Lambda Python 3.10: ~600 MB
- Dependencias científicas: ~300 MB
- Modelo: 3.4 MB
- **Total**: ~900-950 MB

## 🔄 Actualización del Modelo

Cuando entrenes un nuevo modelo:
1. Ejecuta `python 2_training/train_model.py`
2. El modelo se copia automáticamente a esta carpeta (`5_docker/`)
3. Reconstruye la imagen Docker
4. Sube a ECR y actualiza Lambda

## ⚙️ Características
- ✅ Imagen base oficial de AWS Lambda
- ✅ Modelo pre-cargado para cold start rápido
- ✅ Instalación optimizada con `--only-binary=:all:`
- ✅ Variable de entorno `JOBLIB_TEMP_FOLDER=/tmp` configurada
- ✅ Compatible con API Gateway y invocaciones directas

## 📖 Documentación
- **[BUILD.md](./BUILD.md)** - Guía completa de construcción y despliegue
- **[lambda_function.py](./lambda_function.py)** - Código del handler con documentación
