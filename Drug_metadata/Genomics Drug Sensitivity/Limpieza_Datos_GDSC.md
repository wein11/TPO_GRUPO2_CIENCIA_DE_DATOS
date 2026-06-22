# Limpieza del dataset — GDSC Compounds Annotation

**Dataset trabajado:** `Compounds-annotation.csv`  
**Salida CSV generada:** `Compounds-annotation_limpio.csv`  
**Salidas Parquet generadas:** capas `bronze`, `silver` y `gold`  
**Script asociado:** `pipeline.py`

Este documento resume las transformaciones de limpieza aplicadas al dataset de anotación de compuestos farmacológicos GDSC. Las decisiones están alineadas con el objetivo de analizar la composición del panel de drogas, su cobertura por vía molecular, sus targets y la completitud de sus metadatos para consumo posterior en reportes o tableros.

## Objetivo de la limpieza

Preparar `Compounds-annotation.csv` para análisis exploratorio, métricas de calidad y consumo en herramientas de visualización como PowerBI o Looker, manteniendo una estructura consistente, columnas interpretables y valores faltantes tratados de forma explícita.

## Casos de limpieza aplicados

### 1. Normalización de nombres de columnas

**Transformación:** se convierten los nombres de columnas a minúsculas, se eliminan espacios extra y se reemplazan caracteres problemáticos por guiones bajos.

Ejemplo:

```text
DRUG_ID -> drug_id
SCREENING_SITE -> screening_site
TARGET_PATHWAY -> target_pathway
```

**Justificación:** facilita el uso del dataset en Python, SQL, DBT y herramientas de BI, evitando errores por mayúsculas, espacios o caracteres inconsistentes.

### 2. Validación de estructura esperada

**Transformación:** el pipeline verifica que existan las columnas necesarias:

```text
drug_id
screening_site
drug_name
synonyms
target
target_pathway
```

**Justificación:** estas columnas son las mínimas necesarias para identificar cada compuesto, conocer el sitio de screening, analizar su blanco molecular y agruparlo por vía de señalización. Si falta alguna, el análisis pierde trazabilidad o contexto biológico.

### 3. Eliminación de duplicados exactos

**Transformación:** se eliminan filas completamente duplicadas.

**Justificación:** los duplicados exactos podrían inflar conteos de drogas por vía, por target o por sitio de screening. Para un panel farmacológico, cada fila debe representar un registro único del dataset fuente.

### 4. Validación y limpieza de `drug_id`

**Transformación:** `drug_id` se convierte a valor numérico, se eliminan IDs inválidos y se conservan solo valores positivos.

**Justificación:** `drug_id` funciona como identificador principal del compuesto. Un ID nulo, negativo, cero o no numérico impediría unir esta tabla con otras fuentes del proyecto y generaría inconsistencias en reportes.

### 5. Eliminación de duplicados por `drug_id`

**Transformación:** si existieran registros repetidos con el mismo `drug_id`, se conserva la primera aparición.

**Justificación:** como `drug_id` identifica técnicamente al compuesto dentro de GDSC, no debería repetirse. Mantener un único registro por ID evita ambigüedad en joins, métricas y visualizaciones.

### 6. Estandarización de variables categóricas

**Transformación:** las columnas de texto se limpian quitando espacios laterales y convirtiendo valores a mayúsculas.

Ejemplo:

```text
Erlotinib -> ERLOTINIB
EGFR signaling -> EGFR SIGNALING
```

**Justificación:** evita que valores iguales se cuenten como categorías distintas por diferencias de escritura. Esto es importante para agrupar correctamente por droga, target, vía molecular o sitio de screening.

### 7. Tratamiento de valores faltantes en `synonyms` y `target`

**Transformación:** los faltantes reales, textos vacíos y marcadores como `NA` o `None` se representan como:

```text
SIN DATO
```

**Justificación:** `synonyms` y `target` son campos informativos importantes, pero su ausencia no invalida completamente el registro. Usar `SIN DATO` permite cargar el dataset en un tablero sin perder filas y hace visible la falta de información.

### 8. Conservación de columnas relevantes para consumo

**Transformación:** el dataset limpio conserva solo las columnas necesarias para el análisis:

```text
drug_id
screening_site
drug_name
synonyms
target
target_pathway
```

**Justificación:** estas columnas cubren identificación, clasificación molecular y trazabilidad del compuesto. Evitar columnas irrelevantes simplifica el modelo de datos y reduce ruido en reportes.

## Adaptación para tablero

El archivo `Compounds-annotation_limpio.csv` y las salidas Gold en Parquet quedan preparados para consumo en herramientas de visualización porque:

- tiene nombres de columnas consistentes;
- no conserva campos vacíos reales en `synonyms` ni `target`;
- usa una etiqueta explícita para datos faltantes (`SIN DATO`);
- mantiene un identificador único (`drug_id`);
- contiene variables categóricas listas para filtros y segmentaciones.

## Persistencia por capas

Para alinear esta parte del proyecto con la arquitectura solicitada, el pipeline persiste los datos en formato Parquet:

### Bronze / RAW

```text
Genomics Drug Sensitivity/data/bronze/compounds_annotation_raw.parquet
```

Contiene el dataset crudo leído desde `Compounds-annotation.csv`, sin aplicar transformaciones de limpieza. Esta capa conserva la fuente original en formato columnar.

### Silver / STG

```text
Genomics Drug Sensitivity/data/silver/compounds_annotation_limpio.parquet
```

Contiene el dataset limpio y estandarizado, equivalente al CSV `Compounds-annotation_limpio.csv`.

### Gold / MART

```text
Genomics Drug Sensitivity/data/gold/dim_target_pathway.parquet
Genomics Drug Sensitivity/data/gold/fact_compounds.parquet
Genomics Drug Sensitivity/data/gold/mart_compounds_by_pathway.parquet
```

La capa Gold incluye:

- `dim_target_pathway`: dimensión de vías moleculares;
- `fact_compounds`: tabla de compuestos con referencia a la dimensión de vías;
- `mart_compounds_by_pathway`: vista de consumo agregada por vía molecular.

El mart Gold se construye a partir de un join entre `fact_compounds` y `dim_target_pathway`, y resume métricas útiles para tablero:

- cantidad de compuestos por vía;
- cantidad de compuestos por sitio de screening;
- cantidad y porcentaje de compuestos sin target;
- cantidad y porcentaje de compuestos sin sinónimos;
- cantidad de targets distintos por vía.

## Relación con el pipeline

Las transformaciones anteriores están implementadas en `pipeline.py`, principalmente en estas funciones:

- `normalizar_columnas`
- `validar_columnas_compounds`
- `eliminar_duplicados`
- `limpiar_drug_id`
- `limpiar_categoricas`
- `tratar_nulos_compounds`
- `pipeline_limpieza_compounds`

Además, el pipeline mantiene una etapa de preprocesamiento con `scikit-learn`, usando:

- `StandardScaler` para variables numéricas;
- `OneHotEncoder` para variables categóricas;
- `ColumnTransformer` para combinar ambos tratamientos.

Esto mantiene la estructura solicitada de pipeline con Pandas y Sklearn.

## Resultado esperado

Después de ejecutar:

```bash
./.venv/bin/python pipeline.py
```

se genera:

```text
Genomics Drug Sensitivity/Datasets/Compounds-annotation_limpio.csv
Genomics Drug Sensitivity/data/bronze/compounds_annotation_raw.parquet
Genomics Drug Sensitivity/data/silver/compounds_annotation_limpio.parquet
Genomics Drug Sensitivity/data/gold/dim_target_pathway.parquet
Genomics Drug Sensitivity/data/gold/fact_compounds.parquet
Genomics Drug Sensitivity/data/gold/mart_compounds_by_pathway.parquet
```

El dataset Silver queda con 621 registros y 6 columnas limpias, normalizadas y listas para análisis. El mart Gold queda con 24 registros, uno por vía molecular.
