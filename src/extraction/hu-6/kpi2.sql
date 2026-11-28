CREATE VIEW kpi2 AS
SELECT
    `record_id`,
    CASE
        WHEN `num_tablas` IS NULL OR `num_tablas` = 0 THEN `num_palabras4.4`
        ELSE `num_palabras4.4` / `num_tablas`
    END AS palabras_por_tabla
FROM medicamentos_hu5;
