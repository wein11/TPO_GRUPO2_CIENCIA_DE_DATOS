"""Genera data/subte_consolidado.parquet desde los CSV en seeds/."""

import csv
import os
import re
from pathlib import Path
from typing import Optional

import duckdb
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PATH = PROJECT_ROOT / "data" / "subte_consolidado.parquet"
PARTS_DIR = PROJECT_ROOT / "data" / "raw_parts"

# Columnas destino (clave: nombre canónico en el CSV -> nombre estándar).
COLUMN_TARGETS = {
    "FECHA": "fecha",
    "DESDE": "hora",
    "LINEA": "linea",
    "MOLINETE": "molinete",
    "ESTACION": "estacion",
    "PAXTOTAL": "cantidad_pasajeros",
    "TOTAL": "cantidad_pasajeros",
}

FINAL_QUERY = """
SELECT
    fecha,
    CAST(hora AS VARCHAR) AS hora,
    CASE
        WHEN UPPER(linea) IN ('A', 'LINEAA', 'LINEA_A') THEN 'Línea A'
        WHEN UPPER(linea) IN ('B', 'LINEAB', 'LINEA_B') THEN 'Línea B'
        WHEN UPPER(linea) IN ('C', 'LINEAC', 'LINEA_C') THEN 'Línea C'
        WHEN UPPER(linea) IN ('D', 'LINEAD', 'LINEA_D') THEN 'Línea D'
        WHEN UPPER(linea) IN ('E', 'LINEAE', 'LINEA_E') THEN 'Línea E'
        WHEN UPPER(linea) IN ('H', 'LINEAH', 'LINEA_H') THEN 'Línea H'
        ELSE UPPER(linea)
    END AS linea,
    estacion,
    molinete,
    cantidad_pasajeros
FROM read_parquet('data/raw_parts/*.parquet', union_by_name=true)
WHERE fecha IS NOT NULL
"""


def normalize_frame(frame: pd.DataFrame) -> pd.DataFrame:
    rename_map = {
        "FECHA": "fecha",
        "DESDE": "hora",
        "desde": "hora",
        "LINEA": "linea",
        "ESTACION": "estacion",
        "MOLINETE": "molinete",
        "TOTAL": "cantidad_pasajeros",
        "total": "cantidad_pasajeros",
        "pax_TOTAL": "cantidad_pasajeros",
    }
    frame = frame.rename(columns=rename_map)
    frame = frame[["fecha", "hora", "linea", "estacion", "molinete", "cantidad_pasajeros"]]
    frame["fecha"] = pd.to_datetime(frame["fecha"], errors="coerce", dayfirst=True)
    frame["hora"] = frame["hora"].astype(str)
    return frame


def read_csvs(paths: list[Path], sep: str = ",") -> pd.DataFrame:
    frames = [
        pd.read_csv(path, sep=sep, low_memory=False, encoding="latin-1")
        for path in paths
    ]
    return normalize_frame(pd.concat(frames, ignore_index=True))


def _canon(name: str) -> str:
    """Normaliza un nombre de columna: solo A-Z y 0-9 en mayúsculas.

    Limpia BOM mal codificado, comillas y espacios (p.ej. 'ϻ\"FECHA' -> 'FECHA').
    """
    return re.sub(r"[^A-Z0-9]", "", str(name).upper())


def read_2022_2024_file(path: Path) -> Optional[pd.DataFrame]:
    """Lee un CSV mensual 2022-2024 seleccionando columnas por nombre.

    Maneja: separador ';', BOM, líneas envueltas en comillas, columnas vacías
    al final y archivos con columnas extra al inicio (HORA;DIA;TIPO_DIA;...).
    """
    frame = pd.read_csv(
        path,
        sep=";",
        dtype=str,
        encoding="latin-1",
        quoting=csv.QUOTE_NONE,
        on_bad_lines="skip",
        low_memory=False,
    )
    frame.columns = [_canon(col) for col in frame.columns]
    for col in frame.columns:
        frame[col] = frame[col].str.strip().str.strip('"')

    keep = {src: dst for src, dst in COLUMN_TARGETS.items() if src in frame.columns}
    if "FECHA" not in keep:
        return None

    out = frame[list(keep)].rename(columns=keep)
    out = out.loc[:, ~out.columns.duplicated()]
    out["fecha"] = pd.to_datetime(out["fecha"], errors="coerce", dayfirst=True)
    out["hora"] = out["hora"].astype(str)
    out["cantidad_pasajeros"] = pd.to_numeric(
        out["cantidad_pasajeros"], errors="coerce"
    )
    return out[["fecha", "hora", "linea", "estacion", "molinete", "cantidad_pasajeros"]]


def build_2022_2024_part(target: Path) -> None:
    files = sorted(
        list((PROJECT_ROOT / "seeds" / "molinetes-2022").glob("*.csv"))
        + list((PROJECT_ROOT / "seeds" / "molinetes-2023").glob("*.csv"))
        + list((PROJECT_ROOT / "seeds" / "molinetes-2024").glob("*.csv"))
    )
    frames = []
    total = 0
    for path in files:
        part = read_2022_2024_file(path)
        if part is None or part.empty:
            print(f"  AVISO: {path.name} sin columna FECHA reconocible, se omite")
            continue
        frames.append(part)
        total += len(part)
    combined = pd.concat(frames, ignore_index=True)
    combined.to_parquet(target, index=False)
    print(f"Parte 2022_2024 exportada con pandas ({total:,} filas)")


def export_with_duckdb(query: str, target: Path) -> None:
    con = duckdb.connect()
    try:
        con.sql(query).write_parquet(str(target))
    finally:
        con.close()


def build_parts() -> None:
    PARTS_DIR.mkdir(parents=True, exist_ok=True)

    part_jobs: list[tuple[str, str, str | None]] = [
        (
            "2015",
            "duckdb",
            "SELECT CAST(fecha AS DATE) AS fecha, CAST(desde AS VARCHAR) AS hora, "
            "linea, estacion, molinete, "
            "total AS cantidad_pasajeros FROM read_csv_auto('seeds/molinetes-2015.csv')",
        ),
        ("2016", "pandas", "seeds/molinetes_2016.csv"),
        ("2017", "pandas", "seeds/molinetes_2017.csv"),
        (
            "2018_2019",
            "pandas",
            "seeds/molinetes-subte-18.csv|seeds/datahistorica122019.csv",
        ),
        ("2020", "pandas", "seeds/historico2.csv"),
        ("2021", "pandas", "seeds/historico_2021.csv;;"),
        ("2022_2024", "custom", None),
    ]

    for name, engine, source in part_jobs:
        target = PARTS_DIR / f"{name}.parquet"
        if target.exists():
            print(f"Parte {name} ya existe, se reutiliza")
            continue

        if engine == "custom":
            build_2022_2024_part(target)
            continue

        if engine == "duckdb":
            export_with_duckdb(source, target)
            print(f"Parte {name} exportada con DuckDB")
            continue

        if ";" in source:
            csv_path, sep = source.split(";", 1)
            frame = read_csvs([PROJECT_ROOT / csv_path], sep=sep)
        elif "|" in source:
            paths = [PROJECT_ROOT / item for item in source.split("|")]
            frame = read_csvs(paths)
        else:
            frame = read_csvs([PROJECT_ROOT / source])

        frame.to_parquet(target, index=False)
        print(f"Parte {name} exportada con pandas ({len(frame):,} filas)")


def main() -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    original_cwd = Path.cwd()
    os.chdir(PROJECT_ROOT)

    try:
        build_parts()
        con = duckdb.connect()
        con.sql(FINAL_QUERY).write_parquet(str(OUTPUT_PATH))
        row_count = con.sql(
            f"SELECT COUNT(*) FROM read_parquet('{OUTPUT_PATH.as_posix()}')"
        ).fetchone()[0]
        con.close()
    finally:
        os.chdir(original_cwd)

    size_mb = OUTPUT_PATH.stat().st_size / (1024 * 1024)
    print(f"Parquet generado: {OUTPUT_PATH}")
    print(f"Filas: {row_count:,}")
    print(f"Tamaño: {size_mb:.1f} MB")


if __name__ == "__main__":
    main()
