{{ config(materialized='external', location='data/mart/dim_fecha.parquet') }}

-- Dimensión temporal: una fila por cada fecha presente en el dataset.
-- Incluye atributos jerárquicos para slicing en el dashboard.

SELECT DISTINCT
    fecha                                                           AS fecha_id,
    YEAR(fecha)                                                     AS anio,
    MONTH(fecha)                                                    AS mes,
    DAY(fecha)                                                      AS dia,
    DAYOFWEEK(fecha)                                                AS dia_semana_num,
    CASE DAYOFWEEK(fecha)
        WHEN 1 THEN 'Domingo'
        WHEN 2 THEN 'Lunes'
        WHEN 3 THEN 'Martes'
        WHEN 4 THEN 'Miércoles'
        WHEN 5 THEN 'Jueves'
        WHEN 6 THEN 'Viernes'
        WHEN 7 THEN 'Sábado'
    END                                                             AS dia_semana_nombre,
    CASE WHEN DAYOFWEEK(fecha) IN (1, 7) THEN 'Fin de semana'
         ELSE 'Día hábil'
    END                                                             AS tipo_dia,
    CASE MONTH(fecha)
        WHEN 1  THEN 'Enero'    WHEN 2  THEN 'Febrero'
        WHEN 3  THEN 'Marzo'    WHEN 4  THEN 'Abril'
        WHEN 5  THEN 'Mayo'     WHEN 6  THEN 'Junio'
        WHEN 7  THEN 'Julio'    WHEN 8  THEN 'Agosto'
        WHEN 9  THEN 'Septiembre' WHEN 10 THEN 'Octubre'
        WHEN 11 THEN 'Noviembre' WHEN 12 THEN 'Diciembre'
    END                                                             AS mes_nombre,
    CEIL(MONTH(fecha) / 3.0)                                        AS trimestre
FROM {{ ref('stg_subte') }}
ORDER BY fecha_id
