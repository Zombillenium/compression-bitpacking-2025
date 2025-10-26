import time
import math
import statistics
import numpy as np
from factory import CompressorFactory


# ===============================================================
# Utility functions for timing and transmission modeling
# ===============================================================
def time_function(func, repeat=10, warmup=3):
    """Run warmup + repeated timing and return mean, std (seconds)."""
    for _ in range(max(0, warmup)):
        func()
    times = []
    for _ in range(max(1, repeat)):
        t0 = time.perf_counter()
        func()
        times.append(time.perf_counter() - t0)
    return statistics.mean(times), (statistics.stdev(times) if len(times) > 1 else 0.0)


def compute_transmission_stats(S_raw, S_cmp, Tcomp, Tdecomp, B, P, t):
    """Return (T_raw, T_cmp, gain, t*) following the transmission model."""
    # Nombre de paquets (latence appliquée par paquet)
    N_raw = math.ceil(S_raw / P) if S_raw > 0 else 0
    N_cmp = math.ceil(S_cmp / P) if S_cmp > 0 else 0

    T_raw = N_raw * t + (S_raw / B if B > 0 else 0.0)
    T_cmp = N_cmp * t + (S_cmp / B if B > 0 else 0.0) + Tcomp + Tdecomp
    gain = T_raw - T_cmp

    if N_raw == N_cmp:
        t_star = float("inf")
    else:
        t_star = (Tcomp + Tdecomp - (S_raw - S_cmp) / B) / (N_raw - N_cmp) if B > 0 else float("inf")

    return {
        "T_raw": T_raw,
        "T_cmp": T_cmp,
        "gain": gain,
        "t_star": t_star,
    }


# ===============================================================
# Benchmark protocol
# ===============================================================
def run_benchmarks(modes, dataset, bandwidth=10_000_000, latency=0.001, packet_size=1500):
    """
    modes: list of mode names ['crossing', 'nocrossing', 'overflow']
    dataset: list[int]
    """
    results = []

    for mode in modes:
        compressor = CompressorFactory.create(mode)
        print(f"\n--- Testing mode {mode} ---")

        # Mesure compression
        Tcomp, _ = time_function(lambda: compressor.compress(dataset))
        serialized = compressor.compress(dataset)
        cmp_obj = compressor.__class__.deserialize(serialized)

        size_cmp = len(serialized)              # bytes
        size_raw = len(dataset) * 4             # bytes (int32)

        # Mesure décompression
        Tdecomp, _ = time_function(lambda: cmp_obj.decompress())

        # Mesure get(): sauter proprement si n == 0
        if cmp_obj.n == 0:
            Tget = 0.0
        else:
            def get_random():
                idx = np.random.randint(0, cmp_obj.n)
                cmp_obj.get(idx)
            Tget, _ = time_function(get_random)

        # Stats de transmission
        stats = compute_transmission_stats(
            S_raw=size_raw,
            S_cmp=size_cmp,
            Tcomp=Tcomp,
            Tdecomp=Tdecomp,
            B=bandwidth,
            P=packet_size,
            t=latency,
        )

        result = {
            "mode": mode,
            "n": len(dataset),
            "k": cmp_obj.k,
            "size_raw": size_raw,
            "size_cmp": size_cmp,
            "ratio": (size_raw / size_cmp) if size_cmp else float("inf"),
            "Tcomp": Tcomp,
            "Tdecomp": Tdecomp,
            "Tget": Tget,
            "T_raw": stats["T_raw"],
            "T_cmp": stats["T_cmp"],
            "gain": stats["gain"],
            "t_star": stats["t_star"],
        }
        results.append(result)

    return results
