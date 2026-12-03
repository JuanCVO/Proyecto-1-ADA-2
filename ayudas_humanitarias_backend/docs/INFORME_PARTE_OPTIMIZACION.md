# Modelamiento matemático y optimización

La distribución se formula como un problema lineal entero mixto (MILP). Las ayudas fraccionables, como el agua, se pueden enviar en cantidades reales no negativas. Los kits deben enviarse en cantidades enteras no negativas. El modelo admite escenarios con escasez y determina cuánta demanda queda pendiente en cada zona y para cada ayuda.

## Conjuntos, parámetros y variables

| Símbolo | Interpretación |
|---|---|
| $I$, $J$, $K$ | Conjuntos de centros activos, zonas afectadas y tipos de ayuda, con índices $i$, $j$, $k$, respectivamente. |
| $K_E \subseteq K$ | Ayudas indivisibles. |
| $R \subseteq I \times J$ | Rutas registradas y disponibles desde centros activos. Cada ruta $r$ tiene origen $i(r)$ y destino $j(r)$. $R_i$ y $R^j$ son las rutas que salen de $i$ y llegan a $j$. |
| $s_{ik}$, $d_{jk}$ | Inventario inicial y demanda, en la unidad propia de la ayuda $k$. Las cantidades omitidas valen cero. |
| $b_i$, $a_r$ | Capacidades máximas de despacho del centro y transporte de la ruta, en unidades de carga. |
| $\ell_k>0$ | Carga que consume una unidad de la ayuda $k$. |
| $c_r \ge 0$ | Costo de transportar una unidad de carga por la ruta $r$. |
| $w_j>0$ | Peso de la prioridad asignada a la zona $j$. |
| $m_{ik}$, $B$ | Reserva mínima por centro y ayuda, y presupuesto global de transporte. |
| $x_{rk}$ | Cantidad de ayuda $k$ enviada por la ruta $r$. |
| $u_{jk}$ | Cantidad de ayuda $k$ que queda pendiente en la zona $j$. |

Las variables $x_{rk}$ y $u_{jk}$ pertenecen a $\mathbb{Z}_{\ge 0}$ para $k \in K_E$ y a $\mathbb{R}_{\ge 0}$ para las demás ayudas. La cantidad recibida se calcula como $\sum_{r \in R^j}x_{rk}$. La población y las observaciones describen la zona. La demanda por tipo de ayuda cuantifica su necesidad en el modelo.

El factor $\ell_k$ permite que litros y kits compartan una capacidad. En la instancia mediana las capacidades se expresan en kg y se asignan pesos de referencia por unidad. Los escenarios existentes sin factores usan unidades de carga equivalente (UCE) y $\ell_k=1$ por defecto. Esta convención conserva los valores originales y supone que cada unidad registrada consume una UCE.

## Objetivos y prioridades

Sea $D_k=\sum_{j\in J}w_j d_{jk}$ la demanda ponderada de la ayuda $k$ y $K_+=\{k \in K : D_k>0\}$. La primera etapa maximiza

$$
F(x) = \frac{1}{|K_+|}\sum_{k\in K_+}
\frac{\sum_{j\in J}w_j \sum_{r\in R^j}x_{rk}}{D_k}.
$$

La normalización da el mismo peso máximo a cada tipo de ayuda y evita que la escala de una unidad, como los litros, domine la función objetivo. Dentro de cada tipo, una unidad entregada en una zona con el doble de peso aporta el doble al objetivo. Como los pesos son finitos, el modelo puede atender zonas de menor prioridad cuando esa combinación mejora el valor total. Si el escenario carece de demanda positiva, el objetivo vale cero.

La segunda etapa conserva el óptimo $F^*$ mediante $F(x) \ge F^*$ y minimiza el costo

$$
C(x)=\sum_{r\in R} \sum_{k\in K} c_r \ell_k x_{rk}.
$$

Resolver en dos etapas da precedencia a la cobertura. Los costos distinguen asignaciones con igual cobertura óptima. Cuando el escenario tiene presupuesto, este limita las asignaciones factibles desde la primera etapa.

La **cobertura global reportada** es el promedio de las fracciones atendidas por tipo de ayuda. La cobertura por tipo divide el total entregado entre el total demandado de esa ayuda. La cobertura por zona promedia las fracciones atendidas de los tipos que solicita esa zona. Se omiten los cocientes con denominador cero y se reporta un valor nulo cuando no existe demanda sobre la cual calcular el indicador.

## Condiciones obligatorias del enunciado

| N.º | Condición | Representación |
|---:|---|---|
| 1 | Inventario disponible | $\sum_{r\in R_i}x_{rk} \le s_{ik}$ para cada $i,k$. |
| 2 | Capacidad de despacho | $\sum_{r\in R_i}\sum_{k\in K}\ell_k x_{rk} \le b_i$ para cada $i$. |
| 3 | Capacidad de la ruta | $\sum_{k\in K}\ell_k x_{rk} \le a_r$ para cada $r\in R$. |
| 4 | Rutas bloqueadas | $R$ excluye las rutas bloqueadas, las conexiones inexistentes y las rutas que parten de centros inactivos. Su envío es cero por construcción. |
| 5 | Límite de atención | $\sum_{r\in R^j}x_{rk}+u_{jk}=d_{jk}$, con $u_{jk}\ge 0$, para cada $j,k$. |
| 6 | Demanda parcialmente insatisfecha | El mismo balance permite un faltante $u_{jk}>0$. Si la zona no recibe la ayuda, $u_{jk}=d_{jk}$. |
| 7 | Prioridad de zona | El peso $w_j$ en la función $F(x)$ aumenta el aporte marginal de la atención en la zona. |
| 8 | Envíos no negativos | $x_{rk}\ge 0$ por el dominio. |
| 9 | Indivisibilidad | $x_{rk},u_{jk}\in\mathbb{Z}_{\ge0}$ cuando $k\in K_E$. |
| 10 | Varios tipos de ayuda | El índice $k$ distingue inventarios, flujos y faltantes. Los tipos comparten las capacidades de despacho y transporte mediante $\ell_k$. |

## Restricciones adicionales

- **Presupuesto total de transporte.** Se impone $C(x)\le B$ cuando el escenario declara un presupuesto. Esto permite calcular una propuesta ejecutable bajo un límite de gasto, incluso si existe inventario y capacidad para cubrir más demanda.
- **Reserva mínima.** Se impone $\sum_{r\in R_i}x_{rk}\le s_{ik}-m_{ik}$ cuando la reserva es positiva. Una parte del inventario queda disponible para una respuesta posterior. La validación exige $0\le m_{ik}\le s_{ik}$ y verifica la integridad de la reserva para ayudas indivisibles.

El presupuesto es opcional y las reservas omitidas valen cero. Con estos dominios, los envíos en cero y los faltantes iguales a la demanda constituyen una solución factible para cualquier escenario válido. Un reporte de infactibilidad, por tanto, amerita revisar los datos efectivos o la ejecución.

## Solver y comprobación de resultados

Se utilizó **HiGHS mediante `scipy.optimize.milp`**, con SciPy 1.15.3 y Python 3.10.11 en Windows. La interfaz admite variables continuas y enteras, restricciones lineales dispersas y estados de terminación para cada etapa. Se configuraron por defecto 30 segundos por etapa y una brecha relativa solicitada de cero. La etapa de costos requiere un óptimo confirmado en la etapa de cobertura. Si se agota el tiempo y existe una solución verificada, se reporta como factible. [Documentación de SciPy 1.15.3](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.optimize.milp.html)

El módulo valida el JSON y construye la matriz a partir de las entidades presentes. Tras resolver, recalcula desde los envíos las cargas, los costos, las entregas y el inventario restante. Verifica disponibilidad de rutas, actividad de centros, integridad, no negatividad, inventario, reserva, presupuesto, capacidades y balance entre entrega, faltante y demanda. Las comprobaciones numéricas usan tolerancias absoluta de $10^{-7}$ y relativa de $10^{-9}$, con tolerancia absoluta para la integridad.

## Instancia mediana

La instancia tiene **5 centros, 10 zonas, 5 tipos de ayuda y 26 rutas registradas**. Los centros activos son cuatro. Dos rutas están bloqueadas aunque tienen capacidad positiva y tres salen del centro inactivo. Las 21 rutas utilizables generan 105 variables de envío. Se añaden 50 variables de demanda pendiente, para un total de **155 variables**, de las cuales **124 son enteras**.

Con ambas restricciones adicionales, la primera etapa genera 20 filas de inventario, 4 de despacho, 21 de capacidad de ruta, 50 de balance de demanda, 4 de reserva y 1 de presupuesto. Son **100 restricciones** en la primera etapa y **101** en la segunda. Se cuentan las filas del modelo antes del preprocesamiento del solver. Los dominios se aplican como cotas e indicadores de integridad.

| Restricciones adicionales activas | Filas cobertura/costo | Tiempo total (s) | $F^*$ | Cobertura global | Costo (COP) |
|---|---:|---:|---:|---:|---:|
| Ninguna | 95 / 96 | 0,089 | 0,889039 | 80,86 % | 111 590 |
| Presupuesto | 96 / 97 | 0,030 | 0,827253 | 72,75 % | 90 000 |
| Reserva | 99 / 100 | 0,096 | 0,872576 | 77,16 % | 108 210 |
| Presupuesto y reserva | 100 / 101 | 0,075 | 0,820287 | 70,71 % | 90 000 |

Las dos etapas reportaron estado óptimo en las cuatro variantes. Los tiempos corresponden a una ejecución e incluyen únicamente las llamadas al solver. Con las dos restricciones se utilizaron 14 rutas. Se agotó el presupuesto y quedaron exactamente 7 kits de aseo en Oriente y 5 kits de primera infancia en Occidente, correspondientes a sus reservas. Ribera, Puente y Buenavista quedaron cubiertas al 100 %, mientras que El Refugio y Mirador quedaron sin entregas. El objetivo ponderado permite esta concentración cuando los recursos son insuficientes.

| Ayuda | Inventario activo | Demanda | Entregado | Demanda pendiente | Cobertura |
|---|---:|---:|---:|---:|---:|
| Agua (litros) | 499 | 617 | 226,85 | 390,15 | 36,77 % |
| Kit de mercado | 78 | 93 | 63 | 30 | 67,74 % |
| Kit de aseo | 85 | 96 | 78 | 18 | 81,25 % |
| Kit de descanso | 61 | 65 | 56 | 9 | 86,15 % |
| Kit para primera infancia | 45 | 49 | 40 | 9 | 81,63 % |

La comparación muestra el costo de reservar inventario y el efecto del límite presupuestal sobre la cobertura. El tiempo de solución depende tanto de los dominios enteros como de la estructura de inventarios, rutas y restricciones. Los tiempos de esta instancia y sus variantes describen el caso mediano. La comparación de tamaños requiere incorporar las mediciones del resto de las instancias.
