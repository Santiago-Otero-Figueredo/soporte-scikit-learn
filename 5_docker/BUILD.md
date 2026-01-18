# 🐳 Guía de Construcción y Despliegue - AWS Lambda Docker

Esta guía te ayudará a construir y desplegar la imagen Docker del clasificador de tickets en AWS Lambda.

## 📋 Pre-requisitos

1. **Docker instalado** ([Descargar Docker](https://www.docker.com/products/docker-desktop))
2. **Docker Compose instalado** (incluido con Docker Desktop)
3. **AWS CLI configurado** ([Guía de instalación](https://aws.amazon.com/cli/))
4. **Cuenta de AWS** con permisos para:
   - Amazon ECR (Elastic Container Registry)
   - AWS Lambda

## ⚙️ Paso 0: Configurar Variables de Entorno

### Crear archivo .env

Copia el archivo de ejemplo y ajusta las variables según tu configuración:

```bash
cp .env.example .env
```

Edita el archivo `.env` con tus configuraciones:

```bash
# Ejemplo de configuración
LOG_LEVEL=INFO
AWS_REGION=us-east-1
MIN_CONFIDENCE_THRESHOLD=0.5
DEBUG_MODE=false
```

## 🚀 Opción A: Usar Docker Compose (Recomendado para desarrollo)

### Construir y ejecutar con docker-compose:

```bash
# Construir la imagen
docker-compose build

# Ejecutar el contenedor
docker-compose up -d

# Ver logs
docker-compose logs -f

# Detener el contenedor
docker-compose down
```

### Probar con docker-compose ejecutándose:

```bash
curl -XPOST "http://localhost:9000/2015-03-31/functions/function/invocations" -d '{
  "consulta_busqueda": "hola necesito modificar mi calendario",
  "info_ticket": {
    "email_contacto": "juan.perez@correounivalle.edu.co"
  }
}'
```

## 🛠️ Opción B: Usar Docker directamente

## 🏗️ Paso 1: Construir la imagen Docker

Desde la carpeta `5_docker/`, ejecuta:

```bash
docker build -t ticket-classifier:latest .
```

### Verificar que la imagen se construyó correctamente:

```bash
docker images | grep ticket-classifier
```

## 🧪 Paso 2: Probar localmente (Opcional pero recomendado)

Ejecuta la imagen localmente para verificar que funciona:

```bash
docker run -p 9000:8080 ticket-classifier:latest
```

En otra terminal, envía una petición de prueba:

```bash
curl -XPOST "http://localhost:9000/2015-03-31/functions/function/invocations" -d '{
  "consulta_busqueda": "hola necesito modificar mi calendario",
  "datos_estudiante_afectado": "",
  "info_ticket": {
    "id": "12345",
    "asunto": "Consulta calendario",
    "primer_nombre_contacto": "Juan",
    "email_contacto": "juan.perez@correounivalle.edu.co"
  },
  "tiene_captura_error": "no",
  "sentimiento": "neutral"
}'
```

## 🚀 Paso 3: Subir a AWS ECR

### 3.1 Crear repositorio en ECR (solo primera vez)

```bash
aws ecr create-repository \
    --repository-name ticket-classifier \
    --region us-west-2
```

### 3.2 Autenticarse en ECR

```bash
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <TU_AWS_ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com
```

**Nota:** Reemplaza `<TU_AWS_ACCOUNT_ID>` con tu ID de cuenta de AWS.

### 3.3 Etiquetar la imagen

```bash
docker tag ticket-classifier:latest <TU_AWS_ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/ticket-classifier:latest
```

### 3.4 Subir la imagen

```bash
docker push <TU_AWS_ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/ticket-classifier:latest
```

## ⚡ Paso 4: Crear/Actualizar función Lambda

### 4.1 Crear función Lambda (solo primera vez)

```bash
aws lambda create-function \
    --function-name ticket-classifier \
    --package-type Image \
    --code ImageUri=<TU_AWS_ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/ticket-classifier:latest \
    --role arn:aws:iam::<TU_AWS_ACCOUNT_ID>:role/<TU_LAMBDA_ROLE> \
    --region us-east-1 \
    --timeout 30 \
    --memory-size 512
```

### 4.2 Actualizar función existente

Si ya existe la función Lambda, solo actualiza la imagen:

```bash
aws lambda update-function-code \
    --function-name ticket-classifier \
    --image-uri <TU_AWS_ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/ticket-classifier:latest \
    --region us-east-1
```

## 🧹 Comandos útiles

### Ver logs de Docker:
```bash
docker logs <container_id>
```

### Eliminar imagen local:
```bash
docker rmi ticket-classifier:latest
```

### Ver repositorios ECR:
```bash
aws ecr describe-repositories --region us-east-1
```

### Ver imágenes en ECR:
```bash
aws ecr list-images --repository-name ticket-classifier --region us-east-1
```

## 📝 Notas importantes

1. **Tamaño de la imagen**: Las imágenes Docker para Lambda tienen un límite de 10GB
2. **Timeout**: Configura un timeout apropiado (recomendado: 30 segundos mínimo)
3. **Memoria**: Recomendado mínimo 512MB para scikit-learn
4. **Variables de entorno**: Si necesitas agregar variables, usa `--environment` en el comando de creación

## 🔄 Flujo de actualización del modelo

Cuando entrenes un nuevo modelo:

1. Ejecuta `python 2_training/train_model.py` (esto copia el modelo a `5_docker/`)
2. Reconstruye la imagen Docker (Paso 1)
3. Sube la nueva imagen a ECR (Pasos 3.2-3.4)
4. Actualiza la función Lambda (Paso 4.2)

## 🆘 Troubleshooting

### Error: "Access Denied" al subir a ECR
- Verifica que tengas permisos en IAM para ECR
- Verifica que ejecutaste el comando de autenticación (Paso 3.2)

### Error: "Function code image not found"
- Verifica que la URI de la imagen sea correcta
- Asegúrate de que la imagen se subió exitosamente a ECR

### Error: "Task timed out"
- Aumenta el timeout de la función Lambda
- Considera aumentar la memoria asignada
