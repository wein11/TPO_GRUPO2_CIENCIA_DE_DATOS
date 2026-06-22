-- Falla si la validez de línea queda por debajo del umbral definido (99.5%).
SELECT porcentaje_linea_valida
FROM {{ ref('data_quality_metrics') }}
WHERE porcentaje_linea_valida < 99.5
