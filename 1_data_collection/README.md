# Fase 1: Recolección y Procesamiento de Datos

Esta fase se encarga de obtener datos desde la API de Freshdesk, limpiarlos y prepararlos para el entrenamiento.

## Archivos

- `data_processing.py` - Cliente API Freshdesk + limpieza de datos
- `data/raw/` - Datos originales descargados
- `data/processed/` - Datos limpios para entrenamiento
- `data/contacts/` - Cache de contactos

## Uso

```bash
python 1_data_collection/data_processing.py
```

## Proceso de Limpieza

1. Descarga tickets desde Freshdesk API con paginación
2. Descarga y cachea contactos
3. Limpia el texto:
   - Elimina URLs, HTML, Markdown
   - Elimina avisos legales
   - Remueve emojis y caracteres especiales
   - Normaliza espacios
4. Filtra emails no válidos (dominios técnicos)
5. Normaliza etiquetas a categorías estándar
6. Aplica filtrado estratificado para balanceo
7. Exporta a Excel

## Variables de Entorno

Configurar en `.env`:
```
FRESHDESK_DOMAIN=tu-dominio.freshdesk.com
FRESHDESK_API_KEY=tu_api_key
```

## Salida

- `data/processed/tickets_limpios.xlsx` - Dataset limpio listo para entrenamiento