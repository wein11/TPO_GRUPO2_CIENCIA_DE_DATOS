# subtes_dbt — Pipeline ELT (Capas RAW → STG → MART)

Proyecto dbt que implementa el pipeline ELT completo para el dataset de molinetes del Subte de Buenos Aires (2015–2024), bajo arquitectura **Medallion (RAW → STG → MART)**.

## Arquitectura

```
CSV originales (seeds/)
        ↓   build_subte_consolidado_parquet.py   [único paso en Python — ingesta externa]
data/subte_consolidado.parquet   ← RAW (Bronze): ÚNICA fuente que lee dbt
        ↓
┌─────────────────────── dbt build (orquestador) ───────────────────────┐
│ subte_consolidado (view)      ← RAW: lectura del Parquet               │
│        ↓                                                               │
│ stg_subte (external)          ← STG (Silver): limpieza + normalización │
│        ↓                          → escribe data/stg/stg_subte.parquet │
│ dim_fecha / dim_linea         ← MART (Gold): modelo estrella           │
│ dim_estacion / fact_pasajeros ← MART_BI   → escribe data/mart/*.parquet│
│ mart_ml                       ← MART_ML   → escribe data/mart_ml/*     │
│        +                                                               │
│ data_quality_metrics + tests  ← validación de umbrales de calidad      │
└────────────────────────────────────────────────────────────────────────┘
        ↓
data/stg/stg_subte.parquet       ← STG (Silver) persistida en Parquet
data/mart/*.parquet              ← Consumo por dashboard (PowerBI/Looker)
data/mart_ml/mart_ml.parquet     ← Consumo por sklearn
```

**dbt es el corazón del pipeline.** La orquestación entre capas la resuelve dbt a
través del DAG de `ref()`; un único comando `dbt build` corre RAW → STG → MART y los
tests en el orden de dependencias correcto. La escritura a Parquet de cada capa la
hace **dbt-duckdb** con la materialización `external` (no hay scripts de export en
Python). Python se usa **solo** para la ingesta externa de los CSV crudos (formatos
heterogéneos por año) que produce el Parquet RAW.

## Modelos

| Capa | Modelo | Materialización | Descripción |
|------|--------|-----------------|-------------|
| RAW  | `subte_consolidado` | view | Lee el Parquet consolidado |
| RAW  | `data_quality_metrics` | table | Métricas de calidad + umbrales |
| STG  | `stg_subte` | external → `data/stg/` | Limpieza, deduplicación y normalización |
| MART | `dim_fecha` | external → `data/mart/` | Dimensión temporal con atributos jerárquicos |
| MART | `dim_linea` | external → `data/mart/` | Catálogo de las 6 líneas del Subte BA |
| MART | `dim_estacion` | external → `data/mart/` | Catálogo de estaciones por línea |
| MART | `fact_pasajeros` | external → `data/mart/` | Hechos: pasajeros por día × línea × estación |
| MART | `mart_ml` | external → `data/mart_ml/` | Dataset con features para modelo de ML |

## Transformaciones STG (Data Cleaning)

Aplicadas en `stg_subte.sql`:

1. **Eliminación de fechas inválidas** — filas con `fecha IS NULL` o fuera del rango 2015–2024.
2. **Eliminación de pasajeros inválidos** — `cantidad_pasajeros NULL` o negativos.
3. **Normalización de líneas** — se retienen solo las 6 líneas oficiales (`Línea A` … `Línea H`); registros fuera de dominio se descartan.
4. **Deduplicación** — cuando la misma clave natural (`fecha, hora, linea, estacion, molinete`) aparece más de una vez (problema documentado en 2020), se consolida sumando pasajeros.
5. **Normalización de estaciones** — `TRIM` para eliminar espacios extra al inicio/fin del nombre, presentes en archivos de distintos años.
6. **Estandarización de hora** — se retiene como `VARCHAR` en formato consistente entre todos los CSV.

## Métricas de calidad (RAW)

Calculadas sobre `subte_consolidado` (datos crudos):

| Métrica | Umbral | Resultado |
|---------|--------|-----------|
| Completitud | >= 98% | PASA |
| Validez de pasajeros | >= 99.9% | PASA |
| Unicidad | >= 99.9% | **No alcanza** (99.30%) → `WARN` en `dbt build` |
| Validez de línea | >= 99.5% | PASA |

**Hallazgo:** los duplicados están concentrados en 2020 (`historico2.csv`). La deduplicación se aplica en la capa STG.

## Modelo estrella (MART_BI)

Para el dashboard gerencial:

- **Dimensiones:** `dim_fecha`, `dim_linea`, `dim_estacion`
- **Fact:** `fact_pasajeros` (grain: día × línea × estación)
- **Filtros disponibles:** año, mes, trimestre, línea, tipo de día (hábil/finde)

## MART_ML

`mart_ml` contiene una fila por `(fecha, linea, estacion)` con:

- **Features:** `anio`, `mes`, `dia_semana_num`, `es_fin_de_semana`, `linea`, `estacion`, `promedio_historico_estacion`, `promedio_mes_estacion`
- **Target:** `total_pasajeros_dia`
- Uso sugerido: regresión para predecir demanda diaria por estación.

## Cómo usar el proyecto

### Paso 1 — Preparar el entorno (solo la primera vez)

```powershell
cd subtes_dbt
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

> Usar **Python 3.12**. Con Python 3.14, dbt no arranca en Windows.

### Paso 2 — Conseguir los datos

Descargar `data/subte_consolidado.parquet` (~240 MB) desde el enlace del equipo:
**https://drive.google.com/drive/folders/1mhA5UrjIbTGev0vW6C0e0AtNqi-_9SmU**

Colocarlo en `subtes_dbt/data/subte_consolidado.parquet`.

*(Alternativa: generarlo desde los CSV con `python scripts/build_subte_consolidado_parquet.py`)*

### Paso 3 — Correr el pipeline completo (un solo comando)

`dbt build` es el orquestador: construye RAW → STG → MART en el orden del DAG y
corre los tests de calidad. Como STG y MART son materializaciones `external`, dbt
**escribe los Parquet** de cada capa en `data/stg/`, `data/mart/` y `data/mart_ml/`
en la misma corrida (no hace falta ningún script extra).

```powershell
.venv\Scripts\dbt build --profiles-dir .
```

Al finalizar deberías ver los modelos en verde y los tests de calidad, con **1
advertencia** (`WARN`) en la unicidad de RAW — documentada, se corrige en STG. El
test está configurado como `severity='warn'`, así que `dbt build` termina con éxito
(exit code 0) pero el hallazgo queda visible en la salida.

> Variantes útiles: `dbt run --profiles-dir .` (solo modelos, sin tests) y
> `dbt test --profiles-dir .` (solo tests). `dbt build` equivale a correr ambos
> respetando dependencias.

> Las carpetas `data/stg/`, `data/mart/` y `data/mart_ml/` deben existir antes de
> correr (DuckDB no crea directorios). Vienen versionadas con un `.gitkeep`.

## Estructura

```
subtes_dbt/
├── models/
│   ├── raw/
│   │   ├── subte_consolidado.sql       # Lee el Parquet (RAW)
│   │   └── data_quality_metrics.sql    # Métricas de calidad
│   ├── stg/
│   │   └── stg_subte.sql               # Limpieza y normalización (STG)
│   └── mart/
│       ├── dim_fecha.sql               # Dimensión temporal
│       ├── dim_linea.sql               # Dimensión línea
│       ├── dim_estacion.sql            # Dimensión estación
│       ├── fact_pasajeros.sql          # Tabla de hechos (MART_BI)
│       └── mart_ml.sql                 # Dataset para ML (MART_ML)
├── tests/                              # Tests de umbral (dbt test)
├── scripts/
│   ├── build_subte_consolidado_parquet.py   # Ingesta externa: CSV → Parquet RAW
│   └── run_quality_metrics.py               # Métricas sin dbt (auxiliar)
├── data/                               # Parquets locales (contenido no va a git)
│   ├── subte_consolidado.parquet       # RAW (fuente que lee dbt)
│   ├── stg/                            # STG (Silver)   — lo escribe dbt
│   ├── mart/                           # MART_BI (dashboard) — lo escribe dbt
│   └── mart_ml/                        # MART_ML (sklearn)   — lo escribe dbt
└── profiles.yml                        # Configuración DuckDB
