"""Cotas superiores: lo mejor que podría pasar (premeditatio estoica)."""
import numpy as np


class Cotas:
    """Calcula techos de valor para una mochila.

    - Relajación lineal (Dantzig): permite tomar fracciones de objetos.
    - Cardinalidad ("cuántos caben"): relajación lagrangiana que usa el máximo
      número de objetos que caben. Es la pieza clave cuando valor ≈ peso + constante.
    """

    def __init__(self, pesos, valores):
        self.w = np.asarray(pesos, dtype=float)
        self.v = np.asarray(valores, dtype=float)
        self._pref = np.concatenate([[0.0], np.cumsum(np.sort(self.w))])
        self.lam = 0.0

    def kmax(self, capacidad):
        """Máximo número de objetos que caben en `capacidad`."""
        return int(np.searchsorted(self._pref, capacidad, side="right") - 1)

    def lineal(self, vals, capacidad, mascara=None):
        if capacidad < 0:
            return -np.inf
        m = vals > 0 if mascara is None else (vals > 0) & mascara
        idx = np.flatnonzero(m)
        if idx.size == 0:
            return 0.0
        o = idx[np.argsort(-vals[idx] / self.w[idx], kind="stable")]
        cw = np.cumsum(self.w[o])
        k = int(np.searchsorted(cw, capacidad, side="right"))
        total = float(vals[o[:k]].sum())
        if k < o.size:
            resto = capacidad - (cw[k - 1] if k > 0 else 0.0)
            total += float(vals[o[k]] * resto / self.w[o[k]])
        return total

    def cota(self, capacidad, mascara=None):
        """Techo de valor usando la mejor de las dos cotas."""
        a = self.lineal(self.v, capacidad, mascara)
        b = self.lam * self.kmax(capacidad) + self.lineal(self.v - self.lam, capacidad, mascara)
        return min(a, b)

    def sintonizar(self, capacidad):
        """Busca el lambda que da el techo más bajo (búsqueda ternaria; la función es convexa)."""
        K = self.kmax(capacidad)
        f = lambda lam: lam * K + self.lineal(self.v - lam, capacidad)
        lo, hi = 0.0, float(self.v.max())
        for _ in range(80):
            a, b = lo + (hi - lo) / 3, hi - (hi - lo) / 3
            if f(a) <= f(b):
                hi = b
            else:
                lo = a
        self.lam = (lo + hi) / 2
        return self.cota(capacidad)
