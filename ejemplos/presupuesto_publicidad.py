"""Ejemplo: repartir un presupuesto de publicidad entre campañas.

Cada campaña cuesta algo (peso) y trae clientes estimados (valor).
Ding elige las campañas que dan más clientes sin pasarse del presupuesto,
y dice si demostró que es la mejor combinación posible.
"""
from ding import resolver

campanas = [
    # (nombre, costo en pesos, clientes estimados)
    ("Facebook – Zona Este",        3500, 42),
    ("Facebook – Otay",             2800, 30),
    ("Instagram – Reels corte pasto", 4200, 51),
    ("Google – 'jardinero Tijuana'", 6000, 66),
    ("Google – 'poda de árboles'",  4500, 40),
    ("Volanteo colonias",           1500, 14),
    ("WhatsApp – lista clientes",    900, 12),
    ("TikTok – antes y después",    3000, 33),
    ("Marketplace",                  500,  6),
    ("Radio local (1 semana)",      7500, 58),
]
presupuesto = 18_000

r = resolver([c[1] for c in campanas], [c[2] for c in campanas], presupuesto)
print(r)
for i in r.seleccion:
    nombre, costo, clientes = campanas[i]
    print(f"  ✔ {nombre:<32} ${costo:>6,}  → {clientes} clientes")
print(f"Total: ${r.peso:,} de ${presupuesto:,} → {r.valor} clientes estimados")
