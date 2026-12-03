# Contrato de integración frontend y backend

## Solicitud

`POST /scenarios/optimize` recibe el objeto escenario con `Content-Type: application/json`. El formato conserva las listas `aidTypes`, `priorities`, `centers`, `zones` y `routes` del frontend. Las cantidades de inventario o demanda omitidas para un tipo de ayuda se interpretan como cero. Las rutas, prioridades y cantidades deben referenciar entidades existentes.

| Campo opcional | Significado |
|---|---|
| `loadUnit` | Unidad común de carga de todo el escenario. Por defecto se usan unidades de carga equivalente (`UCE`). |
| `aidTypes[].loadPerUnit` | Carga de una unidad de la ayuda. En UCE, el valor por defecto es 1. Si se declara otra unidad de carga, cada tipo debe traer su factor. |
| `transportBudget` | Costo máximo total en la moneda del escenario. Se puede omitir o enviar como `null` para operar sin presupuesto. El valor cero aplica el límite de cero. |
| `centers[].reserve` | Objeto de reservas por identificador de ayuda, en la unidad de cada ayuda y hasta el inventario disponible. Las reservas omitidas valen cero. |

`dispatchCapacity` y `capacity` se expresan en la unidad común. `cost` es el costo proporcional por unidad de carga transportada. Por ejemplo, tres kits de 4 kg enviados por una ruta de 100 COP/kg consumen 12 kg de capacidad y cuestan 1 200 COP. Los factores, el presupuesto y las reservas se pueden definir en un archivo JSON e importar desde la interfaz.

## Respuesta

| Campo | Significado |
|---|---|
| `status`, `coverage_status`, `cost_status` | Estado general y por etapa. `Optimal` confirma el óptimo, `Feasible` indica una solución verificada con óptimo pendiente. Una etapa omitida tiene estado nulo. |
| `verified` | Indica que las cantidades devueltas pasaron la comprobación de factibilidad. Cuando es falso, se reportan los estados y las métricas del modelo. |
| `objective_value` | Cobertura ponderada por prioridad, de 0 a 1. |
| `global_coverage`, `coverage_by_zone`, `coverage_by_aid` | Fracciones de cobertura, de 0 a 1. `null` indica que no existe demanda sobre la cual calcular la cobertura. |
| `shipments` | Envíos positivos con `center_id`, `zone_id`, `aid_id`, `quantity` y `route_id`. |
| `receipts`, `unmet_demand` | Cantidad recibida y demanda por zona y ayuda, y lista de faltantes positivos. |
| `routes_used`, `transport_cost` | Carga y costo por ruta utilizada, y costo total. |
| `remaining_inventory` | Cantidad restante por centro y ayuda, incluidos los centros inactivos. |
| `model` | Número total de variables, variables enteras, restricciones por etapa y tiempo de ejecución del solver. También incluye el tiempo de cada etapa (`coverage_time_seconds`, `cost_time_seconds`), la brecha relativa solicitada (`mip_rel_gap`) y los nodos de Branch and Bound que exploró HiGHS en cada etapa (`coverage_mip_nodes`, `cost_mip_nodes`). |

Los datos inválidos generan una respuesta HTTP 422 en la que `detail` es la lista de errores de Pydantic, con su ubicación (`loc`) y tipo (`type`). Las reglas del escenario, como una referencia inexistente o una reserva mayor que el inventario, aparecen con tipo `value_error` y un mensaje que describe la regla incumplida. El frontend traduce ambos casos a mensajes en español con el nombre del centro, la zona o la ruta afectada. Si la solución del solver no supera la verificación posterior, la API responde HTTP 500 con el motivo en `detail`.

`GET /health` responde `{"status": "ok"}` y sirve para comprobar que el backend está en ejecución. En desarrollo local, la API permite solicitudes de la interfaz en `localhost` o `127.0.0.1`.
