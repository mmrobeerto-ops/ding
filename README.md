# Ding 0.3

**El optimizador de mochila que demuestra sus respuestas.**

Optimizador del **problema de la mochila 0-1** con núcleo en Rust. Además de dar la mejor respuesta que encuentra, **demuestra cuándo es la óptima**. Si no puede demostrarlo, dice cuánto podría faltar como máximo.

```python
from ding import resolver

r = resolver(pesos=[3, 5, 10, 8], valores=[3, 10, 18, 17], capacidad=15)
print(r)            # 2 elegidos | valor 28 | peso 15 | ÓPTIMO DEMOSTRADO | 0.00 s
r.seleccion         # [1, 2]
r.demostrado        # True
r.brecha            # 0  (máximo de unidades que podría faltar)
```

## ¿Por qué "Ding"?

En el *Zhuangzi*, el cocinero Ding destaza un buey sin desafilar su cuchillo en diecinueve años: corta por los espacios entre las articulaciones y, cuando llega a un nudo difícil, se detiene y va despacio. Este algoritmo hace lo mismo: corta con demostración todo lo que es seguro y concentra el trabajo exacto solo en el "nudo" de objetos dudosos.

## Instalación

```bash
pip install ding              # cuando esté publicado en PyPI
```

Desde el código fuente:

```bash
pip install maturin
maturin develop --release     # compila el núcleo en Rust e instala la librería
pip install pytest && pytest -q
```

Necesitas Rust (https://rustup.rs). Si el núcleo no está compilado, la librería funciona igual con el motor en Python puro, que es más lento. Puedes elegir el motor con `resolver(..., motor="auto" | "rust" | "python")`.

Requiere Python 3.9+ y numpy.

## Comparación con solucionadores conocidos

Se usaron 7 clases estándar de mochilas difíciles (Pisinger, *Where are the hard knapsack problems?*, 2005), con 200 y 2,000 objetos, números de hasta 10⁴ y 10⁶, y 3 instancias de cada combinación: **84 mochilas** en total. Cada solucionador tuvo un límite de 10 segundos por mochila.

Cada celda muestra cuántas mochilas demostró como óptimas (de 6) y el tiempo promedio.

| Clase | Objetos | Ding 0.3 | OR-Tools (B&B) | CP-SAT | HiGHS |
|---|---|---|---|---|---|
| No correlacionada | 200 | 6/6 · 0.00 s | 6/6 · 0.00 s | 6/6 · 0.08 s | 6/6 · 0.04 s |
| No correlacionada | 2000 | 6/6 · 0.03 s | 6/6 · 0.02 s | 6/6 · 8.48 s | 6/6 · 1.00 s |
| Débilmente correlacionada | 200 | 6/6 · 0.00 s | 6/6 · 0.00 s | 6/6 · 0.07 s | 6/6 · 0.20 s |
| Débilmente correlacionada | 2000 | 6/6 · 0.04 s | 6/6 · 0.04 s | 6/6 · 2.83 s | 6/6 · 1.02 s |
| Fuertemente correlacionada | 200 | **6/6** · 1.73 s | 1/6 · 8.54 s | 4/6 · 4.54 s | 6/6 · 2.74 s |
| Fuertemente correlacionada | 2000 | **5/6** · 3.85 s | 0/6 · 10.00 s | 4/6 · 4.49 s | 1/6 · 8.42 s |
| Inversa fuerte | 200 | **6/6** · 0.33 s | 2/6 · 6.67 s | 2/6 · 6.82 s | 2/6 · 6.80 s |
| Inversa fuerte | 2000 | **4/6** · 8.24 s | 0/6 · 10.00 s | 0/6 · 10.00 s | 2/6 · 7.07 s |
| Casi fuerte | 200 | 6/6 · 0.06 s | 3/6 · 6.54 s | 6/6 · 0.28 s | 6/6 · 0.82 s |
| Casi fuerte | 2000 | **6/6** · 1.18 s | 0/6 · 10.00 s | 5/6 · 2.81 s | 0/6 · 10.01 s |
| Suma de subconjuntos | 200 | 6/6 · 0.02 s | 6/6 · 0.09 s | 6/6 · 0.35 s | 4/6 · 3.97 s |
| Suma de subconjuntos | 2000 | 6/6 · 0.14 s | 6/6 · 0.39 s | 6/6 · 1.34 s | 3/6 · 5.42 s |
| Pesos similares | 200 | 6/6 · 0.04 s | 4/6 · 3.33 s | 6/6 · 0.24 s | 6/6 · 0.46 s |
| Pesos similares | 2000 | **6/6** · 1.29 s | 4/6 · 6.01 s | 0/6 · 10.00 s | 4/6 · 4.56 s |

**Totales (84 mochilas):**

| | Óptimos demostrados | Mejor valor encontrado | Tiempo total |
|---|---|---|---|
| **Ding 0.3** | **81** | **84** | 102 s |
| CP-SAT | 63 | 73 | 314 s |
| HiGHS | 58 | 74 | 315 s |
| OR-Tools (B&B) | 50 | 63 | 370 s |

Las 81 demostraciones de Ding ocurrieron en menos de 10 segundos. Cuando dos solucionadores demostraron un óptimo, siempre coincidieron.

**Cómo leer esta comparación, con honestidad:**
- CP-SAT, HiGHS y OR-Tools son solucionadores *generales*: resuelven miles de tipos de problemas, y aquí se usaron con su configuración estándar. Ding está especializado en la mochila de una restricción, así que es natural que gane en su terreno.
- No se comparó contra *combo* (Martello, Pisinger y Toth, 1999), el algoritmo especializado de referencia para esta mochila, que probablemente sea más rápido en varias clases.
- Los scripts y los resultados están en `benchmarks/` para que cualquiera los repita.

## Verificación

Para comprobarlo tú mismo en tu computadora:

```bash
pip install ortools highspy          # opcional, para la comparación
python benchmarks/comprobar.py       # rápido (~2-4 min)
python benchmarks/comprobar.py --completo
python benchmarks/comprobar.py --sin-competencia --csv ejemplos/campanas.csv --capacidad 18000
```

El script compara cada respuesta contra la programación dinámica exacta, enfrenta a Ding con OR-Tools, CP-SAT y HiGHS, y puede verificar tus propios datos (columnas `peso,valor`).


- 170 resoluciones comparadas contra programación dinámica exacta, en las 7 clases y con ambos motores: **0 errores**. Cada "óptimo demostrado" coincidió con el óptimo real.
- La suite de pruebas (`pytest`) repite esa verificación, compara Rust contra Python y prueba el filtro de escalas y el máximo común divisor.

## Cómo funciona

| Pieza | Inspiración | Qué hace |
|---|---|---|
| 0. Filtro de escalas | Huella binaria de los casos difíciles | Resuelve al instante mochilas de suma exacta con bandas binarias separadas (instancias de Todd y Chvátal) |
| 1. Máximo común divisor | — | Reduce la capacidad útil y endurece las cotas |
| 2. Vía rápida en Rust | Primero lo barato | Voraz, cotas, cortes y búsqueda; resuelve los casos fáciles en milisegundos |
| 3. Dialéctica | Sócrates / Hegel | Varias visiones resuelven; donde coinciden es seguro, donde chocan se resuelve exacto |
| 3b. Frecuencia M | Resonancia / ondas | Interferencia gruesa para detectar los objetos dudosos (una de las visiones) |
| 4. Ajuste fino | — | Intercambios 1×1 y 2×2 para llenar la mochila al milímetro |
| 5. Cota "cuántos caben" | Premeditatio estoica | Techo con relajación lineal y de cardinalidad |
| 6. Cortes seguros | El cocinero Ding (Zhuangzi) | Fija con demostración los objetos que nunca conviene cambiar |
| 7. Búsqueda estoica | Epicteto | Rama y cota en el nudo |
| 8. Programación dinámica en el nudo | — | Estados no dominados (peso, valor), podados con ambas cotas |

## Límites

- No resuelve P vs NP. Hay mochilas, como las de la familia de Chvátal (1980), que vuelven exponencial a toda esta clase de métodos. El filtro de escalas desarma algunas, pero basta un disfraz (como el de Merkle-Hellman) para esconder su estructura.
- Las clases más difíciles para Ding son *inversa fuerte* y *fuerte* con muchos objetos. Cuando no demuestra el óptimo, reporta la brecha máxima.
- Por ahora resuelve solo la mochila 0-1 con una restricción. Faltan las variantes de varias restricciones y de opción múltiple.

## Ejemplo de negocio

`ejemplos/presupuesto_publicidad.py` reparte $18,000 entre 10 campañas y encuentra la combinación con más clientes estimados (207), con el óptimo demostrado.

## Licencia

MIT. Ver `LICENSE`.
