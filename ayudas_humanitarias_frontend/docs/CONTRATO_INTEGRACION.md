# Contrato de integración frontend-backend (propuesta)

## Solicitud
`POST /scenarios/optimize`
`Content-Type: application/json`

El frontend envía un objeto escenario con los campos descritos en `README.md`.

## Ejemplo de respuesta sugerida
```json
{
  "status": "Optimal",
  "objective_value": 123456,
  "global_coverage": 0.78,
  "coverage_by_zone": [
    {"zone_id": "Z1", "coverage": 0.9}
  ],
  "coverage_by_aid": [
    {"aid_id": "A1", "coverage": 0.75}
  ],
  "shipments": [
    {
      "center_id": "C1",
      "zone_id": "Z1",
      "aid_id": "A1",
      "quantity": 20,
      "route_id": "R1"
    }
  ],
  "unmet_demand": [],
  "transport_cost": 250000,
  "remaining_inventory": []
}
```

Los nombres son una propuesta y deben confirmarse entre los integrantes antes de programar la integración definitiva.

## Acuerdos que el equipo debe cerrar
- Unidad de capacidad de cada ruta.
- Si los costos se cobran por unidad enviada o por viaje/ruta.
- Si la capacidad de despacho del centro es global o por tipo de ayuda.
- Si el inventario se persiste en SQLite u otro mecanismo.
- Nombre y formato definitivo del endpoint.
- Estructura exacta de la respuesta del solver.
- Política CORS y URL de despliegue.
