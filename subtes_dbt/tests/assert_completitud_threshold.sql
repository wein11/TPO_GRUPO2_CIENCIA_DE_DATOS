-- Falla si la completitud queda por debajo del umbral definido (98%).
SELECT porcentaje_completitud
FROM {{ ref('data_quality_metrics') }}
WHERE porcentaje_completitud < 98
