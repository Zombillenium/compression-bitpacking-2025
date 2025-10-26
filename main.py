"""
main.py
-------
Point d'entrée du projet.
Effectue des tests de robustesse et des benchmarks
pour valider le bon fonctionnement du compresseur BitPacking.
"""

import random
import numpy as np
from factory import CompressorFactory
from benchmark import run_benchmarks


# ===============================================================
# Générateurs de jeux de données
# ===============================================================
def generate_datasets():
    datasets = {}

    # 1. Petites valeurs uniformes
    datasets["small_uniform"] = [random.randint(0, 15) for _ in range(1000)]

    # 2. Grandes valeurs nécessitant un k élevé
    datasets["large_values"] = [random.randint(0, 2**31 - 1) for _ in range(1000)]

    # 3. Mélange "overflow-like" : majorité petite, quelques outliers
    data = [random.randint(0, 15) for _ in range(1000)]
    for _ in range(10):
        data[random.randint(0, 999)] = random.randint(2000, 5000)
    datasets["mixed_outliers"] = data

    # 4. Valeurs négatives pour tester ZigZag
    datasets["negative_values"] = [random.randint(-200, 200) for _ in range(1000)]

    # 5. Cas extrêmes : très long tableau
    datasets["very_large"] = [random.randint(0, 1000) for _ in range(100_000)]

    # 6. Tableau vide et constant
    datasets["empty"] = []
    datasets["constant"] = [42] * 1000

    return datasets


# ===============================================================
# Vérification de la validité
# ===============================================================
def verify_compression(compressor, data):
    """
    Vérifie que decompress(compress(data)) == data
    et que get(i) == data[i] pour des indices aléatoires.
    """
    print(f"  > Vérification pour {compressor.__class__.__name__} ...", end="")
    serialized = compressor.compress(data)
    restored = compressor.__class__.deserialize(serialized)
    result = restored.decompress()

    # Check décompression
    if result != data:
        print("\n    ❌ Erreur : données décompressées différentes !")
        raise AssertionError("Mismatch in decompression")

    # Check get()
    if len(data) > 0:
        for _ in range(10):  # tests aléatoires
            idx = random.randint(0, len(data) - 1)
            if restored.get(idx) != data[idx]:
                print(f"\n    ❌ Erreur get() à l’indice {idx}")
                raise AssertionError("get(i) mismatch")

    print(" ✅ OK")


# ===============================================================
# Lancement complet des benchmarks
# ===============================================================
def benchmark_suite():
    datasets = generate_datasets()
    modes = ["crossing", "nocrossing", "overflow"]

    for name, data in datasets.items():
        print("\n===========================================================")
        print(f" Jeu de données : {name} (n={len(data)})")
        print("===========================================================")

        # Vérification de correction avant benchmark
        for mode in modes:
            compressor = CompressorFactory.create(mode)
            try:
                verify_compression(compressor, data)
            except AssertionError as e:
                print(f"⚠️  Erreur détectée pour {mode} sur dataset {name} : {e}")

        # Benchmark complet
        results = run_benchmarks(
            modes=modes,
            dataset=data,
            bandwidth=10_000_000,   # 10 Mo/s
            latency=0.001,          # 1 ms
            packet_size=1500,       # 1500 bytes
        )

        # Affichage résumé
        print("\n--- Résultats ---")
        for r in results:
            print(
                f"Mode={r['mode']:12s} | "
                f"Tcomp={r['Tcomp']*1000:7.3f} ms | "
                f"Tdecomp={r['Tdecomp']*1000:7.3f} ms | "
                f"Tget={r['Tget']*1e6:7.1f} µs | "
                f"Ratio={r['ratio']:6.2f} | "
                f"Gain={r['gain']*1000:7.3f} ms | "
                f"t*={r['t_star']*1000:7.3f} ms"
            )

    print("\n✅ Tous les tests et benchmarks sont terminés.")


# ===============================================================
# Point d'entrée
# ===============================================================
if __name__ == "__main__":
    random.seed(42)
    np.random.seed(42)
    benchmark_suite()
