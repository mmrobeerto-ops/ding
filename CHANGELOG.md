# Historial de cambios

## 0.3.1
- Nuevo parámetro `limite_estados` en `resolver()` para acotar la programación dinámica del nudo; permite respuestas rápidas con tiempo controlado (lo usa el servicio web).
- `benchmarks/comprobar.py`: verificación de eficacia en un solo comando (contra programación dinámica exacta, contra OR-Tools/CP-SAT/HiGHS y con tus propios datos).

## 0.3.0
**Nuevo nombre:** el proyecto se llamaba `razonador`; ahora es **Ding** (`pip install ding`, `from ding import resolver`).

**Corrección importante**
- La v0.2 podía declarar "óptimo demostrado" con una solución 1 unidad por debajo del óptimo cuando los valores eran grandes (≥ 10⁷): el techo se redondeaba con una tolerancia fija demasiado pequeña. Ahora la tolerancia es proporcional al tamaño de los números (`techo_entero`). Se detectó al comparar contra HiGHS (2 de 84 instancias).

**Nuevas piezas ("variables olvidadas")**
- Vía rápida completamente en Rust (voraz, cotas, cortes de Ding y búsqueda estoica): los problemas fáciles bajan de ~0.3 s a ~0.03 s con 2,000 objetos.
- Máximo común divisor de pesos y valores: reduce la capacidad útil y endurece las cotas.
- Programación dinámica en el nudo con estados no dominados (peso, valor) y poda con la cota de cardinalidad.
- Filtro de escalas: resuelve al instante mochilas de suma exacta con bandas binarias separadas (p. ej., instancias de Todd/Chvátal).
- Verificación final: si la mejor solución ya toca el techo, se declara demostrada.

**Pruebas**
- Comparación contra OR-Tools (B&B), CP-SAT y HiGHS en 7 clases estándar de Pisinger.
- Verificación contra programación dinámica exacta: 170 resoluciones, 0 errores.

## 0.2.0
- Núcleo de búsqueda en Rust (PyO3 + maturin), motor en Python como respaldo.

## 0.1.0
- Primera versión: dialéctica, Frecuencia M, ajuste fino, cota de cardinalidad, cortes de Ding y búsqueda estoica.
