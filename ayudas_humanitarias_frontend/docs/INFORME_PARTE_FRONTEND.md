# Aporte al informe técnico: frontend, gestión de datos e instancia pequeña

> Borrador base. Completar con los nombres y versiones exactas de las tecnologías finalmente adoptadas y con resultados medidos al ejecutar el solver.

## 1. Descripción del problema

El proyecto aborda la distribución de ayudas humanitarias desde varios centros de almacenamiento hacia distintas zonas afectadas por una emergencia. Cada centro dispone de inventarios limitados y una capacidad máxima de despacho. Cada zona presenta una población afectada, una prioridad y una demanda específica para cada tipo de ayuda. La conexión entre centros y zonas se representa mediante rutas que pueden estar disponibles o bloqueadas, con costos y capacidades de transporte.

La dificultad principal consiste en decidir qué cantidades enviar desde cada centro hacia cada zona cuando los recursos y las capacidades operativas pueden ser insuficientes para satisfacer toda la demanda. Por ello, el sistema debe facilitar el registro de escenarios y entregar al módulo de optimización información estructurada, consistente y validada.

## 2. Supuestos de entrada y gestión

Para la instancia de demostración se adoptan los siguientes supuestos, sujetos a aprobación del equipo:

1. Cada centro, zona, tipo de ayuda, prioridad y ruta posee un identificador único.
2. Las cantidades de inventario y demanda se expresan en la unidad definida para cada tipo de ayuda.
3. Los valores de inventario, demanda, población, costos y capacidades no pueden ser negativos.
4. Una ruta bloqueada no puede ser utilizada por el modelo de optimización.
5. La prioridad se representa mediante un peso numérico positivo; el significado matemático final de esos pesos debe documentarse en el apartado del modelo.
6. Los tipos de ayuda pueden ser fraccionables o indivisibles. Los indivisibles requieren variables enteras en el modelo.
7. La capacidad de cada ruta debe interpretarse con una unidad común acordada por el equipo. No debe sumarse directamente agua en litros con kits sin una conversión o definición de capacidad coherente.
8. El frontend realiza validaciones de formato y consistencia básica; el backend debe validar nuevamente los datos antes de construir el modelo.

## 3. Arquitectura del software

Se propone una arquitectura por capas:

- **Presentación (frontend):** interfaz React para crear, editar, consultar y cargar la información del escenario.
- **Validación de entrada:** reglas de consistencia para identificadores, referencias entre entidades, cantidades y campos obligatorios.
- **Comunicación (API):** servicio HTTP que envía el escenario serializado en JSON al backend.
- **Lógica de negocio y optimización (backend):** módulo Python que construye el modelo matemático, ejecuta el solver e interpreta la solución.
- **Persistencia:** SQLite como alternativa ligera para guardar escenarios, si el equipo decide implementar almacenamiento persistente.

El frontend no construye ni resuelve las ecuaciones de optimización. Su responsabilidad es preparar los datos, detectar errores de entrada y presentar la información de forma comprensible.

## 4. Tecnologías propuestas

- React: construcción de componentes y vistas reutilizables.
- Vite: servidor de desarrollo y proceso de compilación del frontend.
- JavaScript: lógica de interacción, transformación y validación de datos.
- CSS: estilos adaptables a diferentes tamaños de pantalla.
- JSON: formato de importación, exportación e intercambio de escenarios.
- Python con FastAPI: API de integración propuesta para el backend.
- SQLite: alternativa propuesta de persistencia local.

Las tecnologías deben actualizarse en este apartado si el equipo acuerda otras herramientas.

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

La instancia contiene ocho conexiones entre centros y zonas. Siete se encuentran disponibles y una está bloqueada. Cada ruta tiene un costo y una capacidad máxima, registrados en el archivo JSON de ejemplo.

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

### 5.6 Resultados de optimización pendientes

Los siguientes valores solo se podrán completar después de que el backend construya el modelo y ejecute el solver:

| Indicador | Resultado |
|---|---|
| Número de variables | Pendiente de ejecución del solver |
| Número de restricciones | Pendiente de ejecución del solver |
| Tiempo de solución | Pendiente de ejecución del solver |
| Valor de función objetivo | Pendiente de ejecución del solver |
| Cobertura global y por zona | Pendiente de ejecución del solver |
| Demanda no satisfecha por zona y ayuda | Pendiente de ejecución del solver |
| Rutas utilizadas e inventario restante | Pendiente de ejecución del solver |

No se reportan resultados numéricos de optimización sin una ejecución verificable del modelo.

## 6. Responsabilidad del frontend

El módulo desarrollado permite crear y administrar centros, inventarios, tipos de ayuda, zonas, demandas, prioridades y rutas. Incluye importación y exportación JSON, persistencia local en el navegador, validaciones de consistencia, una instancia pequeña y un balance preliminar de oferta y demanda por tipo de ayuda. El adaptador HTTP queda preparado con una ruta provisional que deberá ajustarse al contrato definitivo del backend. La ejecución del solver y la interpretación matemática de sus resultados corresponden al módulo de optimización del equipo.
