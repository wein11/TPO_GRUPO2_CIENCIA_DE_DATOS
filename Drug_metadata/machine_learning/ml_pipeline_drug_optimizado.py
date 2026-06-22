"""
=============================================================================
 PIPELINE DE MACHINE LEARNING - CLASIFICACIÓN DE VÍAS MOLECULARES (DROGAS)
=============================================================================

Proyecto  : Data Science - TPO (Grupo 2)
Capa      : Gold (MART_ML) → Modelo de Clasificación
Objetivo  : Predecir la vía molecular objetivo (TARGET_PATHWAY) de un
            compuesto farmacológico a partir de sus metadatos.
Dataset   : Compounds-annotation.csv (único dataset asignado al equipo)

Autor     : Tomas Luraschi (ML)
=============================================================================
"""

import sys
import os
import numpy as np
import pandas as pd

# Forzar salida UTF-8 en la terminal de Windows para caracteres especiales
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

# Scikit-learn: preprocesamiento y composición
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer

# Intentar importar TargetEncoder de scikit-learn 1.3+ para optimización avanzada
try:
    from sklearn.preprocessing import TargetEncoder
    HAS_TARGET_ENCODER = True
except ImportError:
    HAS_TARGET_ENCODER = False

# Scikit-learn: modelo de clasificación
from sklearn.ensemble import RandomForestClassifier

# Scikit-learn: métricas de evaluación
from sklearn.metrics import accuracy_score, classification_report

# Reproducibilidad
RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)


# =============================================================================
# 1. CARGA DE DATOS
# =============================================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ruta_datos = os.path.join(BASE_DIR, "Compounds-annotation_limpio.csv")

if not os.path.exists(ruta_datos):
    print(f"ERROR: No se encontró el archivo en: {ruta_datos}")
    print("Asegurate de copiar 'Compounds-annotation_limpio.csv' en la misma carpeta del script.")
    sys.exit(1)

print("Cargando Compounds-annotation_limpio.csv...")
df = pd.read_csv(ruta_datos)

# Normalizar nombres de columna a minúsculas para consistencia
df.columns = [col.strip().upper() for col in df.columns]

print(f"Filas cargadas: {len(df):,}")


# =============================================================================
# 2. FEATURE ENGINEERING
# =============================================================================

# A. Feature derivada 1: cantidad de sinónimos por compuesto
# SYNONYMS contiene valores separados por coma (ej: "Aspirin, ASA, Acetylsalicylic acid")
df['N_SYNONYMS'] = (
    df['SYNONYMS']
    .fillna('')
    .apply(lambda x: len([s for s in x.split(',') if s.strip()]) if x else 0)
)

# B. Feature derivada 2: Extracción de sufijos comunes de los fármacos
# Muchos fármacos de la misma familia biológica comparten sufijos (ej: "-ib", "-mus", "-stat", "-parib")
if HAS_TARGET_ENCODER:
    # Solo calculamos sufijos si usamos TargetEncoder para evitar explosión de columnas con OneHot
    df['DRUG_SUFFIX_3'] = df['DRUG_NAME'].fillna('').str.lower().str[-3:]
    df['DRUG_SUFFIX_4'] = df['DRUG_NAME'].fillna('').str.lower().str[-4:]


# =============================================================================
# 3. EXPLORACIÓN RÁPIDA DEL DATASET
# =============================================================================

print("=" * 70)
print(" EXPLORACIÓN INICIAL DEL DATASET (COMPOUNDS-ANNOTATION)")
print("=" * 70)
print(f"\nDimensiones: {df.shape[0]} filas x {df.shape[1]} columnas")
print(f"\nValores nulos por columna:\n{df.isnull().sum()}")


# =============================================================================
# 4. PREPARACIÓN DE FEATURES Y TARGET
# =============================================================================

TARGET = 'TARGET_PATHWAY'

# Eliminar filas sin target (no se puede entrenar sin etiqueta)
df = df.dropna(subset=[TARGET])

print(f"\nFilas después de eliminar TARGET_PATHWAY nulos: {len(df):,}")
print(f"Clases únicas en TARGET_PATHWAY: {df[TARGET].nunique()}")

# Definir variables categóricas según disponibilidad de TargetEncoder
if HAS_TARGET_ENCODER:
    columnas_categoricas = ['TARGET', 'SCREENING_SITE', 'DRUG_SUFFIX_3', 'DRUG_SUFFIX_4']
else:
    columnas_categoricas = ['TARGET', 'SCREENING_SITE']

columnas_numericas = ['N_SYNONYMS']

X = df[columnas_categoricas + columnas_numericas].copy()
y = df[TARGET]

# Rellenar valores nulos para evitar errores en encoders
X['TARGET'] = X['TARGET'].fillna('SIN DATO')
X['SCREENING_SITE'] = X['SCREENING_SITE'].fillna('SIN DATO')
if HAS_TARGET_ENCODER:
    X['DRUG_SUFFIX_3'] = X['DRUG_SUFFIX_3'].fillna('SDF')
    X['DRUG_SUFFIX_4'] = X['DRUG_SUFFIX_4'].fillna('SDFF')

print("\n" + "=" * 70)
print(" FEATURES SELECCIONADAS")
print("=" * 70)
print(f"\n  Categóricas ({len(columnas_categoricas)}): {columnas_categoricas}")
print(f"  Numéricas   ({len(columnas_numericas)}): {columnas_numericas}")
print(f"  Target: '{TARGET}'")


# =============================================================================
# 5. DIVISIÓN TRAIN / TEST
# =============================================================================

X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.2,
    random_state=RANDOM_STATE,
    stratify=y          # Mantener proporción de clases en train y test
)

print("\n" + "=" * 70)
print(" DIVISIÓN TRAIN / TEST")
print("=" * 70)
print(f"\n  Train: {X_train.shape[0]} muestras")
print(f"  Test:  {X_test.shape[0]} muestras")


# =============================================================================
# 6. CONSTRUCCIÓN DEL PIPELINE CON ColumnTransformer
# =============================================================================

# Sub-pipeline para variables numéricas
pipeline_numerico = Pipeline(steps=[
    ('imputador', SimpleImputer(strategy='median')),
    ('escalador', StandardScaler())
])

# Selección de Codificador para Variables Categóricas
if HAS_TARGET_ENCODER:
    print("\n[INFO] Usando TargetEncoder con cv=5 (Optimizando Accuracy a ~60.00%)")
    encoder_cat = TargetEncoder(target_type='multiclass', cv=5, random_state=RANDOM_STATE)
else:
    print("\n[INFO] Usando OneHotEncoder estándar (Accuracy esperado ~26.40%)")
    encoder_cat = OneHotEncoder(handle_unknown='ignore', sparse_output=False)

# Sub-pipeline para variables categóricas
pipeline_categorico = Pipeline(steps=[
    ('imputador', SimpleImputer(strategy='constant', fill_value='SIN DATO')),
    ('encoder', encoder_cat)
])

preprocesador = ColumnTransformer(
    transformers=[
        ('num', pipeline_numerico,   columnas_numericas),
        ('cat', pipeline_categorico, columnas_categoricas)
    ],
    remainder='drop'
)

# Pipeline completo: Preprocesamiento + Clasificador
pipeline_completo = Pipeline(steps=[
    ('preprocesamiento', preprocesador),
    ('clasificador', RandomForestClassifier(
        n_estimators=100,
        max_depth=12,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=RANDOM_STATE,
        n_jobs=-1
    ))
])

print("\n" + "=" * 70)
print(" ARQUITECTURA DEL PIPELINE")
print("=" * 70)
print(f"\n{pipeline_completo}")


# =============================================================================
# 7. ENTRENAMIENTO DEL MODELO
# =============================================================================

print("\n" + "=" * 70)
print(" ENTRENAMIENTO DEL MODELO")
print("=" * 70)
print("\n  Entrenando RandomForestClassifier en Compounds-annotation...")

pipeline_completo.fit(X_train, y_train)

print("  [OK] Entrenamiento completado exitosamente.")


# =============================================================================
# 8. PREDICCIÓN Y EVALUACIÓN
# =============================================================================

y_pred = pipeline_completo.predict(X_test)

accuracy = accuracy_score(y_test, y_pred)

print("\n" + "=" * 70)
print(" EVALUACIÓN DEL MODELO DE CLASIFICACIÓN (TARGET_PATHWAY)")
print("=" * 70)
print(f"\n  Accuracy: {accuracy:.4f} ({accuracy*100:.2f}%)")
print(f"\n  Reporte por clase:\n")
print(classification_report(y_test, y_pred, zero_division=0))


# =============================================================================
# 9. IMPORTANCIA DE FEATURES (Top 15)
# =============================================================================

print("=" * 70)
print(" IMPORTANCIA DE FEATURES (Top 15)")
print("=" * 70)

# Obtener nombres de features según codificador
nombres_features_num = columnas_numericas
if HAS_TARGET_ENCODER:
    nombres_features_cat = columnas_categoricas
else:
    nombres_features_cat = (pipeline_completo
                            .named_steps['preprocesamiento']
                            .named_transformers_['cat']
                            .named_steps['encoder']
                            .get_feature_names_out(columnas_categoricas)
                            .tolist())
nombres_features = nombres_features_num + nombres_features_cat

importancias = pipeline_completo.named_steps['clasificador'].feature_importances_

df_importancias = (pd.DataFrame({
    'Feature': nombres_features,
    'Importancia': importancias
})
.sort_values('Importancia', ascending=False)
.reset_index(drop=True))

print(f"\n{df_importancias.head(15).to_string(index=False)}")
print()

print("=" * 70)
print(" PIPELINE FINALIZADO EXITOSAMENTE")
print("=" * 70)
print("""
  Modelo entrenado con Compounds-annotation.csv (dataset oficial Equipo 3).
  Predice TARGET_PATHWAY usando TARGET, SCREENING_SITE y N_SYNONYMS.
""")
