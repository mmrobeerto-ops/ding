"""Comprueba la eficacia de Ding en tu propia computadora y entrega un reporte.

Uso (desde la carpeta del proyecto, con Ding instalado):

    python benchmarks/comprobar.py            # rápido (~2-4 min)
    python benchmarks/comprobar.py --completo # más instancias y tamaños (~15-30 min)

Hace tres pruebas:
  1. CORRECCIÓN: compara cada respuesta de Ding contra la programación dinámica exacta
     (un método lento pero que siempre da el óptimo). Un "óptimo demostrado" que no
     coincida sería un error grave.
  2. COMPETENCIA: resuelve las mismas mochilas con OR-Tools, CP-SAT y HiGHS (si están
     instalados: pip install ortools highspy) y cuenta quién demuestra más óptimos y
     quién encuentra el mejor valor.
  3. TUS DATOS (opcional): --csv archivo.csv con columnas peso,valor y --capacidad N.
     Si son 25 objetos o menos, lo verifica revisando TODAS las combinaciones.
"""
import argparse, csv, itertools, os, sys, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generar import CLASES, generar
from ding import resolver

LIMITE = 10.0


def dp_exacta(w, v, W):
    d = np.zeros(W + 1, dtype=np.int64)
    for a, b in zip(w, v):
        if a <= W:
            d[a:] = np.maximum(d[a:], d[:W + 1 - a] + b)
    return int(d[W])


def prueba_correccion(completo):
    print("\n1) CORRECCIÓN contra programación dinámica exacta")
    casos = [(100, 1000), (300, 3000)] + ([(600, 5000)] if completo else [])
    semillas = range(10 if completo else 4)
    tot = dem = err = 0
    for cl in CLASES:
        for n, R in casos:
            for s in semillas:
                w, p, c = generar(cl, n, R, 500 + s)
                if c > 5_000_000:
                    continue
                opt = dp_exacta(w, p, c)
                r = resolver(w, p, c)
                tot += 1; dem += r.demostrado
                malo = (r.peso > c or r.valor != sum(p[i] for i in r.seleccion)
                        or r.valor > opt or (r.demostrado and r.valor != opt))
                if malo:
                    err += 1
                    print(f"   ERROR {cl} n={n} R={R} semilla={s}: ding={r.valor} óptimo={opt} demostrado={r.demostrado}")
    print(f"   {tot} mochilas | óptimo demostrado en {dem} | ERRORES: {err}")
    return err == 0


def prueba_competencia(completo):
    print("\n2) COMPETENCIA contra solucionadores conocidos (10 s máximo por mochila)")
    try:
        from solucionadores import SOLUCIONADORES
    except Exception as e:
        print("   No se pudo cargar:", e); return
    disponibles = {}
    for nombre, f in SOLUCIONADORES.items():
        try:
            f([1, 2], [1, 2], 2, 1); disponibles[nombre] = f
        except Exception:
            print(f"   (omitido {nombre}: no instalado; pip install ortools highspy)")
    tam = [200, 2000] if completo else [200]
    Rs = [10**4, 10**6] if completo else [10**6]
    sem = range(3 if completo else 2)
    res = {k: [0, 0, 0, 0.0] for k in disponibles}          # demostrados, mejor valor, total, tiempo
    for cl in CLASES:
        for n in tam:
            for R in Rs:
                for s in sem:
                    w, p, c = generar(cl, n, R, 900 + s)
                    vals = {}
                    for k, f in disponibles.items():
                        v, opt, dt = f(w, p, c, LIMITE)
                        vals[k] = v; res[k][0] += bool(opt); res[k][2] += 1; res[k][3] += dt
                    mejor = max(vals.values())
                    for k in vals:
                        res[k][1] += vals[k] == mejor
        print(f"   clase {cl} lista", flush=True)
    print(f"\n   {'solucionador':<12} {'demostrados':>12} {'mejor valor':>12} {'tiempo total':>13}")
    for k, (d, m, t, s) in sorted(res.items(), key=lambda x: -x[1][0]):
        print(f"   {k:<12} {d:>6}/{t:<5} {m:>6}/{t:<5} {s:>11.1f} s")


def prueba_tus_datos(ruta, capacidad):
    print(f"\n3) TUS DATOS: {ruta}")
    w, v = [], []
    with open(ruta, newline="", encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            w.append(int(float(fila["peso"]))); v.append(int(float(fila["valor"])))
    r = resolver(w, v, capacidad)
    print("   Ding:", r)
    if len(w) <= 25:
        mejor = max(sum(v[i] for i in comb) for k in range(len(w) + 1)
                    for comb in itertools.combinations(range(len(w)), k)
                    if sum(w[i] for i in comb) <= capacidad)
        print(f"   Revisión de TODAS las combinaciones (2^{len(w)}): óptimo = {mejor} ->",
              "COINCIDE" if mejor == r.valor else "NO COINCIDE")
    elif capacidad <= 5_000_000:
        opt = dp_exacta(w, v, capacidad)
        print(f"   Programación dinámica exacta: óptimo = {opt} ->", "COINCIDE" if opt == r.valor else "NO COINCIDE")
    else:
        print("   Demasiado grande para verificar por fuerza bruta; confía en 'demostrado' y en la brecha.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--completo", action="store_true")
    ap.add_argument("--sin-competencia", action="store_true")
    ap.add_argument("--csv"); ap.add_argument("--capacidad", type=int)
    a = ap.parse_args()
    t0 = time.time()
    ok = prueba_correccion(a.completo)
    if not a.sin_competencia:
        prueba_competencia(a.completo)
    if a.csv:
        prueba_tus_datos(a.csv, a.capacidad)
    print(f"\nTerminado en {time.time() - t0:.0f} s. Corrección: {'OK, sin errores' if ok else 'HAY ERRORES'}")
