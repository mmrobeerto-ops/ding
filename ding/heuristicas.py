"""Visiones heurísticas: voraz, núcleo clásico, Frecuencia M (onda + zoom), dialéctica y ajuste fino."""
import bisect
import numpy as np
from .exacto import exacto_mitm


def valor(sel, v):
    return sum(v[i] for i in sel)


def llenar(orden, w, W):
    sel, peso = [], 0
    for i in orden:
        if peso + w[i] <= W:
            sel.append(int(i)); peso += w[i]
    return sel


def mejora_local(sel, w, v, W):
    """Poda: añade lo que quepa e intercambia 1x1 mientras mejore."""
    sel = set(sel)
    while True:
        peso = sum(w[i] for i in sel)
        fuera = [j for j in range(len(w)) if j not in sel]
        cambio = False
        for j in sorted(fuera, key=lambda j: w[j]):
            if peso + w[j] <= W:
                sel.add(j); peso += w[j]; cambio = True
        if cambio:
            continue
        holgura = W - peso
        mejor = None
        dentro = sorted(sel, key=lambda i: v[i] / w[i])[:200]
        fuera_o = sorted(fuera, key=lambda j: -v[j])[:200]
        for i in dentro:
            for j in fuera_o:
                if w[j] - w[i] <= holgura and v[j] > v[i]:
                    g = v[j] - v[i]
                    if mejor is None or g > mejor[0]:
                        mejor = (g, i, j)
        if not mejor:
            return list(sel)
        _, i, j = mejor
        sel.remove(i); sel.add(j)


def voraz_alfa(w, v, W, alfa=1.0):
    return mejora_local(llenar(sorted(range(len(w)), key=lambda i: -v[i] / w[i] ** alfa), w, W), w, v, W)


def nucleo_clasico(w, v, W, C=24):
    orden = sorted(range(len(w)), key=lambda i: -v[i] / w[i])
    acc, b = 0, len(orden)
    for t, i in enumerate(orden):
        if acc + w[i] > W:
            b = t; break
        acc += w[i]
    lo = max(0, b - C // 2); hi = min(len(orden), lo + C); lo = max(0, hi - C)
    dentro = orden[:lo]
    R = W - sum(w[i] for i in dentro)
    return mejora_local(dentro + exacto_mitm(orden[lo:hi], w, v, R), w, v, W)


def frecuencia_m(w, v, W, C=24):
    """Onda + zoom: interferencia gruesa para hallar los objetos dudosos y zoom exacto en ellos."""
    n = len(w)
    K = int(min(W, max(256, 8 * n), 20000))
    orden = sorted(range(n), key=lambda i: -v[i] / w[i])
    esc = K / W
    q = [max(1, int(round(w[i] * esc))) for i in orden]
    P = np.zeros((n + 1, K + 1), np.float32); S = np.zeros((n + 1, K + 1), np.float32)
    for j in range(n):
        P[j + 1] = P[j]
        if q[j] <= K:
            P[j + 1, q[j]:] = np.maximum(P[j, q[j]:], P[j, :K + 1 - q[j]] + v[orden[j]])
    for j in range(n - 1, -1, -1):
        S[j] = S[j + 1]
        if q[j] <= K:
            S[j, q[j]:] = np.maximum(S[j + 1, q[j]:], S[j + 1, :K + 1 - q[j]] + v[orden[j]])
    cW = int(W * esc); marg = np.zeros(n)
    for j, i in enumerate(orden):
        c = int((W - w[i]) * esc)
        con = v[i] + np.max(P[j, :c + 1] + S[j + 1, c::-1]) if c >= 0 else -1e18
        sin = np.max(P[j, :cW + 1] + S[j + 1, cW::-1])
        marg[i] = con - sin
    o = list(np.argsort(np.abs(marg)))
    nudo = [int(i) for i in o[:C]]; s = set(nudo)
    dentro = [i for i in range(n) if i not in s and marg[i] > 0]
    R = W - sum(w[i] for i in dentro)
    while R < 0 and dentro:
        i = min(dentro, key=lambda i: v[i] / w[i]); dentro.remove(i); R += w[i]
    return mejora_local(dentro + exacto_mitm(nudo, w, v, R), w, v, W)


def dialectica(w, v, W, C=26, usar_onda=True):
    """Consenso de varias visiones = seguro; choque = se resuelve exacto."""
    visiones = [voraz_alfa(w, v, W, a) for a in (0.6, 0.8, 1.0, 1.2, 1.5)]
    visiones.append(nucleo_clasico(w, v, W))
    if usar_onda and len(w) <= 3000:
        visiones.append(frecuencia_m(w, v, W))
    sols = [set(s) for s in visiones]; k = len(sols); n = len(w)
    votos = np.array([sum(i in s for s in sols) for i in range(n)])
    dentro = [i for i in range(n) if votos[i] == k]
    choque = [i for i in range(n) if 0 < votos[i] < k]
    if len(choque) > C:
        choque.sort(key=lambda i: abs(votos[i] - k / 2))
        dentro += [i for i in choque[C:] if votos[i] > k / 2]; choque = choque[:C]
    R = W - sum(w[i] for i in dentro)
    while R < 0 and dentro:
        i = min(dentro, key=lambda i: v[i] / w[i]); dentro.remove(i); R += w[i]
    sintesis = mejora_local(dentro + exacto_mitm(choque, w, v, R), w, v, W)
    mejor = max(sols, key=lambda s: valor(s, v))
    return sintesis if valor(sintesis, v) >= valor(mejor, v) else list(mejor)


def ajuste_fino(sel, w, v, W, rondas=30):
    """Intercambios 2x2 para llenar la mochila al milímetro."""
    sel = set(mejora_local(list(sel), w, v, W))
    for _ in range(rondas):
        holgura = W - sum(w[i] for i in sel)
        dentro = sorted(sel, key=lambda i: v[i] / w[i])[:70]
        fuera = sorted((j for j in range(len(w)) if j not in sel), key=lambda j: -v[j] / w[j])[:70]
        if len(dentro) < 2 or len(fuera) < 2:
            break
        A = [(w[a] + w[b], v[a] + v[b], a, b) for x, a in enumerate(dentro) for b in dentro[x + 1:]]
        B = sorted((w[a] + w[b], v[a] + v[b], a, b) for x, a in enumerate(fuera) for b in fuera[x + 1:])
        Bw = [t[0] for t in B]
        mejor = None
        for wa, va, a, b in A:
            k = bisect.bisect_right(Bw, wa + holgura) - 1
            for t in range(k, max(-1, k - 25), -1):
                _, vb, c, d = B[t]
                if vb - va > 0 and (mejor is None or vb - va > mejor[0]):
                    mejor = (vb - va, a, b, c, d)
        if not mejor:
            break
        _, a, b, c, d = mejor
        sel -= {a, b}; sel |= {c, d}
        sel = set(mejora_local(list(sel), w, v, W))
    return list(sel)
