"""Métodos exactos: dividir en dos (meet in the middle) y estoico (rama y cota)."""
import numpy as np


def _subconjuntos(idx, w, v):
    m = np.arange(1 << len(idx), dtype=np.int64)
    Ws = np.zeros(m.size, dtype=np.int64); Vs = np.zeros(m.size, dtype=np.int64)
    for b, i in enumerate(idx):
        bit = (m >> b) & 1
        Ws += bit * int(w[i]); Vs += bit * int(v[i])
    return m, Ws, Vs


def exacto_mitm(idx, w, v, R):
    """Mejor subconjunto de `idx` con capacidad R. Exacto; usar con len(idx) <= 30."""
    idx = list(idx)
    if not idx or R <= 0:
        return []
    if len(idx) > 30:
        raise ValueError("exacto_mitm admite hasta 30 objetos")
    a, b = idx[:len(idx) // 2], idx[len(idx) // 2:]
    ma, Wa, Va = _subconjuntos(a, w, v)
    mb, Wb, Vb = _subconjuntos(b, w, v)
    o = np.argsort(Wb, kind="stable"); Wb, Vb, mb = Wb[o], Vb[o], mb[o]
    arg = np.zeros(Vb.size, dtype=np.int64); best = 0
    for t in range(Vb.size):
        if Vb[t] > Vb[best]:
            best = t
        arg[t] = best
    pos = np.searchsorted(Wb, R - Wa, side="right") - 1
    ok = (Wa <= R) & (pos >= 0)
    val = np.where(ok, Va + Vb[arg[np.clip(pos, 0, None)]], -1)
    k = int(np.argmax(val))
    if val[k] < 0:
        return []
    jb = arg[pos[k]]
    return [a[t] for t in range(len(a)) if (ma[k] >> t) & 1] + \
           [b[t] for t in range(len(b)) if (mb[jb] >> t) & 1]


def estoico(items, w, v, R, piso, cotas, limite=400_000):
    """Rama y cota: suelta todo camino cuyo mejor caso no supera `piso`.

    Devuelve (valor, selección o None, terminó). Si terminó, el resultado es óptimo.
    """
    o = sorted(items, key=lambda i: -v[i] / w[i]); n = len(o)
    mascaras = []
    base = np.zeros(len(w), dtype=bool)
    for k in range(n + 1):
        m = base.copy(); m[o[k:]] = True; mascaras.append(m)
    mejor_val, mejor_sel = piso, None
    nodos = 0
    pila = [(0, R, 0, ())]
    while pila:
        k, Rr, val, ch = pila.pop(); nodos += 1
        if nodos > limite:
            return mejor_val, mejor_sel, False
        if val > mejor_val:
            mejor_val, mejor_sel = val, ch
        if k == n or val + cotas.cota(Rr, mascaras[k]) < mejor_val + 1 - (1e-9 * abs(mejor_val) + 1e-6):
            continue
        pila.append((k + 1, Rr, val, ch))
        i = o[k]
        if w[i] <= Rr:
            pila.append((k + 1, Rr - w[i], val + v[i], ch + (i,)))
    return mejor_val, mejor_sel, True
