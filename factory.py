"""
factory.py
-----------
Gère la création du type de compresseur BitPacking selon le mode demandé.
"""

from compressors import BitPackingCrossing, BitPackingNoCrossing, BitPackingOverflow


class CompressorFactory:
    @staticmethod
    def create(mode: str):
        """Crée une instance du compresseur correspondant au mode choisi."""
        mode = mode.lower()
        if mode == "crossing":
            return BitPackingCrossing()
        elif mode == "nocrossing":
            return BitPackingNoCrossing()
        elif mode == "overflow":
            return BitPackingOverflow()
        else:
            raise ValueError(f"Mode inconnu : {mode}")
