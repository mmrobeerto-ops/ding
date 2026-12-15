"""Motor principal: el rompecabezas (dialéctica + ajuste fino + cotas + Ding + estoico)."""
from dataclasses import dataclass, field
import math
import time
from functools import reduce
from math import gcd
import numpy as np
from .cotas import Cotas
from .heuristicas import dialectica, ajuste_fino, valor
from .exacto import estoico
from .escalas import resolver_escalas


def techo_entero(techo):
    """Mayor entero que el techo permite, con tolerancia proporcional al tamaño de los números.

    Los techos se calculan con decimales; con números grandes el error de redondeo puede superar
    cualquier tolerancia fija. Redondear hacia arriba con margen nunca invalida una demostración.
    """
    return math.floor(techo + 1e-9 * abs(techo) + 1e-6)


def _tol(x):
    return 1e-9 * abs(x) + 1e-6

try:                                   # núcleo en Rust (si está compilado)
    from . import _nucleo
except ImportError:                    # respaldo en Python puro
    _nucleo = None


@dataclass
class Resultado:
    seleccion: list            # índices elegidos
    valor: int                 # valor total
    peso: int                  # peso usado
    techo: float               # lo máximo posible (cota superior)
    demostrado: bool           # True si se demostró que es el óptimo exacto
    nudo: int                  # objetos que no se pudieron cortar con seguridad
    segundos: float
    detalle: dict = field(default_factory=dict)

    @property
    def brecha(self):
        """Máximo que podría faltar para el óptimo, en unidades de valor."""
        return 0 if self.demostrado else max(0, techo_entero(self.techo) - self.valor)

    def __str__(self):
        estado = "ÓPTIMO DEMOSTRADO" if self.demostrado else f"a lo más {self.brecha:,} unidades del óptimo"
        return (f"{len(self.seleccion)} elegidos | valor {self.valor:,} | peso {self.peso:,} | "
                f"{estado} | {self.segundos:.2f} s")


def resolver(pesos, valores, capacidad, limite_nodos=None, usar_onda=True, motor="auto", limite_estados=3_000_000):
    """Resuelve una mochila 0-1: elegir objetos que quepan en `capacidad` con el mayor valor.

    pesos, valores: enteros positivos. capacidad: entero.
    motor: "auto" (Rust si está disponible), "rust" o "python".
    limite_nodos: caminos máximos de la búsqueda estoica (None = valor por defecto del motor).
    limite_estados: estados máximos de la programación dinámica en el nudo.
    Con límites bajos la respuesta llega antes, pero es más probable que quede sin demostrar.
    """
    if motor not in ("auto", "rust", "python"):
        raise ValueError('motor debe ser "auto", "rust" o "python"')
    if motor == "rust" and _nucleo is None:
        raise RuntimeError("el núcleo en Rust no está compilado (usa: maturin develop --release)")
    usar_rust = _nucleo is not None and motor != "python"
    if limite_nodos is None:
        limite_nodos = 5_000_000 if usar_rust else 400_000
    t0 = time.perf_counter()
    w = [int(x) for x in pesos]; v = [int(x) for x in valores]; W = int(capacidad)
    if len(w) != len(v):
        raise ValueError("pesos y valores deben tener la misma longitud")
    if any(x <= 0 for x in w) or any(x <= 0 for x in v):
        raise ValueError("pesos y valores deben ser positivos")
    n = len(w)
    utiles = [i for i in range(n) if w[i] <= W]
    if not utiles:
        return Resultado([], 0, 0, 0, True, 0, time.perf_counter() - t0)

    # Trabajamos solo con los objetos que caben
    mapa = utiles; w2 = [w[i] for i in mapa]; v2 = [v[i] for i in mapa]; n2 = len(mapa)
    if sum(w2) <= W:
        sel = list(range(n2))
        return _armar(sel, mapa, w, v, sum(v2), True, 0, t0, {})

    # Pieza 0: filtro de escalas (mochilas de suma exacta con bandas separadas, p. ej. Todd/Chvátal)
    if v2 == w2 and n2 <= 5000:
        sel = resolver_escalas(w2, W)
        if sel is not None:
            return _armar(sel, mapa, w, v, sum(w2[i] for i in sel), True, 0, t0,
                          {"motor": "python", "via": "escalas"})

    # Variable olvidada 1: máximo común divisor. Toda suma de pesos es múltiplo de gw y todo valor
    # total es múltiplo de gv: la capacidad útil baja y las cotas pueden exigir mejoras de gv en gv.
    gw = reduce(gcd, w2); gv = reduce(gcd, v2)
    W = W - W % gw
    motor_txt = "rust" if usar_rust else "python"

    # Variable olvidada 2: el orden. Primero la vía rápida (todo en Rust); la dialéctica solo si hace falta.
    rapida = None
    if usar_rust:
        val, sel, fin, nodos, techo, lam = _nucleo.rapido(w2, v2, W, min(limite_nodos, 100_000), gv)
        if fin or valor(sel, v2) + gv > techo_entero(techo):
            return _armar(sel, mapa, w, v, techo, True, 0, t0,
                          {"lambda": lam, "caminos": nodos, "motor": motor_txt, "via": "rapida"})
        rapida = sel

    sol = ajuste_fino(dialectica(w2, v2, W, usar_onda=usar_onda), w2, v2, W)   # piezas 1 y 2
    if rapida is not None and valor(rapida, v2) > valor(sol, v2):
        sol = ajuste_fino(rapida, w2, v2, W)
    LB = valor(sol, v2)
    if usar_rust:                                                             # pieza 3
        lam, techo = _nucleo.sintonizar(w2, v2, W)
    else:
        cot = Cotas(w2, v2); techo = cot.sintonizar(W); lam = cot.lam
    if LB + gv > techo_entero(techo):
        return _armar(sol, mapa, w, v, techo, True, 0, t0, {"lambda": lam, "motor": motor_txt, "via": "completa"})

    en_sol = set(sol)                                                         # pieza 4: Ding
    if usar_rust:
        dentro, nudo = _nucleo.cortes(w2, v2, W, lam, LB, [i in en_sol for i in range(n2)], gv)
    else:
        dentro, nudo = [], []
        todos = np.ones(n2, dtype=bool)
        for i in range(n2):
            m = todos.copy(); m[i] = False
            if i in en_sol:
                (dentro if cot.cota(W, m) < LB + 1 - _tol(LB) else nudo).append(i)
            elif v2[i] + cot.cota(W - w2[i], m) >= LB + 1 - _tol(LB):
                nudo.append(i)
    R = W - sum(w2[i] for i in dentro); base = sum(v2[i] for i in dentro)

    nodos = None                                                              # pieza 5: estoico
    if usar_rust:
        pw_, pv_ = [w2[i] for i in nudo], [v2[i] for i in nudo]
        val, ch, fin, nodos = _nucleo.estoico(pw_, pv_, R, LB - base, lam, w2, min(limite_nodos, 300_000), gv)
        ch = None if ch is None else [nudo[t] for t in ch]
        if not fin:
            # Variable olvidada 3: programación dinámica con estados no dominados en el nudo
            piso = max(LB - base, val)
            val2, ch2, fin2, pico = _nucleo.dp_nudo(pw_, pv_, R, piso, gv, limite_estados, lam, w2)
            if ch2 is not None and val2 > piso:
                val, ch = val2, [nudo[t] for t in ch2]
            fin = fin2
            if not fin and limite_nodos > 300_000:     # último recurso: estoico con todo el presupuesto
                piso = max(LB - base, val)
                val3, ch3, fin, n3 = _nucleo.estoico(pw_, pv_, R, piso, lam, w2, limite_nodos, gv)
                nodos += n3
                if ch3 is not None and val3 > piso:
                    val, ch = val3, [nudo[t] for t in ch3]
    else:
        val, ch, fin = estoico(nudo, w2, v2, R, LB - base, cot, limite_nodos)
    if ch is not None and base + val > LB:
        sol = list(dentro) + list(ch)
    fin = fin or valor(sol, v2) + gv > techo_entero(techo)     # ¿la mejora ya toca el techo?
    return _armar(sol, mapa, w, v, techo, fin, len(nudo), t0,
                  {"lambda": lam, "cortes_seguros": n2 - len(nudo), "caminos": nodos,
                   "motor": motor_txt, "via": "completa"})


def _armar(sel_local, mapa, w, v, techo, demostrado, nudo, t0, detalle):
    sel = sorted(mapa[i] for i in sel_local)
    return Resultado(sel, sum(v[i] for i in sel), sum(w[i] for i in sel), float(techo),
                     bool(demostrado), nudo, time.perf_counter() - t0, detalle)
