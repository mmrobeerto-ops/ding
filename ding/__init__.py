"""Ding: optimizador de mochila que demuestra cuando su respuesta es la mejor posible.

Combina: dialéctica (consenso/choque de visiones), Frecuencia M (onda + zoom),
ajuste fino, cota de cardinalidad, cortes seguros (método del cocinero Ding)
y búsqueda exacta estoica (rama y cota).
"""
from .mochila import resolver, Resultado

__version__ = "0.3.0"
__all__ = ["resolver", "Resultado"]
