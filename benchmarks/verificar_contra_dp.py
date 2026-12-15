import sys, numpy as np, time
sys.path.insert(0, "..")
from ding import resolver
from generar import generar, CLASES

def dp(w, v, W):
    d = np.zeros(W + 1, dtype=np.int64)
    for a, b in zip(w, v):
        if a <= W: d[a:] = np.maximum(d[a:], d[:W + 1 - a] + b)
    return int(d[W])

tot = dem = err = 0; malos = []
for cl in CLASES:
    for n, R in [(100, 1000), (300, 3000), (600, 5000)]:
        for s in range(5):
            w, p, c = generar(cl, n, R, 100 + s)
            if cl == "pesos_similares" and n == 600: continue        # capacidad demasiado grande para la DP
            opt = dp(w, p, c)
            for motor in ("rust", "python"):
                if motor == "python" and n > 300: continue
                r = resolver(w, p, c, motor=motor); tot += 1; dem += r.demostrado
                bad = r.peso > c or r.valor != sum(p[i] for i in r.seleccion) or r.valor > opt or (r.demostrado and r.valor != opt)
                if bad: err += 1; malos.append((cl, n, R, s, motor, r.valor, opt, r.demostrado))
    print(cl, "listo", flush=True)
print(f"\n{tot} resoluciones | demostradas {dem} | ERRORES {err}")
for m in malos: print("  ", m)
