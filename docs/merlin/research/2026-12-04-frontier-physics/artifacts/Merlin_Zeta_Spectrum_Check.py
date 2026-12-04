"""Compare zeta zeros with random-matrix spacings and the explicit formula."""

import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
from urllib.request import urlopen

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.special import digamma


ZERO_URL = "https://www-users.cse.umn.edu/~odlyzko/zeta_tables/zeros1"
ZERO_SHA256 = "3436c916a7878261ac183fd7b9448c9a4736b8bbccf1356874a6ce1788541632"
INDEX_WINDOWS = [(0, 20000), (40000, 60000), (80000, 100000)]
HEIGHTS = [5000, 25000, 65000]
SIGMA = 180
WINDOW_RADII = 7
SEED = 20261204
SHUFFLES = 64


def load_zeros(path):
    if path is None:
        with urlopen(ZERO_URL, timeout=30) as response:
            raw = response.read(2_000_001)
    else:
        raw = path.read_bytes()
    if sha256(raw).hexdigest() != ZERO_SHA256:
        raise ValueError("Expected the pinned Odlyzko zeros1 table.")
    zeros = np.loadtxt(io.BytesIO(raw))
    if zeros.shape != (100000,) or not np.all(np.diff(zeros) > 0):
        raise ValueError("Expected 100,000 distinct increasing ordinates.")
    return zeros


def adjacent_ratios(levels):
    gaps = np.diff(levels)
    return np.minimum(gaps[1:], gaps[:-1]) / np.maximum(gaps[1:], gaps[:-1])


def empirical_cdf(samples, grid):
    return np.searchsorted(np.sort(samples), grid, side="right") / len(samples)


def gap_comparison(zeros, rng):
    observed_groups = [adjacent_ratios(zeros[start:stop]) for start, stop in INDEX_WINDOWS]
    observed = np.concatenate(observed_groups)
    gue_samples = []
    matrix_size = 96
    matrix_count = 128
    for _ in range(matrix_count):
        random = rng.standard_normal((matrix_size, matrix_size))
        random = random + 1j * rng.standard_normal((matrix_size, matrix_size))
        hermitian = (random + random.conj().T) / (2 * np.sqrt(matrix_size))
        central_levels = np.linalg.eigvalsh(hermitian)[16:80]
        gue_samples.append(adjacent_ratios(central_levels))
    gue = np.concatenate(gue_samples)

    grid = np.linspace(0, 1, 1001)
    observed_cdf = empirical_cdf(observed, grid)
    gue_cdf = empirical_cdf(gue, grid)
    poisson_cdf = 2 * grid / (1 + grid)
    gue_distance = float(np.max(np.abs(observed_cdf - gue_cdf)))
    poisson_distance = float(np.max(np.abs(observed_cdf - poisson_cdf)))
    metrics = {
        "zero_ratio_count": len(observed), "zero_mean_ratio": float(observed.mean()),
        "zero_means_by_index_block": [float(group.mean()) for group in observed_groups],
        "gue_matrix_count": matrix_count, "gue_matrix_size": matrix_size,
        "gue_ratio_count": len(gue), "gue_mean_ratio": float(gue.mean()),
        "poisson_mean_ratio": float(2 * np.log(2) - 1),
        "grid_cdf_distance_gue": gue_distance, "grid_cdf_distance_poisson": poisson_distance,
    }
    return metrics, (grid, observed_cdf, gue_cdf, poisson_cdf)


def von_mangoldt(maximum):
    values = np.zeros(maximum + 1)
    for prime in range(2, maximum + 1):
        if any(prime % divisor == 0 for divisor in range(2, int(prime ** 0.5) + 1)):
            continue
        power = prime
        while power <= maximum:
            values[power] = np.log(prime)
            power *= prime
    return values


def smooth_count(energy):
    scaled = energy / (2 * np.pi)
    return scaled * (np.log(scaled) - 1) + 7 / 8


def inverse_smooth_count(count, initial):
    energy = initial.copy()
    for _ in range(5):
        derivative = np.log(energy / (2 * np.pi)) / (2 * np.pi)
        energy -= (smooth_count(energy) - count) / derivative
    if not np.allclose(smooth_count(energy), count, atol=5e-9, rtol=0):
        raise RuntimeError("Smooth counting inverse did not converge.")
    return energy


def gaussian_weight(energy, center):
    return np.exp(-0.5 * ((energy - center) / SIGMA) ** 2)


def smooth_trace(frequencies, center, grid_size):
    radius = WINDOW_RADII * SIGMA
    energy = np.linspace(center - radius, center + radius, grid_size)
    density = (digamma(0.25 + 0.5j * energy).real - np.log(np.pi)) / (2 * np.pi)
    weight = gaussian_weight(energy, center) * density
    cosine = np.cos(energy[:, None] * frequencies)
    return np.trapezoid(weight[:, None] * cosine, energy, axis=0)


def measured_trace(energy, frequencies, center, background):
    terms = np.cos(energy[:, None] * frequencies)
    return (gaussian_weight(energy, center) @ terms - background) * np.sqrt(2 * np.pi) / SIGMA


def prime_comparison(zeros, rng):
    integers = np.arange(2, 32)
    frequencies = np.log(integers)
    predicted = -von_mangoldt(31)[integers] / np.sqrt(integers)
    prime_powers = predicted < 0
    observations, controls, records = [], [], []

    for center in HEIGHTS:
        radius = WINDOW_RADII * SIGMA
        levels = zeros[(zeros >= center - radius) & (zeros <= center + radius)]
        if not (zeros[0] < center - radius < center + radius < zeros[-1]):
            raise RuntimeError("The source table does not cover the window.")
        background = smooth_trace(frequencies, center, 16385)
        background_delta = np.max(np.abs(background - smooth_trace(frequencies, center, 8193)))
        measured = measured_trace(levels, frequencies, center, background)

        unfolded = smooth_count(levels)
        gaps = np.diff(unfolded)
        remixed = []
        for _ in range(SHUFFLES):
            count = unfolded[0] + np.r_[0, np.cumsum(rng.permutation(gaps))]
            shuffled = inverse_smooth_count(count, levels)
            remixed.append(measured_trace(shuffled, frequencies, center, background))
        remixed = np.array(remixed)
        errors = np.max(np.abs(remixed - predicted), axis=1)
        residual = measured - predicted
        records.append({
            "center": center, "zeros_in_window": len(levels),
            "rmse": float(np.sqrt(np.mean(residual ** 2))),
            "max_absolute_error": float(np.max(np.abs(residual))),
            "largest_non_prime_power_amplitude": float(np.max(np.abs(measured[~prime_powers]))),
            "negative_prime_power_signs": int(np.count_nonzero(measured[prime_powers] < 0)),
            "prime_power_count": int(np.count_nonzero(prime_powers)),
            "shuffle_median_max_error": float(np.median(errors)),
            "shuffles_meeting_0_005_max_error": int(np.count_nonzero(errors <= 0.005)),
            "background_grid_max_delta": float(background_delta),
        })
        observations.append(measured)
        controls.append(remixed)

    return records, (integers, predicted, np.array(observations), np.concatenate(controls))


def plot_results(gap_data, prime_data, output):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.labelcolor": "#17283b", "xtick.color": "#31435a",
                         "ytick.color": "#31435a", "axes.edgecolor": "#c2cbd5",
                         "text.color": "#17283b", "savefig.facecolor": "white"})
    figure, (gaps, primes) = plt.subplots(2, 1, figsize=(9, 8), layout="constrained")
    figure.suptitle("Two fingerprints of the Riemann zeta zeros", x=0.065, ha="left",
                    fontsize=19, fontweight="bold", color="#132b44")

    grid, observed, gue, poisson = gap_data
    gaps.plot(grid, poisson, color="#9b6639", linestyle=":", linewidth=2.4, label="Poisson")
    gaps.plot(grid, gue, color="#153d70", linewidth=4, alpha=0.35, label="GUE matrices")
    gaps.plot(grid, observed, color="#167873", linewidth=1.8, label="Zeta zeros")
    gaps.set(xlabel="Smaller adjacent gap / larger gap", ylabel="Cumulative fraction",
             xlim=(0, 1), ylim=(0, 1))
    gaps.set_title("Adjacent spacings", loc="left", fontweight="bold")
    gaps.grid(axis="both", alpha=0.16)
    gaps.legend(loc="upper left", frameon=False)

    integers, predicted, observations, controls = prime_data
    low, high = np.percentile(controls, [5, 95], axis=0)
    primes.vlines(integers, low, high, color="#cbd4dd", linewidth=2.4,
                  label="Shuffled gaps (central 90%)")
    primes.axhline(0, color="#a4b0bd", linewidth=0.9)
    primes.scatter(integers, predicted, s=50, color="#173e70", marker="+", linewidths=1.8,
                   label="Prime-only prediction", zorder=3)
    primes.scatter(integers, observations[0], s=42, facecolors="none", edgecolors="#167873",
                   linewidths=1.25, label="Zeta trace (height 5,000)", zorder=4)
    primes.set(xlabel=r"Integer $n$ at trace frequency $\log n$", ylabel="Normalized cosine trace",
               xlim=(1.3, 31.7), xticks=[2, 5, 10, 15, 20, 25, 30])
    primes.set_title("Prime-power frequencies", loc="left", fontweight="bold")
    primes.grid(axis="y", alpha=0.16)
    primes.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3,
                  frameon=False, fontsize=10)
    figure.savefig(output, dpi=180)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zeros", type=Path, help="Use a local copy of Odlyzko's zeros1 table")
    parser.add_argument("--figure", type=Path, default=Path("Merlin_Zeta_Spectrum.png"))
    args = parser.parse_args()
    zeros = load_zeros(args.zeros)
    gap_seed, prime_seed = np.random.SeedSequence(SEED).spawn(2)
    gap_metrics, gaps = gap_comparison(zeros, np.random.default_rng(gap_seed))
    prime_metrics, prime_data = prime_comparison(zeros, np.random.default_rng(prime_seed))
    plot_results(gaps, prime_data, args.figure)
    print(json.dumps({"data_sha256": ZERO_SHA256, "random_seed": SEED, "gap_metrics": gap_metrics,
                      "prime_window_sigma": SIGMA, "window_radii": WINDOW_RADII,
                      "shuffles_per_window": SHUFFLES, "prime_metrics": prime_metrics}, indent=2))


if __name__ == "__main__":
    main()
