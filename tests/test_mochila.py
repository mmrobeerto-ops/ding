import random
import numpy as np
import pytest
from ding import resolver


def optimo_dp(w, v, W):
    dp = np.zeros(W + 1, dtype=np.int64)
    for wi, vi in zip(w, v):
        if wi <= W:
            dp[wi:] = np.maximum(dp[wi:], dp[:W + 1 - wi] + vi)
    return int(dp[W])


def instancia(n, M, tipo, rng):
    w = [rng.randint(1, M) for _ in range(n)]
    if tipo == "aleatoria":
        v = [rng.randint(1, M) for _ in range(n)]
    elif tipo == "correlada":
        v = [max(1, x + rng.randint(-M // 10, M // 10) + M // 10) for x in w]
    else:
        v = [x + M // 10 for x in w]
    return w, v, sum(w) // 2


def test_ejemplo_del_documento():
    r = resolver([3, 5, 10, 8], [3, 10, 18, 17], 15)
    assert r.seleccion == [1, 2] and r.valor == 28 and r.demostrado


@pytest.mark.parametrize("motor", ["rust", "python"])
@pytest.mark.parametrize("tipo", ["aleatoria", "correlada", "fuerte"])
@pytest.mark.parametrize("n,M", [(30, 100), (200, 10**4)])
def test_contra_optimo_exacto(tipo, n, M, motor):
    rng = random.Random(hash((tipo, n, M)) % 10**6)
    for _ in range(8):
        w, v, W = instancia(n, M, tipo, rng)
        r = resolver(w, v, W, motor=motor)
        opt = optimo_dp(w, v, W)
        assert r.peso <= W
        assert r.valor == sum(v[i] for i in r.seleccion)
        assert r.valor <= opt
        if r.demostrado:
            assert r.valor == opt


def test_casos_borde():
    assert resolver([5, 6], [1, 1], 4).valor == 0
    r = resolver([1, 2], [3, 4], 10)
    assert r.valor == 7 and r.demostrado
    with pytest.raises(ValueError):
        resolver([1], [1, 2], 5)


def test_rust_y_python_coinciden():
    rng = random.Random(7)
    for tipo in ["aleatoria", "correlada", "fuerte"]:
        w, v, W = instancia(300, 10**5, tipo, rng)
        a = resolver(w, v, W, motor="rust"); b = resolver(w, v, W, motor="python")
        assert a.valor >= b.valor or not b.demostrado
        if a.demostrado and b.demostrado:
            assert a.valor == b.valor


def test_filtro_de_escalas_todd():
    import math
    from ding.exacto import exacto_mitm
    for n in (10, 16, 22, 28):
        k = int(math.floor(math.log2(n)))
        w = [2 ** (k + n + 1) + 2 ** (k + i) + 1 for i in range(1, n + 1)]
        W = sum(w) // 2
        r = resolver(w, w, W)
        opt = sum(w[i] for i in exacto_mitm(list(range(n)), w, w, W))
        assert r.demostrado and r.valor == opt and r.detalle.get("via") == "escalas"


def test_mcd_en_pesos_y_valores():
    rng = random.Random(3)
    w = [6 * rng.randint(1, 500) for _ in range(150)]
    v = [10 * rng.randint(1, 500) for _ in range(150)]
    W = sum(w) // 2 + 5
    r = resolver(w, v, W)
    assert r.demostrado and r.valor == optimo_dp(w, v, W)
