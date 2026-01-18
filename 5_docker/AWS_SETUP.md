# 🔐 Guía de Configuración de Credenciales AWS

Esta guía te ayudará a obtener y configurar las credenciales de AWS necesarias para subir la imagen Docker a ECR y desplegar en Lambda.

## 📋 Prerequisitos

1. Tener una cuenta de AWS activa
2. Permisos de IAM para:
   - Amazon ECR (Elastic Container Registry)
   - AWS Lambda
   - IAM (para crear roles si es necesario)

## 🔍 Paso 1: Obtener tu AWS Account ID

### Opción A: Desde AWS CLI (Recomendado)

Si ya tienes AWS CLI instalado y configurado:

```bash
aws sts get-caller-identity --query Account --output text
```

Esto te devolverá un número de 12 dígitos como: `123456789012`

### Opción B: Desde la Consola de AWS

1. Inicia sesión en la [Consola de AWS](https://console.aws.amazon.com/)
2. Haz clic en tu nombre de usuario en la esquina superior derecha
3. El Account ID aparece en el menú desplegable

## 🔑 Paso 2: Configurar AWS CLI (Primera vez)

Si aún no has configurado AWS CLI:

```bash
aws configure
```

Te pedirá:

```
AWS Access Key ID [None]: TU_ACCESS_KEY
AWS Secret Access Key [None]: TU_SECRET_KEY
Default region name [None]: us-east-1
Default output format [None]: json
```

### ¿Cómo obtener Access Key y Secret Key?

1. Ve a [IAM Console](https://console.aws.amazon.com/iam/)
2. En el menú izquierdo, haz clic en "Users"
3. Selecciona tu usuario (o crea uno nuevo)
4. Ve a la pestaña "Security credentials"
5. Haz clic en "Create access key"
6. Guarda el Access Key ID y Secret Access Key (solo se muestran una vez)

**⚠️ IMPORTANTE:** Nunca compartas estas credenciales públicamente.

## ⚙️ Paso 3: Configurar el archivo .env

### 1. Crear el archivo .env desde la plantilla

```bash
cd 5_docker
cp .env.example .env
```

### 2. Editar el archivo .env

Abre el archivo `.env` y configura estas variables:

```bash
# ID de tu cuenta de AWS (12 dígitos)
AWS_ACCOUNT_ID=123456789012

# Región de AWS
AWS_REGION=us-east-1

# Nombre del repositorio en ECR
ECR_REPO=ticket-classifier
```

### 3. (Opcional) Agregar credenciales explícitas

Si no usas `aws configure`, puedes agregar las credenciales directamente:

```bash
AWS_ACCESS_KEY_ID=tu_access_key_aqui
AWS_SECRET_ACCESS_KEY=tu_secret_key_aqui
```

**Nota:** Es más seguro usar `aws configure` que poner las credenciales en el archivo .env

## ✅ Paso 4: Verificar la configuración

### Verificar AWS CLI

```bash
aws sts get-caller-identity
```

Deberías ver:

```json
{
    "UserId": "AIDAIOSFODNN7EXAMPLE",
    "Account": "123456789012",
    "Arn": "arn:aws:iam::123456789012:user/tu-usuario"
}
```

### Verificar variables de entorno

```bash
cd 5_docker
make check-aws-vars
```

Deberías ver:

```
✅ Variables de AWS configuradas correctamente
```

## 🚀 Paso 5: Crear el repositorio en ECR (Primera vez)

```bash
make ecr-create
```

O manualmente:

```bash
aws ecr create-repository \
    --repository-name ticket-classifier \
    --region us-east-1
```

## 🔄 Flujo completo de despliegue

Una vez configurado todo:

```bash
# 1. Construir la imagen
make build

# 2. Autenticarse en ECR
make ecr-login

# 3. Etiquetar la imagen
make tag

# 4. Subir a ECR
make push

# O todo junto:
make deploy
```

## 🛡️ Buenas Prácticas de Seguridad

### 1. Usar IAM Roles en lugar de Access Keys

Si estás ejecutando en EC2 o similar, usa IAM Roles en lugar de Access Keys.

### 2. Principio de Menor Privilegio

Crea un usuario IAM con solo los permisos necesarios:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ecr:GetAuthorizationToken",
        "ecr:BatchCheckLayerAvailability",
        "ecr:GetDownloadUrlForLayer",
        "ecr:PutImage",
        "ecr:InitiateLayerUpload",
        "ecr:UploadLayerPart",
        "ecr:CompleteLayerUpload"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "lambda:UpdateFunctionCode",
        "lambda:GetFunction"
      ],
      "Resource": "arn:aws:lambda:us-east-1:123456789012:function:ticket-classifier"
    }
  ]
}
```

### 3. Rotar credenciales regularmente

Cambia tus Access Keys cada 90 días.

### 4. Agregar .env al .gitignore

**NUNCA** commitees el archivo `.env` al repositorio:

```bash
echo ".env" >> .gitignore
```

## 🆘 Troubleshooting

### Error: "Unable to locate credentials"

```bash
aws configure
```

### Error: "An error occurred (AccessDeniedException)"

Tu usuario IAM no tiene los permisos necesarios. Contacta al administrador de AWS.

### Error: "RepositoryNotFoundException"

Crea el repositorio primero:

```bash
make ecr-create
```

### Error: "AWS_ACCOUNT_ID no está configurado"

Verifica que el archivo `.env` existe y contiene `AWS_ACCOUNT_ID`:

```bash
cat .env | grep AWS_ACCOUNT_ID
```

## 📚 Referencias

- [AWS CLI Configuration](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-quickstart.html)
- [Amazon ECR User Guide](https://docs.aws.amazon.com/ecr/)
- [AWS Lambda Container Images](https://docs.aws.amazon.com/lambda/latest/dg/images-create.html)
