{{ config(materialized='external', location='data/mart/fact_pasajeros.parquet') }}

-- Tabla de hechos: total de pasajeros por día, línea y estación.
-- Grain: una fila por (fecha, linea, estacion).
--
-- Esta es la tabla central del modelo estrella para el dashboard.
-- Agrega a nivel diario (no por franja horaria) para hacer el
-- dashboard más liviano y legible a nivel gerencial.
--
-- Join con las dimensiones para verificar integridad referencial.

WITH pasajeros_diarios AS (
    SELECT
        fecha           AS fecha_id,
        linea           AS linea_id,
        linea || '|' || estacion AS estacion_id,
        SUM(cantidad_pasajeros)  AS total_pasajeros,
        COUNT(*)                 AS registros_fuente
    FROM {{ ref('stg_subte') }}
    GROUP BY fecha, linea, estacion
)

SELECT
    p.fecha_id,
    p.linea_id,
    p.estacion_id,
    -- Atributos de fecha desnormalizados (evitan JOIN en herramientas BI simples)
    d.anio,
    d.mes,
    d.mes_nombre,
    d.trimestre,
    d.dia_semana_nombre,
    d.tipo_dia,
    -- Atributos de línea desnormalizados
    l.codigo_linea,
    -- Atributos de estación desnormalizados
    e.estacion_nombre,
    -- Métricas
    p.total_pasajeros,
    p.registros_fuente
FROM pasajeros_diarios p
INNER JOIN {{ ref('dim_fecha') }}   d ON d.fecha_id  = p.fecha_id
INNER JOIN {{ ref('dim_linea') }}   l ON l.linea_id  = p.linea_id
INNER JOIN {{ ref('dim_estacion') }} e ON e.estacion_id = p.estacion_id
