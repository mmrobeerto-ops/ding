"""Clases estándar de mochilas difíciles (Pisinger, 'Where are the hard knapsack problems?', 2005)."""
import random

CLASES = ["no_correlada", "debil", "fuerte", "inversa_fuerte", "casi_fuerte", "suma_subconjuntos", "pesos_similares"]

def generar(clase, n, R, semilla):
    r = random.Random(semilla)
    if clase == "no_correlada":
        w = [r.randint(1, R) for _ in range(n)]; p = [r.randint(1, R) for _ in range(n)]
    elif clase == "debil":
        w = [r.randint(1, R) for _ in range(n)]; p = [max(1, x + r.randint(-R // 10, R // 10)) for x in w]
    elif clase == "fuerte":
        w = [r.randint(1, R) for _ in range(n)]; p = [x + R // 10 for x in w]
    elif clase == "inversa_fuerte":
        p = [r.randint(1, R) for _ in range(n)]; w = [x + R // 10 for x in p]
    elif clase == "casi_fuerte":
        w = [r.randint(1, R) for _ in range(n)]
        p = [x + R // 10 + r.randint(-R // 500, R // 500) for x in w]
    elif clase == "suma_subconjuntos":
        w = [r.randint(1, R) for _ in range(n)]; p = w[:]
    elif clase == "pesos_similares":
        w = [r.randint(100000, 100100) for _ in range(n)]; p = [r.randint(1, 1000) for _ in range(n)]
    return w, p, sum(w) // 2
