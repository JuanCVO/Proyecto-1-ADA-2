# Aporte al informe técnico: resultados experimentales, análisis computacional y Branch and Bound

Esta parte del informe documenta cómo se midió el desempeño del sistema, presenta los resultados de las instancias pequeña, mediana y grande, analiza el comportamiento computacional del modelo y desarrolla a mano el árbol de Branch and Bound de una instancia reducida. Las ecuaciones del modelo están en el [informe de optimización](INFORME_PARTE_OPTIMIZACION.md). Aquí se usa la misma notación: $x_{rk}$ es la cantidad de la ayuda $k$ enviada por la ruta $r$, $u_{jk}$ es la demanda pendiente de la zona $j$ y $F(x)$ es la cobertura ponderada que maximiza la primera etapa.

## 1. Procedimiento experimental

### 1.1 Entorno

Todas las mediciones se hicieron en el mismo equipo: Windows 11 Pro (AMD64, procesador AMD Family 25), Python 3.12.10, SciPy 1.15.3 y el solver HiGHS que SciPy incluye (`scipy.optimize.milp`). No se ejecutaron otros procesos pesados durante las corridas.

### 1.2 Instancias

| Instancia | Archivo | Origen |
|---|---|---|
| Reducida | `reducida_branch_and_bound.json` | Construida a mano para el análisis de la sección 5 |
| Pequeña | `pequena.json` | Escenario de ejemplo del frontend (unidades UCE, $\ell_k = 1$) |
| Mediana | `mediana.json` | Instancia del informe de optimización (capacidades en kg) |
| Grande | `grande.json` | Generada con `generador.py` (sección 2) |

Además, se generó una **serie de escalamiento** de 5 instancias, de 5 × 12 × 5 hasta 30 × 200 × 8 (centros × zonas × ayudas), todas con la semilla 2026. La serie no reemplaza a la instancia grande: sirve para ver cómo crecen el modelo y el tiempo de solución cuando la instancia supera el tamaño exigido.

### 1.3 Medidas registradas

| Medida | Definición |
|---|---|
| Variables / enteras | Columnas del modelo; las enteras corresponden a las ayudas indivisibles. |
| Restricciones | Filas de la etapa de cobertura. La etapa de costo agrega la fila $F(x) \ge F^*$. |
| Tiempo solver | Tiempo de `milp` en la etapa de cobertura + tiempo en la etapa de costo. |
| Tiempo total | Validación, construcción del modelo, ambas etapas, interpretación y verificación de la solución. |
| $F^*$ | Valor óptimo de la cobertura ponderada normalizada. |
| Cobertura global | Promedio, sobre los tipos de ayuda con demanda, de (cantidad entregada / demanda). Es el indicador que muestra la interfaz. |
| Cobertura en carga | $1 - \sum_k \ell_k \cdot \text{faltante}_k \,/\, \sum_k \ell_k \cdot \text{demanda}_k$. Pondera cada ayuda por su peso, así que el agua pesa más que en la cobertura global. |
| Demanda no satisfecha | $\sum_{j,k} \ell_k u_{jk}$, en la unidad de carga del escenario (kg o UCE). |
| Nodos HiGHS | Nodos de Branch and Bound reportados por el solver (`mip_node_count`) en cada etapa. |

Los tiempos son la **mediana de 5 ejecuciones**, para reducir el efecto de la caché y de otros procesos del sistema. En la serie de escalamiento cada configuración se ejecutó una vez, con un límite de 120 s por etapa, porque las instancias mayores tardan más de un minuto.

Los resultados completos están en [`resultados/benchmark.md`](../resultados/benchmark.md) y [`resultados/benchmark.json`](../resultados/benchmark.json). Se reproducen con:

~~~powershell
.\.venv\Scripts\python.exe -m ayudas_humanitarias_backend.benchmark --repeats 5 --scaling --json ayudas_humanitarias_backend/resultados/benchmark.json > ayudas_humanitarias_backend/resultados/benchmark.md
~~~

## 2. Instancia grande

### 2.1 Construcción

El enunciado pide al menos 8 centros, 20 zonas y 6 tipos de ayuda. Escribir a mano una instancia de ese tamaño es propenso a errores, así que se construyó el generador [`generador.py`](../generador.py). Recibe el tamaño y una semilla, y produce siempre el mismo escenario para la misma semilla. La instancia grande se generó con:

~~~powershell
.\.venv\Scripts\python.exe -m ayudas_humanitarias_backend.generador 10 25 7 --seed 2031 --budget 360000 --name "Instancia grande - Emergencia nacional" --output ayudas_humanitarias_backend/escenarios/grande.json
~~~

El generador aplica estas reglas para que el escenario sea realista y no trivial:

- Las ayudas salen de un catálogo con peso por unidad: agua (litros, divisible, 1 kg), kit de mercado (4 kg), kit de aseo (2 kg), kit de cocina (3 kg), kit de descanso (3 kg), kit para primera infancia (2 kg) y botiquín básico (1,5 kg). Todas menos el agua son indivisibles.
- La demanda de cada zona es proporcional a su población. Algunas zonas no piden ciertas ayudas (12 % de probabilidad por par zona–ayuda, excepto agua).
- La oferta total de cada ayuda queda aproximadamente entre el 48 % y el 116 % de su demanda, de modo que unas ayudas escasean y otras sobran.
- Cada zona tiene rutas desde al menos dos centros, el 10 % de las rutas está bloqueado, un centro está inactivo y dos centros tienen reservas mínimas.
- La capacidad de despacho de cada centro es menor que la carga de su inventario, y la capacidad de cada ruta es menor que la carga que pide su zona.

### 2.2 Descripción

| Elemento | Valor |
|---|---|
| Centros | 10 (C4 inactivo; sus 10 rutas no se usan) |
| Zonas | 25: 5 de prioridad crítica (P1, peso 4), 9 alta (P2, peso 3), 6 media (P3, peso 2) y 5 baja (P4, peso 1) |
| Población atendida | 16 496 personas |
| Tipos de ayuda | 7 (6 indivisibles) |
| Rutas | 122 registradas, 12 bloqueadas, 100 utilizables |
| Reservas | C1: 3 kits de primera infancia; C5: 2 kits de primera infancia |
| Capacidad de despacho de los centros activos | 4 728 kg |
| Carga del inventario de los centros activos | 5 419 kg |
| Carga de la demanda | 7 309,5 kg |
| Pares zona–ayuda sin demanda | 16 de 175 |
| Presupuesto de transporte | 360 000 COP |

| Ayuda | Inventario en centros activos | Demanda | Inventario / demanda |
|---|---:|---:|---:|
| Agua (L) | 1 973 | 3 242 | 0,61 |
| Kit de mercado | 249 | 354 | 0,70 |
| Kit de aseo | 470 | 427 | 1,10 |
| Kit de cocina | 110 | 172 | 0,64 |
| Kit de descanso | 240 | 267 | 0,90 |
| Kit para primera infancia | 155 | 142 | 1,09 |
| Botiquín básico | 100 | 131 | 0,76 |

La escasez es de tres tipos a la vez: falta inventario de cinco ayudas, la capacidad de despacho (4 728 kg) es menor que el inventario disponible (5 419 kg) y ambos son menores que la demanda (7 309,5 kg). Además, el presupuesto limita las rutas que se pueden pagar. Ninguna de estas restricciones domina por sí sola, y por eso la solución no es evidente.

### 2.3 Tamaño del modelo

Con $|R_u| = 100$ rutas utilizables, $|J| = 25$ zonas, $|K| = 7$ ayudas y $|I_a| = 9$ centros activos:

- Variables: $|R_u||K| + |J||K| = 700 + 175 = 875$, de las cuales $(100 + 25) \cdot 6 = 750$ son enteras.
- Restricciones de la etapa de cobertura: $63$ de inventario $+ 2$ de reserva $+ 9$ de despacho $+ 100$ de ruta $+ 175$ de balance $+ 1$ de presupuesto $= 350$. La etapa de costo agrega $F(x) \ge F^*$ y llega a 351.

## 3. Resultados experimentales

### 3.1 Tamaño de las instancias

| Instancia | Centros (activos) | Zonas | Ayudas | Rutas (utilizables) | Variables (enteras) | Restricciones cobertura / costo |
|---|---:|---:|---:|---:|---:|---:|
| Reducida | 1 (1) | 2 | 1 | 2 (2) | 4 (4) | 6 / 7 |
| Pequeña | 2 (2) | 4 | 3 | 8 (7) | 33 (22) | 27 / 28 |
| Mediana | 5 (4) | 10 | 5 | 26 (21) | 155 (124) | 100 / 101 |
| Grande | 10 (9) | 25 | 7 | 122 (100) | 875 (750) | 350 / 351 |

### 3.2 Resultados de la optimización

| Instancia | Estado | Tiempo solver (s) cobertura + costo | Tiempo total (s) | $F^*$ | Cobertura global | Cobertura en carga | Demanda no satisfecha | Costo | Rutas usadas | Nodos HiGHS |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Reducida | Optimal | 0,001 + 0,001 | 0,002 | 0,416667 | 37,50 % | 37,50 % | 10,00 kg | 6 COP | 2 | 1 / 0 |
| Pequeña | Optimal | 0,001 + 0,001 | 0,002 | 0,741475 | 61,81 % | 55,78 % | 222,00 UCE | 324 000 COP | 5 | 1 / 1 |
| Mediana | Optimal | 0,015 + 0,006 | 0,023 | 0,820287 | 70,71 % | 59,89 % | 591,15 kg | 90 000 COP | 14 | 1 / 1 |
| Grande | Optimal | 0,104 + 0,039 | 0,150 | 0,840567 | 75,19 % | 59,13 % | 2 987,32 kg | 360 000 COP | 45 | 1 / 1 |

Las cuatro instancias terminan en `Optimal` en ambas etapas y todas las soluciones pasan la verificación posterior del backend (inventario, reservas, despacho, rutas, demanda y presupuesto). Incluso la instancia grande se resuelve en 0,15 s, muy por debajo del límite de 30 s por etapa que usa la API.

En todas las instancias la cobertura en carga es menor que la cobertura global. La razón es que el agua es la ayuda más pesada en total y también la menos cubierta (tabla 3.3). La cobertura global trata igual a todas las ayudas, mientras que la cobertura en carga refleja cuántos kilogramos de necesidad quedaron sin atender.

### 3.3 Demanda atendida y no atendida por tipo de ayuda (instancia grande)

| Ayuda | Demanda | Entregado | No satisfecha | Cobertura |
|---|---:|---:|---:|---:|
| Agua (L) | 3 242 | 1 042,18 | 2 199,82 | 32,15 % |
| Kit de mercado | 354 | 249 | 105 | 70,34 % |
| Kit de aseo | 427 | 400 | 27 | 93,68 % |
| Kit de cocina | 172 | 110 | 62 | 63,95 % |
| Kit de descanso | 267 | 240 | 27 | 89,89 % |
| Kit para primera infancia | 142 | 142 | 0 | 100,00 % |
| Botiquín básico | 131 | 100 | 31 | 76,34 % |

Quedan 51 pares zona–ayuda con demanda pendiente. Las tablas equivalentes de las instancias pequeña y mediana están en `resultados/benchmark.md`.

### 3.4 Análisis de la instancia grande

**Prioridades.** La cobertura promedio de las zonas baja con la prioridad: 97,39 % en P1, 87,82 % en P2, 62,78 % en P3 y 37,25 % en P4. La zona crítica peor atendida recibe el 93,9 % de lo que pide, mientras que la zona de prioridad baja peor atendida recibe el 14,3 %. El peso $w_j$ cumple su función: cuando los recursos no alcanzan, se sacrifican primero las zonas de menor prioridad.

**Uso de los recursos.** Los centros C5, C6, C8 y C9 usan el 100 % de su capacidad de despacho, C1 el 98,7 %, C7 el 93,7 % y C2 el 90,4 %. C3 (62,8 %) y C10 (82,1 %) no se agotan porque el presupuesto, no el despacho, limita las rutas que salen de ellos. Nueve rutas quedan saturadas. Al final sobran 930,8 L de agua, 70 kits de aseo y 13 kits de primera infancia. Los kits de aseo y primera infancia sobran porque su inventario supera la demanda; el agua sobra por otra razón, que se explica más abajo.

**Efecto del presupuesto.** Para medirlo, se resolvió la misma instancia sin presupuesto:

| Indicador | Con presupuesto (360 000 COP) | Sin presupuesto |
|---|---:|---:|
| $F^*$ | 0,840567 | 0,865014 |
| Cobertura global | 75,19 % | 77,64 % |
| Costo de transporte | 360 000 COP | 413 817,5 COP |
| Rutas usadas | 45 | 51 |
| Cobertura promedio P1 / P2 / P3 / P4 | 97,39 / 87,82 / 62,78 / 37,25 % | 100 / 92,03 / 63,74 / 38,75 % |
| Cobertura del agua | 32,15 % | 43 % |

Sin presupuesto el modelo gasta 413 817,5 COP y todos los centros despachan al 100 %. El presupuesto de 360 000 COP (un 13 % menos) es una restricción activa: el modelo lo agota exactamente y pierde 0,024447 puntos de $F$ (2,8 %). Las zonas críticas son las que más ganan cuando se levanta el presupuesto (de 97,39 % a 100 %), lo que confirma que el modelo usa el dinero disponible primero en ellas.

**Agua con baja cobertura y con inventario sobrante.** El agua tiene la cobertura más baja (32,15 %) aunque quedan 930,8 L en bodega. Esto no es un error del solver; es una consecuencia de la función objetivo. $F(x)$ normaliza la entrega de cada ayuda por su demanda ponderada $D_k$. Como la demanda de agua es muy grande, cada kilogramo de agua aumenta $F$ menos que un kilogramo de kits. Por ejemplo, un kilogramo de agua aporta del orden de $1/3242$ de la cobertura del agua, mientras que un kilogramo de kits de mercado aporta del orden de $1/(4 \cdot 354) = 1/1416$ de la suya. Como todas las ayudas comparten la capacidad en kg de despacho y de rutas, el modelo prefiere llenar esa capacidad con kits. Si el equipo quiere que el agua tenga prioridad por ser esencial, el modelo necesitaría un peso por tipo de ayuda o una cobertura mínima por ayuda. Esto se dejó como observación para el modelamiento y no se cambió la formulación.

### 3.5 Relajación lineal frente al modelo entero

| Instancia | $F$ relajación | $F^*$ entero | Brecha relativa | Tiempo LP (s) | Tiempo MILP (s) |
|---|---:|---:|---:|---:|---:|
| Reducida | 0,479167 | 0,416667 | 13,0435 % | 0,001 | 0,001 |
| Pequeña | 0,741475 | 0,741475 | 0,0000 % | 0,002 | 0,002 |
| Mediana | 0,820287 | 0,820287 | 0,0000 % | 0,004 | 0,021 |
| Grande | 0,840570 | 0,840567 | 0,0003 % | 0,018 | 0,145 |

En las instancias realistas la relajación lineal casi coincide con el óptimo entero. La brecha grande de la instancia reducida se debe a que fue construida para tener una capacidad fraccionaria (4,5 kg para kits de 2 kg) y pocas variables, así que redondear cuesta mucho en proporción. La sección 4.3 explica por qué la brecha es tan pequeña en las demás.

### 3.6 Serie de escalamiento

Semilla 2026, límite de 120 s por etapa. Los tiempos son del solver (cobertura + costo).

| Centros × zonas × ayudas | Variables (enteras) | Restricciones | No ceros | Tiempo LP (s) | Brecha 0: tiempo (s) | Nodos | Brecha $10^{-4}$: tiempo (s) | Nodos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 5 × 12 × 5 | 180 (144) | 110 | 552 | 0,005 | 0,126 (0,106 + 0,021) | 1 / 1 | 0,121 | 1 / 1 |
| 10 × 25 × 7 | 868 (744) | 348 | 2 969 | 0,025 | 0,480 (0,416 + 0,064) | 1 / 1 | 0,478 | 1 / 1 |
| 15 × 50 × 8 | 2 976 (2 604) | 850 | 10 753 | 0,136 | 4,105 (1,126 + 2,979) | 1 / 1 | 3,718 | 1 / 1 |
| 20 × 100 × 8 | 7 128 (6 237) | 1 764 | 26 200 | 0,829 | 36,046 (8,396 + 27,650) | 2 163 / 2 655 | 27,540 | 2 162 / 1 |
| 30 × 200 × 8 | 20 448 (17 892) | 4 219 | 77 159 | 1,938 | 90,449 (4,302 + 86,147) | 1 / 5 389 | 93,573 | 1 / 1 |

Todas las corridas terminaron en `Optimal`. Con brecha $10^{-4}$ el resultado cambia muy poco: en 20 × 100 × 8, $F^*$ pasa de 0,8905537 a 0,8905215 y el costo de 1 251 492,5 a 1 251 200,6 COP; en 30 × 200 × 8, $F^*$ pasa de 0,8332836 a 0,8332071 y el costo de 2 086 435 a 2 083 650 COP. El costo baja porque, con brecha, la primera etapa puede quedarse en una $F$ ligeramente menor y eso relaja la restricción $F(x) \ge F^*$ de la segunda. En una prueba previa, las instancias de 40 × 300 y 50 × 400 solo alcanzaron una solución `Feasible` (sin optimalidad demostrada) dentro de los 120 s.

## 4. Análisis del comportamiento computacional

### 4.1 Crecimiento del modelo

El tamaño del modelo depende de las rutas utilizables, no del número de pares centro–zona posibles:

$$
n_{\text{var}} = |R_u|\,|K| + |J|\,|K|, \qquad
n_{\text{res}} = |I_a|\,|K| + |\text{reservas}| + |I_a| + |R_u| + |J|\,|K| + [\text{presupuesto}].
$$

Si cada zona tiene en promedio $\rho$ centros conectados, $|R_u| \approx \rho |J|$ y el modelo crece como $O(\rho\,|J|\,|K|)$, es decir, linealmente en zonas y ayudas. Las restricciones crecen más despacio que las variables porque hay una sola fila por ruta, no una por ruta y ayuda. La matriz es muy dispersa: en 30 × 200 × 8 tiene 77 159 no ceros entre $4\,219 \times 20\,448 \approx 86$ millones de posiciones (0,09 %).

### 4.2 Crecimiento del tiempo

La relajación lineal crece de forma moderada: de 0,005 s a 1,94 s cuando las variables pasan de 180 a 20 448 (×114). En esa serie el tiempo crece aproximadamente como $n^{1,3}$. Esta es una estimación empírica con cinco puntos, no un resultado asintótico.

El modelo entero crece más rápido y de forma irregular. Hasta 15 × 50 × 8 el tiempo pasa de 0,13 s a 4,1 s y HiGHS resuelve todo en la raíz (1 nodo por etapa). En 20 × 100 × 8 aparecen 2 163 y 2 655 nodos y el tiempo sube a 36 s. En 30 × 200 × 8 la etapa de cobertura vuelve a cerrarse en la raíz, pero la de costo requiere 5 389 nodos y 86 s. El número de nodos no depende solo del tamaño: depende de cuántas soluciones casi equivalentes tiene la instancia y de qué tan bien los cortes de la raíz cierran la brecha. Este es el comportamiento esperado en Branch and Bound, cuyo peor caso es exponencial en el número de variables enteras.

### 4.3 Por qué la relajación lineal es tan ajustada

Sin las capacidades en kg, las restricciones de inventario y de balance forman una estructura de flujo en una red bipartita (centros → zonas), cuya matriz es totalmente unimodular. En ese caso todos los vértices de la relajación son enteros. Los vértices fraccionarios aparecen por las restricciones de despacho, de ruta y de presupuesto, que mezclan ayudas con pesos $\ell_k$ distintos y capacidades que no son múltiplos de esos pesos. Por eso hay valores fraccionarios en la raíz (18 variables en la instancia grande, 10 en la mediana), pero la brecha con el entero es mínima: el redondeo afecta solo a unas pocas unidades frente a demandas de cientos. En la instancia mediana la cota de la raíz ya es igual a $F^*$ aunque la solución de la raíz es fraccionaria, porque existen óptimos alternativos enteros con el mismo valor.

### 4.4 Peso de cada etapa y efecto de la brecha relativa

En las instancias pequeñas la etapa de cobertura es la más costosa. A partir de 15 × 50 × 8 domina la etapa de costo (2,98 s de 4,1 s; 27,65 s de 36,05 s; 86,15 s de 90,45 s). La segunda etapa es más difícil porque la restricción $F(x) \ge F^*$ obliga a buscar, entre muchas soluciones con la misma cobertura, la más barata. Hay muchas combinaciones de rutas casi equivalentes, y demostrar cuál es la de costo mínimo exige explorar más nodos.

La opción `mip_rel_gap` permite aceptar una solución a una distancia relativa máxima del óptimo. Con $10^{-4}$, la instancia 20 × 100 × 8 pasa de 36,0 s a 27,5 s y la etapa de costo de 2 655 nodos a 1. En 30 × 200 × 8 el número de nodos también cae a 1, pero el tiempo no baja (93,6 s), porque casi todo el tiempo se va en el preprocesamiento y los cortes de la raíz, no en ramificar. La brecha ayuda cuando el problema está en el árbol, no cuando está en la raíz.

### 4.5 Branch and Bound didáctico frente a HiGHS

El módulo `branch_and_bound.py` implementa el Branch and Bound básico de la sección 5 (relajación por nodo, variable más fraccionaria, búsqueda en profundidad, poda por infactibilidad, cota e integralidad) y se ejecutó sobre las instancias del proyecto:

| Instancia | Variables fraccionarias en la raíz | Nodos | Ramificados | Podados por cota | Enteros | Profundidad | Tiempo (s) | ¿Coincide con HiGHS? |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Reducida | 4 | 5 | 2 | 1 | 1 (+1 infactible) | 2 | < 0,01 | Sí |
| Pequeña | 0 | 1 | 0 | 0 | 1 | 0 | < 0,01 | Sí |
| Mediana | 10 | 9 | 4 | 4 | 1 | 4 | 0,02 | Sí |
| Grande | 18 | 165 | 82 | 73 | 10 | 14 | 1,7 | Sí ($F = 0{,}840567$) |

HiGHS resuelve las cuatro en un solo nodo por etapa. La diferencia se debe al preprocesamiento, a los cortes y a las heurísticas primales que aplica en la raíz, como se mostró para la instancia reducida en la sección 5.8. En la instancia grande, el algoritmo didáctico encuentra 10 soluciones enteras cada vez mejores y la óptima aparece en el nodo 118. La mayoría de los nodos se podan por cota, porque las cotas de los nodos se diferencian del óptimo en la sexta cifra decimal. El árbol básico llega al mismo óptimo, pero necesita muchos más nodos para demostrarlo.

### 4.6 Límites prácticos del sistema

La API usa un límite de 30 s por etapa. Con ese límite, cualquier instancia de hasta unas 100 zonas y 20 centros se resuelve con optimalidad demostrada; en 20 × 100 × 8 la etapa más lenta tarda 27,7 s, cerca del límite. Para 30 × 200 × 8, la etapa de cobertura terminaría en 4,3 s con $F^*$ óptima, pero la de costo se detendría a los 30 s. En ese caso el backend devuelve el estado `Feasible`: la cobertura es óptima, pero el costo es el de la mejor solución encontrada, sin garantía de que sea el mínimo. Para instancias de ese tamaño conviene subir el límite de tiempo o usar una brecha relativa pequeña.

Para los escenarios del proyecto, que tienen como mucho decenas de zonas, el tiempo de solución es menor que un segundo y no condiciona el uso interactivo de la aplicación.

## 5. Análisis reducido de Branch and Bound

### 5.1 Instancia seleccionada

Se usa el escenario [`reducida_branch_and_bound.json`](../escenarios/reducida_branch_and_bound.json). Es una versión mínima del problema que conserva sus elementos esenciales: una ayuda indivisible, dos zonas con prioridades distintas, una capacidad de despacho que no alcanza para todos y una ruta con capacidad fraccionaria.

| Elemento | Datos |
|---|---|
| Centro C1 | Activo, inventario de 8 kits, capacidad de despacho de 7 kg |
| Ayuda A1 | Kit indivisible de 2 kg ($\ell = 2$) |
| Zona Z1 | Prioridad alta ($w_1 = 2$), demanda de 4 kits |
| Zona Z2 | Prioridad media ($w_2 = 1$), demanda de 4 kits |
| Ruta R1: C1 → Z1 | Disponible, capacidad 4,5 kg, costo 1 COP/kg |
| Ruta R2: C1 → Z2 | Disponible, capacidad 8 kg, costo 1 COP/kg |

Para abreviar se escribe $x_1 = x_{R1,A1}$, $x_2 = x_{R2,A1}$, $u_1 = u_{Z1,A1}$ y $u_2 = u_{Z2,A1}$. La demanda ponderada es $D = 2 \cdot 4 + 1 \cdot 4 = 12$ y solo hay un tipo de ayuda con demanda, así que $|K_+| = 1$.

### 5.2 Formulación del problema entero

$$
\begin{aligned}
\max\ & F = \frac{2x_1 + x_2}{12} \\
\text{s.a.}\ & x_1 + x_2 \le 8 && \text{(1) inventario de C1} \\
& 2x_1 + 2x_2 \le 7 && \text{(2) despacho de C1, en kg} \\
& 2x_1 \le 4{,}5 && \text{(3) capacidad de R1} \\
& 2x_2 \le 8 && \text{(4) capacidad de R2} \\
& x_1 + u_1 = 4 && \text{(5) balance de Z1} \\
& x_2 + u_2 = 4 && \text{(6) balance de Z2} \\
& x_1, x_2, u_1, u_2 \in \mathbb{Z}_{\ge 0}
\end{aligned}
$$

Son 4 variables enteras y 6 restricciones, las mismas que reporta el software para esta instancia. Las restricciones (5) y (6) fijan $u_1 = 4 - x_1$ y $u_2 = 4 - x_2$, de modo que el problema se reduce a decidir $x_1$ y $x_2$. Algunas restricciones son redundantes: (2) implica $x_1 + x_2 \le 3{,}5$, que es más fuerte que (1), y $u_2 \ge 0$ en (6) ya implica $x_2 \le 4$, igual que (4). Las restricciones activas del problema son, por tanto,

$$
x_1 \le 2{,}25, \qquad x_1 + x_2 \le 3{,}5, \qquad x_1, x_2 \ge 0 .
$$

### 5.3 Relajación lineal y su solución

La relajación lineal reemplaza $\mathbb{Z}_{\ge 0}$ por $\mathbb{R}_{\ge 0}$. Su región factible es el polígono con vértices $(0,0)$, $(2{,}25;\,0)$, $(2{,}25;\,1{,}25)$ y $(0;\,3{,}5)$. Como el óptimo de un programa lineal acotado se alcanza en un vértice, basta evaluar el numerador $2x_1 + x_2$:

| Vértice $(x_1, x_2)$ | $2x_1 + x_2$ | $F$ |
|---|---:|---:|
| $(0, 0)$ | 0 | 0 |
| $(2{,}25;\ 0)$ | 4,5 | 0,375000 |
| $(2{,}25;\ 1{,}25)$ | **5,75** | **0,479167** |
| $(0;\ 3{,}5)$ | 3,5 | 0,291667 |

La solución de la relajación es $x_1 = 2{,}25$, $x_2 = 1{,}25$, $u_1 = 1{,}75$ y $u_2 = 2{,}75$, con $F^{LP} = 5{,}75/12 = 0{,}479167$. Esta solución llena la ruta R1 (4,5 kg) y usa toda la capacidad de despacho (7 kg). El valor $0{,}479167$ es una **cota superior** del óptimo entero, porque la región entera está contenida en la región de la relajación.

![Región factible de la instancia reducida y nodos del árbol](figuras/bb_region_reducida.svg)

### 5.4 Variables fraccionarias y selección de la variable de ramificación

Las cuatro variables son fraccionarias en la raíz. Todas están a 0,25 del entero más cercano ($2{,}25$, $1{,}25$, $1{,}75$ y $2{,}75$), así que la regla de la variable más fraccionaria produce un empate. Se desempata por el coeficiente en la función objetivo y se elige $x_1$, que aporta $2/12$ por kit frente a $1/12$ de $x_2$ y 0 de las variables de faltante. Además, ramificar sobre $u_1$ o $u_2$ equivale a ramificar sobre $x_1$ o $x_2$, porque están ligadas por las ecuaciones de balance.

Se exploran los nodos en profundidad, primero la rama $\le$.

### 5.5 Construcción del árbol

**Nodo N1: $x_1 \le 2$.** La región se recorta en $x_1 = 2$. El nuevo vértice óptimo es $(2;\ 1{,}5)$, con $2x_1 + x_2 = 5{,}5$ y $F = 0{,}458333$. La variable $x_2 = 1{,}5$ sigue fraccionaria y se ramifica sobre ella.

**Nodo N2: $x_1 \ge 3$.** Es incompatible con $x_1 \le 2{,}25$, que impone la capacidad de R1. La relajación no tiene solución y el nodo se **poda por infactibilidad**.

**Nodo N3: $x_1 \le 2$, $x_2 \le 1$.** El óptimo es $(2, 1)$, con $u_1 = 2$, $u_2 = 3$ y $F = 5/12 = 0{,}416667$. Todas las variables son enteras, así que es una solución factible del problema original. Se registra como **incumbente** y el nodo se **poda por integralidad**: ninguna ramificación adicional podría mejorarlo, porque su relajación ya es entera.

**Nodo N4: $x_1 \le 2$, $x_2 \ge 2$.** De $x_1 + x_2 \le 3{,}5$ se obtiene $x_1 \le 1{,}5$. El óptimo es $(1{,}5;\ 2)$, con $2x_1 + x_2 = 5$ y $F = 0{,}416667$. Aunque $x_1$ es fraccionaria, la cota del nodo no supera la incumbente, por lo que ningún descendiente puede mejorarla. El nodo se **poda por cota**.

```mermaid
graph TD
  N0["N0 · raíz<br/>x = (2,25; 1,25)<br/>F = 0,479167<br/>Ramifica en x1"]
  N1["N1<br/>x = (2; 1,5)<br/>F = 0,458333<br/>Ramifica en x2"]
  N2["N2<br/>Infactible<br/>Poda por infactibilidad"]
  N3["N3<br/>x = (2; 1)<br/>F = 0,416667<br/>Entera: incumbente"]
  N4["N4<br/>x = (1,5; 2)<br/>F = 0,416667<br/>Poda por cota"]
  N0 -- "x1 ≤ 2" --> N1
  N0 -- "x1 ≥ 3" --> N2
  N1 -- "x2 ≤ 1" --> N3
  N1 -- "x2 ≥ 2" --> N4
```

| Nodo | Restricciones añadidas | Solución de la relajación $(x_1, x_2)$ | Cota $F$ | Decisión |
|---|---|---|---:|---|
| N0 | — | $(2{,}25;\ 1{,}25)$ | 0,479167 | Ramificar en $x_1$ |
| N1 | $x_1 \le 2$ | $(2;\ 1{,}5)$ | 0,458333 | Ramificar en $x_2$ |
| N2 | $x_1 \ge 3$ | — | — | Poda por infactibilidad |
| N3 | $x_1 \le 2,\ x_2 \le 1$ | $(2;\ 1)$ | 0,416667 | Entera: nueva incumbente |
| N4 | $x_1 \le 2,\ x_2 \ge 2$ | $(1{,}5;\ 2)$ | 0,416667 | Poda por cota |

### 5.6 Evolución de las cotas

En un problema de maximización, la incumbente es la **cota inferior** del óptimo y la mayor cota de los nodos abiertos es la **cota superior**.

| Momento | Nodos abiertos | Cota superior | Cota inferior (incumbente) | Brecha |
|---|---|---:|---:|---:|
| Tras resolver N0 | N0 | 0,479167 | — | — |
| Tras resolver N1 y N2 | N1 | 0,458333 | — | — |
| Tras resolver N3 | N4 | 0,416667 | 0,416667 | 0 % |
| Tras podar N4 | ninguno | — | 0,416667 | 0 % |

Cuando la cota superior se iguala con la incumbente, la brecha es cero y la incumbente queda demostrada como óptima. La brecha entre la relajación de la raíz y el óptimo entero es $(0{,}479167 - 0{,}416667) / 0{,}479167 = 13{,}04\,\%$.

Existe un argumento adicional para la poda de N4. Para valores enteros de $x_1$ y $x_2$, el numerador $2x_1 + x_2$ es entero, así que $F$ solo toma valores de la forma $m/12$. Como la raíz acota el numerador por 5,75, ninguna solución entera puede superar $\lfloor 5{,}75 \rfloor / 12 = 5/12$. Al encontrar N3 con $F = 5/12$ ya se sabe que es óptima, sin importar lo que contenga N4.

### 5.7 Interpretación de las podas

- **Infactibilidad (N2).** La ruta R1 admite como máximo 4,5 kg, es decir, 2,25 kits. Exigir 3 kits hacia Z1 viola esa capacidad.
- **Integralidad (N3).** La relajación devolvió envíos enteros. Ese nodo ya no necesita ramificarse y su valor pasa a ser la mejor solución conocida.
- **Cota (N4).** Enviar 2 o más kits a la zona media obliga a enviar como máximo 1,5 kits a la zona de prioridad alta. Aun con la relajación, la cobertura ponderada no supera la de N3.

La solución entera no se obtiene redondeando la relajación de forma arbitraria. Redondear hacia arriba $(2{,}25;\ 1{,}25)$ da $(3, 2)$, que viola la capacidad de R1 y la de despacho. En esta instancia el redondeo hacia abajo coincide con el óptimo, pero el árbol es el que lo demuestra.

### 5.8 Comparación con la solución del software

| Resultado | Branch and Bound manual | Software (HiGHS) |
|---|---|---|
| Estado | Óptimo demostrado | `Optimal` en ambas etapas |
| Envíos | $x_1 = 2$ kits a Z1, $x_2 = 1$ kit a Z2 | R1: 2 kits, R2: 1 kit |
| Demanda pendiente | $u_1 = 2$, $u_2 = 3$ | Z1: 2 kits, Z2: 3 kits |
| Objetivo $F^*$ | $5/12 = 0{,}416667$ | 0,416667 |
| Relajación lineal | 0,479167 en $(2{,}25;\ 1{,}25)$ | 0,479167 con `--relax` |
| Cobertura global | 3 de 8 kits = 37,5 % | 37,5 % |
| Costo de transporte | $1 \cdot 2 \cdot (2 + 1) = 6$ COP | 6 COP |
| Nodos explorados | 5 (N0 a N4) | 1 en la etapa de cobertura |

Las dos soluciones coinciden. La segunda etapa del software, que minimiza el costo manteniendo $F \ge 5/12$, no cambia la respuesta porque $(2, 1)$ es la única solución entera con ese valor: la alternativa $(1, 3)$ también tiene numerador 5, pero requiere 8 kg de despacho y el centro solo tiene 7 kg.

HiGHS resolvió la etapa de cobertura en un solo nodo. Antes de ramificar, HiGHS aplica un preprocesamiento (*presolve*) y añade cortes en la raíz. Para variables enteras, la restricción $x_1 \le 2{,}25$ se puede ajustar a $x_1 \le 2$, y $2x_1 + 2x_2 \le 7$ se puede reforzar como $x_1 + x_2 \le 3$. Con esas dos desigualdades, el óptimo de la relajación es el vértice entero $(2, 1)$ y no hace falta ramificar. El registro de HiGHS no detalla qué reducción aplicó, así que esta es una explicación consistente con el resultado, no una traza del solver. El árbol manual muestra el procedimiento básico. El solver llega a la misma solución con menos nodos porque fortalece la formulación antes de ramificar.

El módulo [`branch_and_bound.py`](../branch_and_bound.py) reconstruye este árbol automáticamente. Cada nodo resuelve la relajación con las cotas acumuladas y se aplican las mismas reglas de selección y poda. Sirve para comprobar el análisis manual y para mostrar el árbol de otra instancia durante la sustentación:

~~~powershell
.\.venv\Scripts\python.exe -m ayudas_humanitarias_backend.branch_and_bound ayudas_humanitarias_backend/escenarios/reducida_branch_and_bound.json
.\.venv\Scripts\python.exe -m ayudas_humanitarias_backend.branch_and_bound <escenario.json> --format markdown
~~~

## 6. Conclusiones

1. **El sistema resuelve con optimalidad demostrada todas las instancias del proyecto.** La instancia grande (10 centros, 25 zonas, 7 ayudas, 875 variables y 350 restricciones) se resuelve en 0,15 s, con ambas etapas en `Optimal` y la solución verificada por el backend.
2. **La prioridad de las zonas se respeta.** En la instancia grande la cobertura promedio baja de 97,39 % en las zonas críticas a 37,25 % en las de prioridad baja, y el presupuesto se gasta primero en las zonas críticas.
3. **Las restricciones activas explican la demanda no atendida.** El 40,9 % de la carga demandada queda sin atender (2 987,32 kg) por la combinación de inventario insuficiente, capacidad de despacho y presupuesto. Quitar el presupuesto sube $F^*$ de 0,840567 a 0,865014 a cambio de un 15 % más de costo.
4. **La normalización por tipo de ayuda favorece las ayudas con poca demanda total.** El agua queda con 32,15 % de cobertura aunque sobran 930,8 L. Si el agua debe tener prioridad, el modelo necesita un peso por ayuda o una cobertura mínima por ayuda.
5. **La relajación lineal es muy ajustada en instancias realistas.** La brecha entre la relajación y el entero es 0 % en la pequeña y la mediana, y 0,0003 % en la grande. La estructura de flujo del modelo hace que solo las capacidades en kg generen valores fraccionarios.
6. **El tiempo crece de forma irregular con el tamaño.** Hasta unas 3 000 variables HiGHS resuelve todo en la raíz. Desde unas 7 000 variables aparecen miles de nodos, y la etapa de costo pasa a dominar el tiempo. Con el límite de 30 s de la API, las instancias de más de unas 100 zonas pueden devolver `Feasible` en la etapa de costo.
7. **El Branch and Bound manual y el software coinciden.** En la instancia reducida, el árbol manual (5 nodos) y HiGHS obtienen la misma solución $x = (2, 1)$ con $F^* = 5/12$. El algoritmo didáctico también coincide con HiGHS en las instancias pequeña, mediana y grande, aunque necesita hasta 165 nodos donde HiGHS usa uno, gracias al preprocesamiento y a los cortes de la raíz.
