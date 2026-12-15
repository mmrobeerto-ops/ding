"""Filtro de escalas: resuelve al instante mochilas de 'suma exacta' cuyos pesos se separan
en bandas de frecuencia binaria sin acarreo, con una banda media superincreciente
(por ejemplo, las instancias de Todd usadas por Chvátal). Derivado de su huella binaria."""


def detectar(w):
    bits = max(x.bit_length() for x in w)
    n = len(w)
    for c2 in range(bits, 0, -1):
        alto = {x >> c2 for x in w}
        if len(alto) != 1:
            continue
        A = next(iter(alto))
        for c1 in range(0, c2):
            bajo = {x & ((1 << c1) - 1) for x in w}
            if len(bajo) != 1:
                continue
            B = next(iter(bajo))
            M = [(x >> c1) & ((1 << (c2 - c1)) - 1) for x in w]
            if n * B >= (1 << c1) or sum(M) * (1 << c1) + n * B >= (1 << c2):
                continue                                   # las bandas se prestan (acarreo)
            acc = 0
            for m in sorted(M):
                if m <= acc:
                    break
                acc += m
            else:
                return A, B, c1, c2, M
    return None


def resolver_escalas(w, W):
    """Devuelve la selección óptima si detecta la estructura; si no, None. Solo para valor == peso."""
    d = detectar(w)
    if d is None:
        return None
    A, B, c1, c2, M = d
    n = len(w)
    base = A * (1 << c2) + B
    orden = sorted(range(n), key=lambda i: -M[i])
    mejor_val, mejor_sel = -1, None
    for j in range(n, -1, -1):
        T = W - j * base
        if T < 0:
            continue
        T >>= c1
        sel, cur = [], 0
        for t, i in enumerate(orden):
            falta = j - len(sel)
            if falta == 0:
                break
            if n - t - 1 < falta - 1:
                break
            # mínimo con los (falta-1) más chicos de los que quedan después de i
            restantes = sorted(M[r] for r in orden[t + 1:])
            minimo = sum(restantes[:falta - 1])
            if cur + M[i] + minimo <= T:
                sel.append(i); cur += M[i]
            elif n - t - 1 < falta:
                sel = None
                break
        if sel is not None and len(sel) == j:
            val = sum(w[i] for i in sel)
            if val <= W and val > mejor_val:
                mejor_val, mejor_sel = val, sel
    return mejor_sel
