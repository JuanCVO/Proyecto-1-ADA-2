Entorno: Python 3.12.10, SciPy 1.15.3 (HiGHS), Windows 11 (AMD64). Tiempos: mediana de 5 ejecuciones.

### Tamaño de las instancias y del modelo

| Instancia | Centros (activos) | Zonas | Ayudas | Rutas (utilizables) | Variables (enteras) | Restricciones cobertura / costo |
|---|---:|---:|---:|---:|---:|---:|
| Reducida (B&B) | 1 (1) | 2 | 1 | 2 (2) | 4 (4) | 6 / 7 |
| Pequeña | 2 (2) | 4 | 3 | 8 (7) | 33 (22) | 27 / 28 |
| Mediana | 5 (4) | 10 | 5 | 26 (21) | 155 (124) | 100 / 101 |
| Grande | 10 (9) | 25 | 7 | 122 (100) | 875 (750) | 350 / 351 |

### Resultados de la optimización

| Instancia | Estado | Tiempo solver (s) cobertura + costo | Tiempo total (s) | $F^*$ | Cobertura global | Cobertura en carga | Demanda no satisfecha (carga) | Costo | Rutas usadas | Nodos HiGHS |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Reducida (B&B) | Optimal | 0,001 + 0,001 | 0,002 | 0,416667 | 37,50 % | 37,50 % | 10,00 kg | 6 COP | 2 | 1 / 0 |
| Pequeña | Optimal | 0,001 + 0,001 | 0,002 | 0,741475 | 61,81 % | 55,78 % | 222,00 UCE | 324 000 COP | 5 | 1 / 1 |
| Mediana | Optimal | 0,015 + 0,006 | 0,023 | 0,820287 | 70,71 % | 59,89 % | 591,15 kg | 90 000 COP | 14 | 1 / 1 |
| Grande | Optimal | 0,104 + 0,039 | 0,150 | 0,840567 | 75,19 % | 59,13 % | 2 987,32 kg | 360 000 COP | 45 | 1 / 1 |

### Demanda no satisfecha por tipo de ayuda

**Reducida (B&B)**

| Ayuda | Demanda | Entregado | No satisfecha | Cobertura |
|---|---:|---:|---:|---:|
| Kit | 8,00 | 3,00 | 5,00 | 37,50 % |

**Pequeña**

| Ayuda | Demanda | Entregado | No satisfecha | Cobertura |
|---|---:|---:|---:|---:|
| Agua | 325,00 | 165,00 | 160,00 | 50,77 % |
| Kit de mercado | 107,00 | 60,00 | 47,00 | 56,07 % |
| Kit de aseo | 70,00 | 55,00 | 15,00 | 78,57 % |

**Mediana**

| Ayuda | Demanda | Entregado | No satisfecha | Cobertura |
|---|---:|---:|---:|---:|
| Agua | 617,00 | 226,85 | 390,15 | 36,77 % |
| Kit de mercado | 93,00 | 63,00 | 30,00 | 67,74 % |
| Kit de aseo | 96,00 | 78,00 | 18,00 | 81,25 % |
| Kit de descanso | 65,00 | 56,00 | 9,00 | 86,15 % |
| Kit para primera infancia | 49,00 | 40,00 | 9,00 | 81,63 % |

**Grande**

| Ayuda | Demanda | Entregado | No satisfecha | Cobertura |
|---|---:|---:|---:|---:|
| Agua | 3 242,00 | 1 042,18 | 2 199,82 | 32,15 % |
| Kit de mercado | 354,00 | 249,00 | 105,00 | 70,34 % |
| Kit de aseo | 427,00 | 400,00 | 27,00 | 93,68 % |
| Kit de cocina | 172,00 | 110,00 | 62,00 | 63,95 % |
| Kit de descanso | 267,00 | 240,00 | 27,00 | 89,89 % |
| Kit para primera infancia | 142,00 | 142,00 | 0,00 | 100,00 % |
| Botiquín básico | 131,00 | 100,00 | 31,00 | 76,34 % |

### Relajación lineal frente al modelo entero

| Instancia | $F$ relajación | $F^*$ entero | Brecha relativa | Tiempo LP (s) | Tiempo MILP (s) |
|---|---:|---:|---:|---:|---:|
| Reducida (B&B) | 0,479167 | 0,416667 | 13,0435 % | 0,001 | 0,001 |
| Pequeña | 0,741475 | 0,741475 | 0,0000 % | 0,002 | 0,002 |
| Mediana | 0,820287 | 0,820287 | 0,0000 % | 0,004 | 0,021 |
| Grande | 0,840570 | 0,840567 | 0,0003 % | 0,018 | 0,145 |

### Serie de escalamiento (semilla 2026, límite de 120 s por etapa)

| Centros × zonas × ayudas | Variables (enteras) | Restricciones | No ceros | Tiempo LP (s) | Brecha 0.0: estado | tiempo (s) | nodos | Brecha 0.0001: estado | tiempo (s) | nodos |
|---|---:|---:|---:|---:|---|---:|---:|---|---:|---:|
| 5 × 12 × 5 | 180 (144) | 110 | 552 | 0,005 | Optimal | 0,126 | 1 / 1 | Optimal | 0,121 | 1 / 1 |
| 10 × 25 × 7 | 868 (744) | 348 | 2969 | 0,025 | Optimal | 0,480 | 1 / 1 | Optimal | 0,478 | 1 / 1 |
| 15 × 50 × 8 | 2976 (2604) | 850 | 10753 | 0,136 | Optimal | 4,105 | 1 / 1 | Optimal | 3,718 | 1 / 1 |
| 20 × 100 × 8 | 7128 (6237) | 1764 | 26200 | 0,829 | Optimal | 36,046 | 2163 / 2655 | Optimal | 27,540 | 2162 / 1 |
| 30 × 200 × 8 | 20448 (17892) | 4219 | 77159 | 1,938 | Optimal | 90,449 | 1 / 5389 | Optimal | 93,573 | 1 / 1 |
