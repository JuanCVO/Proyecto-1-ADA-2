# AyudaOptima — Frontend de gestión de escenarios

Interfaz web para registrar y validar escenarios de distribución de ayudas humanitarias.

El diseño usa una barra lateral flotante, búsqueda de centros, zonas y rutas, filtros por categoría y una barra inferior para ejecutar el modelo, consultar resultados y guardar. Los formularios de edición se abren desde la navegación o desde las filas del escenario. Las estrellas solo destacan elementos en la vista; no alteran las prioridades del modelo.

El fondo se incluye localmente en `public/landscape.jpg`: [fotografía de Ansgar Scheffold en Unsplash](https://unsplash.com/photos/D61_1ALwLQI). El botón de imagen de la barra lateral permite alternar con un fondo liso.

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

El adaptador HTTP está en `src/services/api.js`. Por defecto usa `http://localhost:8000` y envía el escenario mediante `POST /scenarios/optimize`. Consulta el [contrato de integración](docs/CONTRATO_INTEGRACION.md) y las [instrucciones de inicio del backend](../README.md).

Se puede configurar la URL con un archivo `.env` basado en `.env.example`, por ejemplo:

```env
VITE_API_URL=http://localhost:8000
```

El backend ejecuta el solver y devuelve los resultados. El botón **Enviar a optimización** abre la vista **Resultados**, con indicadores, gráficas de cobertura y tablas de entregas, inventario, envíos y rutas.

## Decisiones de integración

La unidad de carga, las capacidades, los costos y el uso de los pesos de prioridad están definidos en el [informe de optimización](../ayudas_humanitarias_backend/docs/INFORME_PARTE_OPTIMIZACION.md). La persistencia compartida queda pendiente de definición.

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
