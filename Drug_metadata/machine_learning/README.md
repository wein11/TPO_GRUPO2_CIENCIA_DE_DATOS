# Pipeline de Machine Learning - Vías Moleculares (Genómica)

Este módulo contiene el pipeline de Machine Learning diseñado para predecir la vía molecular objetivo (`TARGET_PATHWAY`) de un compuesto farmacológico a partir de sus metadatos básicos.

## Estructura del Módulo
* `ml_pipeline_drug.py`: Script principal que carga el dataset consolidado, calcula features derivadas (como cantidad de sinónimos), construye el Pipeline de preprocesamiento, entrena un `RandomForestClassifier` y reporta métricas.
* `README.md`: Este archivo con instrucciones de uso y documentación.

## Requisitos de Software
Para ejecutar este pipeline se requiere Python 3.9 o superior y las siguientes bibliotecas de Python:

* `pandas`
* `numpy`
* `scikit-learn`

Puedes instalar todas las dependencias requeridas ejecutando:
```bash
pip install pandas numpy scikit-learn
```

## Datos Utilizados
El modelo utiliza el dataset consolidado oficial de compuestos asignado al equipo, ubicado en:
`../Genomics Drug Sensitivity/Datasets/Compounds-annotation_limpio.csv`

El script realiza de manera automática la ingeniería de características para calcular:
* `N_SYNONYMS`: Cantidad de sinónimos alternativos registrados para cada droga.

Además, filtra de forma transparente cualquier fila que no posea una etiqueta en `TARGET_PATHWAY`.

## Cómo Ejecutar
Para iniciar el pipeline de entrenamiento y evaluación, abre una terminal, dirígete a esta carpeta y ejecuta:
```bash
python ml_pipeline_drug.py
```

## Arquitectura y Resultados
El modelo predice una de las 24 categorías de `TARGET_PATHWAY` utilizando variables categóricas (`TARGET`, `SCREENING_SITE`) y numéricas (`N_SYNONYMS`). Todo el flujo de imputación de nulos y codificación/escalado se realiza de forma estricta mediante un Pipeline y un `ColumnTransformer` para garantizar la portabilidad y limpieza del modelo.

* **Algoritmo:** RandomForestClassifier (100 estimadores, profundidad máxima de 12, estratificado por balance de clases)
* **Exactitud (Accuracy):** **26.40%** (el baseline aleatorio para 24 clases balanceadas sería ~4.1%, demostrando que el modelo tiene capacidad de generalización real a pesar de la simplicidad de las features de metadatos).
