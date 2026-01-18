# Fase 4: Testing y Evaluación

Scripts para evaluar el rendimiento del modelo con métricas detalladas.

## Archivos

- `test_model.py` - Evaluación completa del modelo

## Uso

```bash
python 4_testing/test_model.py
```

## Métricas Calculadas

### Métricas Generales
- **Accuracy**: Precisión general del modelo
- **Classification Report**: Métricas por categoría

### Métricas por Categoría
- **Precision**: % predicciones correctas de esa categoría
- **Recall**: % casos correctamente identificados
- **F1-Score**: Media armónica de precision/recall
- **Support**: Número de casos reales

## Salida

```
Accuracy: 0.85

Classification Report:
                     precision    recall  f1-score   support
Academic Success      0.89      0.87      0.88       45
Curriculo             0.82      0.84      0.83       38
...
```

Genera opcionalmente:
- `reporte_evaluacion_modelo.xlsx` - Reporte detallado

## Interpretación

- **Accuracy > 0.80**: Modelo aceptable
- **Accuracy > 0.85**: Modelo bueno
- **Accuracy > 0.90**: Modelo excelente

Por categoría:
- **F1-Score > 0.75**: Predicción confiable
- **F1-Score < 0.60**: Revisar datos de entrenamiento

## Notas

- Usa 20% de datos separados (no visto en entrenamiento)
- Métricas sobre datos balanceados post-oversampling