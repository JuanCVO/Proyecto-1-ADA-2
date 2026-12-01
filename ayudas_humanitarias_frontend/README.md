# HumanAid — Frontend de gestión de escenarios

Interfaz web para registrar y validar escenarios de distribución de ayudas humanitarias.

## Tecnologías

- React 18 y JavaScript
- Vite 6
- CSS
- JSON para importar y exportar escenarios
- Lucide React para iconografía

## Requisitos

- Node.js LTS instalado.
- npm incluido con Node.js.

## Instalación en Windows / PowerShell

Desde esta carpeta (la que contiene `package.json`):

```powershell
npm.cmd install
npm.cmd run dev
```

Abrir la URL local que indique Vite, normalmente `http://localhost:5173/`.

Para generar la versión de producción:

```powershell
npm.cmd run build
```

## Módulos incluidos

- Resumen del escenario y estado de validación.
- Centros de almacenamiento, capacidad de despacho e inventarios por tipo de ayuda.
- Tipos de ayuda configurables, unidad e indicación de indivisibilidad.
- Zonas afectadas, población, prioridad y demanda por tipo de ayuda.
- Prioridades configurables mediante pesos positivos.
- Rutas por centro-zona, costo, capacidad y estado disponible/bloqueada.
- Importación y exportación de escenarios JSON.
- Instancia pequeña de demostración (2 centros, 4 zonas, 3 tipos de ayuda).
- Balance preliminar entre inventario activo y demanda por tipo de ayuda.

## Persistencia local

El botón **Guardar** almacena el escenario en `localStorage` del navegador. La importación y exportación se realiza mediante archivos JSON. Esto no sustituye una base de datos compartida.

## Integración con backend

El adaptador HTTP está en `src/services/api.js`. Por defecto intenta usar `http://localhost:8000` y enviar el escenario mediante `POST /scenarios/optimize`. Este endpoint es provisional: debe coincidir con el contrato que implemente el backend Python.

Se puede configurar la URL con un archivo `.env` basado en `.env.example`, por ejemplo:

```env
VITE_API_URL=http://localhost:8000
```

El frontend todavía no ejecuta el solver ni presenta resultados de optimización reales. El botón de envío solo funcionará cuando exista el endpoint correspondiente y el backend esté activo.

## Decisiones pendientes de acordar con el equipo

1. Unidad de la capacidad de despacho de centros.
2. Unidad de capacidad de rutas cuando se transportan tipos de ayuda con unidades diferentes. No se deben sumar directamente litros y kits sin definir una conversión o una capacidad por tipo de ayuda.
3. Uso matemático de los pesos de prioridad en la función objetivo.
4. Estructura definitiva de la API y formato de respuesta del solver.
5. Base de datos y persistencia compartida, si se implementan.

## Estructura

```text
ayudas_humanitarias_frontend/
├── docs/
├── src/
│   ├── data/
│   ├── services/
│   ├── utils/
│   ├── App.jsx
│   ├── main.jsx
│   └── styles.css
├── index.html
├── package.json
└── README.md
```
