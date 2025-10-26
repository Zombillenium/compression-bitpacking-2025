"""
interface.py
-------------
Définit l’interface commune à toutes les classes de compression BitPacking.
"""

from abc import ABC, abstractmethod


class CompressorInterface(ABC):
    """Interface de base pour les compresseurs BitPacking."""

    @abstractmethod
    def compress(self, array):
        """Compresse un tableau d'entiers."""
        pass

    @abstractmethod
    def decompress(self):
        """Décompresse et renvoie le tableau original."""
        pass

    @abstractmethod
    def get(self, i):
        """Renvoie la valeur de l’i-ème entier original (accès direct)."""
        pass
