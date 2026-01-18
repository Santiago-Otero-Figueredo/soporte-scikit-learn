# ============================================================================
# Makefile para el Clasificador de Tickets - AWS Lambda Docker
# ============================================================================
# Facilita los comandos más comunes durante el desarrollo y despliegue
# ============================================================================

.PHONY: help build up down logs test clean rebuild deploy

# Cargar variables desde .env si existe
ifneq (,$(wildcard .env))
    include .env
    export
endif

# Variables (valores por defecto si no están en .env)
DOCKER_IMAGE := ticket-classifier-lambda
DOCKER_TAG := latest
AWS_REGION ?= us-west-2
AWS_ACCOUNT_ID ?= 197368681498
ECR_REPO ?= ticket-classifier
AWS_LAMBDA_FUNCTION_NAME ?= n8n-soporte-agente


# ============================================================================
# Comandos de ayuda
# ============================================================================

help: ## Muestra esta ayuda
	@echo "Comandos disponibles:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'
	@echo ""

# ============================================================================
# Comandos de desarrollo local
# ============================================================================

build: ## Construir la imagen Docker
	docker-compose build

up: ## Iniciar el contenedor en segundo plano
	docker-compose up -d

down: ## Detener y eliminar el contenedor
	docker-compose down

logs: ## Ver los logs del contenedor
	docker-compose logs -f

restart: down up ## Reiniciar el contenedor

rebuild: down ## Reconstruir la imagen desde cero
	docker-compose build --no-cache
	docker-compose up -d

# ============================================================================
# Comandos de testing
# ============================================================================

test: ## Ejecutar prueba de predicción
	@echo "🧪 Enviando petición de prueba..."
	@curl -XPOST "http://localhost:9000/2015-03-31/functions/function/invocations" -d '{ \
		"consulta_busqueda": "hola necesito modificar mi calendario", \
		"info_ticket": { \
			"email_contacto": "juan.perez@correounivalle.edu.co" \
		} \
	}' | jq '.'

test-raw: ## Ejecutar prueba de predicción (sin formato JSON)
	@echo "🧪 Enviando petición de prueba..."
	@curl -XPOST "http://localhost:9000/2015-03-31/functions/function/invocations" -d '{ \
		"consulta_busqueda": "hola necesito modificar mi calendario", \
		"info_ticket": { \
			"email_contacto": "juan.perez@correounivalle.edu.co" \
		} \
	}'

# ============================================================================
# Comandos de limpieza
# ============================================================================

clean: ## Limpiar imágenes y contenedores no utilizados
	docker system prune -f

clean-all: ## Limpiar todo (PRECAUCIÓN: elimina imágenes, volúmenes)
	docker-compose down -v --rmi all
	docker system prune -af

# ============================================================================
# Comandos de AWS
# ============================================================================

env: ## Crear archivo .env desde .env.example
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "✅ Archivo .env creado. Por favor edítalo con tus configuraciones."; \
	else \
		echo "⚠️  El archivo .env ya existe."; \
	fi

check-aws-vars: ## Verificar que las variables de AWS estén configuradas
	@if [ -z "$(AWS_ACCOUNT_ID)" ]; then \
		echo "❌ ERROR: AWS_ACCOUNT_ID no está configurado"; \
		echo "Por favor configura las variables en el archivo .env"; \
		echo "Ejecuta: make env"; \
		exit 1; \
	fi
	@if [ -z "$(AWS_REGION)" ]; then \
		echo "❌ ERROR: AWS_REGION no está configurado"; \
		exit 1; \
	fi
	@echo "✅ Variables de AWS configuradas correctamente"

ecr-login: check-aws-vars ## Autenticarse en AWS ECR
	@echo "🔐 Autenticando en AWS ECR..."
	@echo "   Región: $(AWS_REGION)"
	@echo "   Cuenta: $(AWS_ACCOUNT_ID)"
	@aws ecr get-login-password --region $(AWS_REGION) | docker login --username AWS --password-stdin $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com

ecr-create: check-aws-vars ## Crear repositorio en ECR (solo primera vez)
	@echo "📦 Creando repositorio en ECR..."
	@echo "   Nombre: $(ECR_REPO)"
	@echo "   Región: $(AWS_REGION)"
	aws ecr create-repository \
		--repository-name $(ECR_REPO) \
		--region $(AWS_REGION)

tag: check-aws-vars ## Etiquetar imagen para ECR
	@echo "🏷️  Etiquetando imagen para ECR..."
	@echo "   Imagen: $(DOCKER_IMAGE):$(DOCKER_TAG)"
	@echo "   ECR URI: $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com/$(ECR_REPO):$(DOCKER_TAG)"
	@docker tag $(DOCKER_IMAGE):$(DOCKER_TAG) $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com/$(ECR_REPO):$(DOCKER_TAG)

push: tag ecr-login ## Subir imagen a ECR
	@echo "⬆️  Subiendo imagen a ECR..."
	@docker push $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com/$(ECR_REPO):$(DOCKER_TAG)

deploy: push ## Desplegar completamente (build + push + update lambda)
	@echo "🚀 Actualizando función Lambda..."
	@aws lambda update-function-code \
		--function-name $(AWS_LAMBDA_FUNCTION_NAME) \
		--image-uri $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com/$(ECR_REPO):$(DOCKER_TAG) \
		--region $(AWS_REGION)


update-config: check-aws-vars ## Actualizar RAM y Timeout en AWS Lambda
	@echo "⚙️  Actualizando configuración de Lambda..."
	@aws lambda update-function-configuration \
		--function-name $(AWS_LAMBDA_FUNCTION_NAME) \
		--memory-size $(AWS_LAMBDA_FUNCTION_MEMORY_SIZE) \
		--timeout $(AWS_LAMBDA_FUNCTION_TIMEOUT) \
		--region $(AWS_REGION)
	@echo "✅ Configuración actualizada: $(AWS_LAMBDA_FUNCTION_MEMORY_SIZE)MB / $(AWS_LAMBDA_FUNCTION_TIMEOUT)s"

# ============================================================================
# Comandos de información
# ============================================================================

status: ## Mostrar estado de los contenedores
	docker-compose ps

info: ## Mostrar información de la imagen
	@echo "📊 Información de la imagen:"
	@docker images | grep $(DOCKER_IMAGE)
	@echo ""
	@echo "📦 Tamaño total:"
	@docker images $(DOCKER_IMAGE):$(DOCKER_TAG) --format "{{.Size}}"

show-config: ## Mostrar configuración actual de AWS
	@echo "⚙️  Configuración actual:"
	@echo ""
	@echo "📦 Docker:"
	@echo "   Imagen: $(DOCKER_IMAGE):$(DOCKER_TAG)"
	@echo ""
	@echo "☁️  AWS:"
	@echo "   Account ID: $(AWS_ACCOUNT_ID)"
	@echo "   Región: $(AWS_REGION)"
	@echo "   Repositorio ECR: $(ECR_REPO)"
	@echo "   ECR URI: $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com/$(ECR_REPO):$(DOCKER_TAG)"
	@echo ""
	@echo "🔧 Lambda:"
	@echo "   Función: $(AWS_LAMBDA_FUNCTION_NAME)"
