"""
helpers.py
----------
Ce fichier contient les fonctions utilitaires :
- manipulation des entiers sur 32 bits
- encodage ZigZag pour gérer les entiers négatifs
"""

def to_uint32(x: int) -> int:
    """Force une valeur en entier non signé 32 bits."""
    return x & 0xFFFFFFFF

def from_uint32(x: int) -> int:
    """Récupère un entier signé 32 bits (complément à deux)."""
    x = x & 0xFFFFFFFF
    if x & (1 << 31):
        return x - (1 << 32)
    return x

def zigzag_encode(x: int) -> int:
    """Encode un entier signé en non signé (ZigZag)."""
    return (x << 1) ^ (x >> 31)

def zigzag_decode(x: int) -> int:
    """Décode un entier non signé en signé (ZigZag)."""
    return (x >> 1) ^ -(x & 1)
