# Aporte al informe técnico: frontend, gestión de datos e instancia pequeña

## 1. Descripción del problema

El proyecto aborda la distribución de ayudas humanitarias desde varios centros de almacenamiento hacia distintas zonas afectadas por una emergencia. Cada centro dispone de inventarios limitados y una capacidad máxima de despacho. Cada zona presenta una población afectada, una prioridad y una demanda específica para cada tipo de ayuda. La conexión entre centros y zonas se representa mediante rutas que pueden estar disponibles o bloqueadas, con costos y capacidades de transporte.

La dificultad principal consiste en decidir qué cantidades enviar desde cada centro hacia cada zona cuando los recursos y las capacidades operativas pueden ser insuficientes para satisfacer toda la demanda. Por ello, el sistema debe facilitar el registro de escenarios y entregar al módulo de optimización información estructurada, consistente y validada.

## 2. Supuestos de entrada y gestión

La instancia de demostración se ejecutó con los siguientes supuestos.

1. Cada centro, zona, tipo de ayuda, prioridad y ruta posee un identificador único.
2. Las cantidades de inventario y demanda se expresan en la unidad definida para cada tipo de ayuda.
3. Los valores de inventario, demanda, población, costos y capacidades no pueden ser negativos.
4. Una ruta bloqueada no puede ser utilizada por el modelo de optimización.
5. La prioridad se representa mediante un peso numérico positivo que pondera el aporte de cada zona a la función objetivo de cobertura.
6. Los tipos de ayuda pueden ser fraccionables o indivisibles. Los indivisibles requieren variables enteras en el modelo.
7. La capacidad de despacho de cada centro y la capacidad de cada ruta se expresan en una unidad de carga común. La instancia pequeña usa unidades de carga equivalente (UCE), con un factor de 1 UCE por cada litro o kit registrado. El costo de cada ruta es proporcional a la carga, en COP por UCE.
8. El frontend realiza validaciones de formato y consistencia básica. El backend valida nuevamente los datos antes de construir el modelo.

## 3. Arquitectura del software

El sistema usa una arquitectura por capas.

- **Presentación (frontend):** interfaz React para crear, editar, consultar y cargar la información del escenario. La vista Resultados muestra indicadores, gráficas de cobertura y tablas de distribución.
- **Validación de entrada:** reglas de consistencia para identificadores, referencias entre entidades, cantidades y campos obligatorios.
- **Comunicación (API):** el frontend envía el escenario serializado en JSON a `POST /scenarios/optimize` y recibe los resultados del backend.
- **Lógica de negocio y optimización (backend):** módulo Python que construye el modelo matemático, ejecuta el solver e interpreta la solución.
- **Persistencia:** el navegador guarda el escenario localmente mediante `localStorage`. Los archivos JSON permiten importar y exportar escenarios.

El frontend prepara los datos, detecta errores de entrada y presenta los resultados. El backend construye y resuelve el modelo matemático.

## 4. Tecnologías utilizadas

- React y React DOM 18.3.1 para construir y renderizar los componentes.
- Vite 6.4.6 para el desarrollo y la compilación del frontend.
- JavaScript y CSS para la interacción, la validación y el diseño adaptable.
- JSON para la importación, la exportación y el intercambio de escenarios.
- Python 3.10.11 y FastAPI 0.162.5 para la API, con HiGHS a través de SciPy 1.15.3 para la optimización.

## 5. Instancia pequeña de prueba

Se preparó una instancia ilustrativa con dos centros de almacenamiento, cuatro zonas afectadas y tres tipos de ayuda. Esta configuración se encuentra dentro de los rangos definidos para la instancia pequeña en el enunciado.

### 5.1 Centros

| Centro | Agua (litros) | Mercado (kits) | Aseo (kits) | Capacidad de despacho |
|---|---:|---:|---:|---:|
| Centro Norte | 100 | 35 | 25 | 150 |
| Centro Sur | 80 | 25 | 30 | 130 |

### 5.2 Zonas y prioridades

| Zona | Población | Prioridad | Agua | Mercado | Aseo |
|---|---:|---|---:|---:|---:|
| Zona A - Ribera | 420 | Crítica (4) | 120 | 45 | 25 |
| Zona B - Centro poblado | 310 | Alta (3) | 90 | 30 | 20 |
| Zona C - Vereda | 180 | Media (2) | 70 | 20 | 15 |
| Zona D - Periferia | 95 | Baja (1) | 45 | 12 | 10 |

### 5.3 Rutas

La instancia contiene ocho conexiones entre centros y zonas. Siete se encuentran disponibles y una está bloqueada. Cada ruta tiene un costo y una capacidad máxima, registrados en el escenario de ejemplo incluido en el frontend.

### 5.4 Validación de la instancia

La aplicación verifica que los identificadores sean únicos, que las rutas hagan referencia a centros y zonas existentes, que las prioridades asignadas estén definidas y que las cantidades y costos no sean negativos. También verifica la estructura de los inventarios y las demandas con respecto a los tipos de ayuda registrados.

### 5.5 Verificación de datos y balance preliminar

Se ejecutó la función de validación del frontend sobre el escenario de ejemplo. El resultado fue **cero errores estructurales**: los identificadores son únicos, las referencias entre centros, zonas, prioridades y rutas existen, y las cantidades cumplen las reglas básicas de entrada.

También se calculó el balance entre inventario de centros activos y demanda total por tipo de ayuda:

| Tipo de ayuda | Inventario activo | Demanda total | Déficit preliminar |
|---|---:|---:|---:|
| Agua (litros) | 180 | 325 | 145 |
| Kit de mercado (kits) | 60 | 107 | 47 |
| Kit de aseo (kits) | 55 | 70 | 15 |

Este balance confirma que la instancia representa un caso de recursos insuficientes, como contempla el enunciado. Es un cálculo agregado de entrada; no representa una asignación óptima ni considera las capacidades de centros y rutas.

### 5.6 Resultados de optimización

Se ejecutó la instancia pequeña con los datos originales. El solver reportó un óptimo en ambas etapas y el backend verificó la solución. El tiempo indicado corresponde a la suma de las llamadas al solver en esa ejecución.

| Indicador | Resultado |
|---|---|
| Variables | 33 en total, 22 enteras |
| Restricciones | 27 en la etapa de cobertura y 28 en la etapa de costo |
| Tiempo de solución | 0,027 s |
| Valor del objetivo ponderado | 0,741475 |
| Cobertura global | 61,81 % |
| Costo total de transporte | 324 000 COP |
| Rutas utilizadas | R1, R2, R5, R6 y R7 |

| Tipo de ayuda | Demandado | Entregado | Demanda pendiente | Cobertura |
|---|---:|---:|---:|---:|
| Agua (litros) | 325 | 165 | 160 | 50,77 % |
| Kit de mercado (kits) | 107 | 60 | 47 | 56,07 % |
| Kit de aseo (kits) | 70 | 55 | 15 | 78,57 % |

| Zona | Cobertura | Agua pendiente (litros) | Mercado pendiente (kits) | Aseo pendiente (kits) |
|---|---:|---:|---:|---:|
| Zona A - Ribera | 91,67 % | 30 | 0 | 0 |
| Zona B - Centro poblado | 77,78 % | 15 | 15 | 0 |
| Zona C - Vereda | 22,22 % | 70 | 20 | 5 |
| Zona D - Periferia | 0 % | 45 | 12 | 10 |

Los dos centros agotaron su capacidad de despacho. Quedaron 10 litros de agua en el Centro Norte y 5 en el Centro Sur. Ambos despacharon todos sus kits. Por ello, el faltante de agua superó en 15 litros el déficit preliminar calculado a partir del inventario.

## 6. Responsabilidad del frontend

El módulo desarrollado permite crear y administrar centros, inventarios, tipos de ayuda, zonas, demandas, prioridades y rutas. Incluye importación y exportación JSON, persistencia local en el navegador, validaciones de consistencia, una instancia pequeña y un balance preliminar de oferta y demanda por tipo de ayuda. La vista Resultados presenta el estado del solver, las coberturas, el costo, los envíos, la demanda atendida y pendiente, las rutas utilizadas y el inventario restante. La ejecución del solver y la verificación matemática de sus resultados corresponden al módulo de optimización del equipo.
