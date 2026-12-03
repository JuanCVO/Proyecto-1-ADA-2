# Proyecto-1---ADA-2

Sistema de optimización para distribuir ayudas humanitarias entre centros de almacenamiento y zonas afectadas.

## Ejecutar el optimizador en PowerShell

Desde la raíz del repositorio, con Python 3.10:

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r ayudas_humanitarias_backend/requirements.txt
.\.venv\Scripts\python.exe -m ayudas_humanitarias_backend ayudas_humanitarias_backend/escenarios/mediana.json
~~~

Para comparar el caso reducido entero y su relajación lineal:

~~~powershell
.\.venv\Scripts\python.exe -m ayudas_humanitarias_backend ayudas_humanitarias_backend/escenarios/reducida_branch_and_bound.json
.\.venv\Scripts\python.exe -m ayudas_humanitarias_backend ayudas_humanitarias_backend/escenarios/reducida_branch_and_bound.json --relax
~~~

Para ejecutar las pruebas:

~~~powershell
.\.venv\Scripts\python.exe -m unittest discover -s ayudas_humanitarias_backend/tests -v
~~~

## Usar el optimizador desde la interfaz

En una terminal, iniciar el backend desde la raíz:

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn ayudas_humanitarias_backend.api:app --port 8000
~~~

Iniciar la interfaz en otra terminal según su [README](ayudas_humanitarias_frontend/README.md). Se puede importar cualquiera de los escenarios JSON y usar el botón **Enviar a optimización**. La vista **Resultados** muestra los indicadores de cobertura, los envíos, la demanda, las rutas, el inventario y las métricas del solver. La respuesta en JSON se puede consultar desde la línea de comandos o desde la documentación de la API en `http://localhost:8000/docs`.

El [contrato de integración](ayudas_humanitarias_frontend/docs/CONTRATO_INTEGRACION.md) explica los campos disponibles. El [aporte al informe de optimización](ayudas_humanitarias_backend/docs/INFORME_PARTE_OPTIMIZACION.md) contiene las ecuaciones y los resultados de la instancia mediana.
