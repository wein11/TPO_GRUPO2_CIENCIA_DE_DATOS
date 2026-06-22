import pandas as pd
from pathlib import Path

from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline


COLUMNAS_ESPERADAS = [
    "drug_id",
    "screening_site",
    "drug_name",
    "synonyms",
    "target",
    "target_pathway",
]

COLUMNAS_OBLIGATORIAS = [
    "drug_id",
    "screening_site",
    "drug_name",
    "target_pathway",
]

MARCADORES_FALTANTES = {"", "NA", "N/A", "NONE", "NULL", "NAN", "SIN DATO"}

DATASET_ENTRADA = Path("Genomics Drug Sensitivity") / "Datasets" / "Compounds-annotation.csv"
DATASET_SALIDA = Path("Genomics Drug Sensitivity") / "Datasets" / "Compounds-annotation_limpio.csv"

DATA_DIR = Path("Genomics Drug Sensitivity") / "data"
BRONZE_DIR = DATA_DIR / "bronze"
SILVER_DIR = DATA_DIR / "silver"
GOLD_DIR = DATA_DIR / "gold"

BRONZE_PARQUET = BRONZE_DIR / "compounds_annotation_raw.parquet"
SILVER_PARQUET = SILVER_DIR / "compounds_annotation_limpio.parquet"
GOLD_DIM_PATHWAY = GOLD_DIR / "dim_target_pathway.parquet"
GOLD_FACT_COMPOUNDS = GOLD_DIR / "fact_compounds.parquet"
GOLD_MART_PATHWAY = GOLD_DIR / "mart_compounds_by_pathway.parquet"


# Carga el unico dataset usado por el proyecto.
def cargar_dataset_compounds(ruta_archivo=DATASET_ENTRADA):
    ruta_archivo = Path(ruta_archivo)

    if ruta_archivo.name != "Compounds-annotation.csv":
        raise ValueError("El proyecto debe ejecutarse solamente con Compounds-annotation.csv")

    return pd.read_csv(ruta_archivo, encoding="utf-8-sig", keep_default_na=False)


def asegurar_directorios_salida():
    for carpeta in [BRONZE_DIR, SILVER_DIR, GOLD_DIR, DATASET_SALIDA.parent]:
        carpeta.mkdir(parents=True, exist_ok=True)


# Normaliza los nombres de las columnas para trabajar con un formato consistente.
def normalizar_columnas(df):
    df = df.copy()

    df.columns = (
        df.columns
        .str.lower()
        .str.strip()
        .str.replace(r"\s+", "_", regex=True)
        .str.replace("-", "_")
        .str.replace(".", "", regex=False)
        .str.replace(r"[^a-z0-9_]", "", regex=True)
        .str.replace(r"_+", "_", regex=True)
        .str.strip("_")
    )

    return df


# Elimina filas duplicadas del dataset.
def eliminar_duplicados(df):
    df = df.copy()
    df = df.drop_duplicates()
    return df


# Verifica que el archivo tenga la estructura esperada para Compounds-annotation.csv.
def validar_columnas_compounds(df):
    columnas_faltantes = [col for col in COLUMNAS_ESPERADAS if col not in df.columns]

    if columnas_faltantes:
        raise ValueError(f"Faltan columnas esperadas: {columnas_faltantes}")

    return df[COLUMNAS_ESPERADAS].copy()


# Limpia el identificador numerico de cada compuesto.
def limpiar_drug_id(df):
    df = df.copy()
    df["drug_id"] = pd.to_numeric(df["drug_id"], errors="coerce")
    df = df[df["drug_id"].notna()]
    df = df[df["drug_id"] > 0]
    df["drug_id"] = df["drug_id"].astype(int)

    df = df.drop_duplicates(subset=["drug_id"], keep="first")

    return df


# Limpia columnas categoricas quitando espacios y unificando texto en mayusculas.
def limpiar_categoricas(df):
    df = df.copy()

    columnas_categoricas = df.select_dtypes(include=["object", "string"]).columns

    for col in columnas_categoricas:
        df[col] = (
            df[col]
            .astype("string")
            .str.strip()
            .str.upper()
            .replace(list(MARCADORES_FALTANTES), pd.NA)
        )

    return df


# Completa los nulos segun el significado de las columnas de Compounds-annotation.csv.
def tratar_nulos_compounds(df):
    df = df.copy()

    df = df.dropna(subset=COLUMNAS_OBLIGATORIAS)

    for col in ["synonyms", "target"]:
        df[col] = df[col].fillna("SIN DATO")

    return df


# Ejecuta todos los pasos de limpieza sobre Compounds-annotation.csv.
def pipeline_limpieza_compounds(ruta_archivo=DATASET_ENTRADA):
    df = cargar_dataset_compounds(ruta_archivo)
    df = normalizar_columnas(df)
    df = validar_columnas_compounds(df)
    df = eliminar_duplicados(df)
    df = limpiar_drug_id(df)
    df = limpiar_categoricas(df)
    df = tratar_nulos_compounds(df)

    return df


# Identifica automaticamente que columnas son numericas y cuales categoricas.
def obtener_columnas_por_tipo(df):
    columnas_numericas = df.select_dtypes(include=["int64", "float64"]).columns.tolist()
    columnas_categoricas = df.select_dtypes(include=["object", "string", "category", "bool"]).columns.tolist()

    return columnas_numericas, columnas_categoricas


# Crea el preprocesador de scikit-learn para escalar numericas y codificar categoricas.
def crear_preprocesador(columnas_numericas, columnas_categoricas):
    transformers = []

    if columnas_numericas:
        numeric_transformer = Pipeline(steps=[
            ("scaler", StandardScaler())
        ])
        transformers.append(("num", numeric_transformer, columnas_numericas))

    if columnas_categoricas:
        categorical_transformer = Pipeline(steps=[
            ("encoder", OneHotEncoder(handle_unknown="ignore"))
        ])
        transformers.append(("cat", categorical_transformer, columnas_categoricas))

    preprocessor = ColumnTransformer(transformers=transformers)

    return preprocessor


# Guarda el dataset limpio como CSV sin incluir el indice de pandas.
def guardar_dataset_limpio(df, ruta_salida):
    df.to_csv(ruta_salida, index=False)


def guardar_parquet(df, ruta_salida):
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(ruta_salida, index=False)


def crear_dim_target_pathway(df_limpio):
    dim = (
        df_limpio[["target_pathway"]]
        .drop_duplicates()
        .sort_values("target_pathway")
        .reset_index(drop=True)
    )
    dim.insert(0, "target_pathway_id", range(1, len(dim) + 1))
    return dim


def crear_fact_compounds(df_limpio, dim_target_pathway):
    fact = df_limpio.merge(dim_target_pathway, on="target_pathway", how="left")
    columnas_fact = [
        "drug_id",
        "screening_site",
        "drug_name",
        "synonyms",
        "target",
        "target_pathway_id",
    ]
    return fact[columnas_fact].copy()


def crear_mart_compounds_by_pathway(fact_compounds, dim_target_pathway):
    base = fact_compounds.merge(dim_target_pathway, on="target_pathway_id", how="left")

    mart = (
        base
        .groupby(["target_pathway_id", "target_pathway"], as_index=False)
        .agg(
            n_compounds=("drug_id", "nunique"),
            n_compounds_sanger=("screening_site", lambda x: (x == "SANGER").sum()),
            n_compounds_mgh=("screening_site", lambda x: (x == "MGH").sum()),
            n_compounds_sin_target=("target", lambda x: (x == "SIN DATO").sum()),
            n_compounds_sin_synonyms=("synonyms", lambda x: (x == "SIN DATO").sum()),
            n_targets=("target", lambda x: x[x != "SIN DATO"].nunique()),
        )
    )

    mart["pct_sin_target"] = (
        mart["n_compounds_sin_target"] / mart["n_compounds"] * 100
    ).round(2)
    mart["pct_sin_synonyms"] = (
        mart["n_compounds_sin_synonyms"] / mart["n_compounds"] * 100
    ).round(2)

    return mart.sort_values("n_compounds", ascending=False).reset_index(drop=True)


# Procesa un dataset completo: limpia, transforma y guarda el resultado final.
def ejecutar_pipeline_compounds(ruta_entrada=DATASET_ENTRADA, ruta_salida=DATASET_SALIDA):
    asegurar_directorios_salida()

    df_raw = cargar_dataset_compounds(ruta_entrada)
    guardar_parquet(df_raw, BRONZE_PARQUET)

    df_limpio = pipeline_limpieza_compounds(ruta_entrada)

    columnas_numericas, columnas_categoricas = obtener_columnas_por_tipo(df_limpio)

    preprocessor = crear_preprocesador(
        columnas_numericas,
        columnas_categoricas
    )

    X_transformado = preprocessor.fit_transform(df_limpio)

    guardar_dataset_limpio(df_limpio, ruta_salida)
    guardar_parquet(df_limpio, SILVER_PARQUET)

    dim_target_pathway = crear_dim_target_pathway(df_limpio)
    fact_compounds = crear_fact_compounds(df_limpio, dim_target_pathway)
    mart_compounds_by_pathway = crear_mart_compounds_by_pathway(
        fact_compounds,
        dim_target_pathway
    )

    guardar_parquet(dim_target_pathway, GOLD_DIM_PATHWAY)
    guardar_parquet(fact_compounds, GOLD_FACT_COMPOUNDS)
    guardar_parquet(mart_compounds_by_pathway, GOLD_MART_PATHWAY)

    print("Pipeline ejecutado correctamente.")
    print("Dataset de entrada:", ruta_entrada)
    print("Dataset limpio guardado en:", ruta_salida)
    print("Bronze parquet:", BRONZE_PARQUET)
    print("Silver parquet:", SILVER_PARQUET)
    print("Gold dim target pathway:", GOLD_DIM_PATHWAY)
    print("Gold fact compounds:", GOLD_FACT_COMPOUNDS)
    print("Gold mart compounds by pathway:", GOLD_MART_PATHWAY)
    print("Dimension del dataset limpio:", df_limpio.shape)
    print("Dimension de matriz transformada:", X_transformado.shape)
    print("Dimension del mart gold:", mart_compounds_by_pathway.shape)
    print()


# Ejecución principal
if __name__ == "__main__":
    ejecutar_pipeline_compounds()
