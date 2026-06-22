-- Falla si la validez de pasajeros queda por debajo del umbral definido (99.9%).
SELECT porcentaje_pasajeros_validos
FROM {{ ref('data_quality_metrics') }}
WHERE porcentaje_pasajeros_validos < 99.9
