"""Reproduce three bounded checks from the AI physics research walkthrough."""

import json
from itertools import product
from math import log, pi, sqrt

import numpy as np
from scipy.linalg import solve_banded
from scipy.optimize import brentq
from scipy.special import eval_legendre, roots_legendre, spherical_jn


def string_profile(n, t):
    distance_to_pole = 1 - np.minimum(np.abs(t), 1.0)
    numerator = 2 * np.sin(n * pi * distance_to_pole / 2) ** 2
    denominator = distance_to_pole * (2 - distance_to_pole)
    return np.divide(numerator, denominator, out=np.zeros_like(t), where=denominator > 0)


def direct_sphere(n, angles, latitude_count, azimuth_count):
    z, weights = roots_legendre(latitude_count)
    azimuth = (2 * pi / azimuth_count) * np.arange(azimuth_count)
    x = np.sqrt(1 - z ** 2)[:, None] * np.cos(azimuth)[None, :]
    fixed = weights * string_profile(n, z)
    values = []
    for angle in angles:
        other_projection = z[:, None] * np.cos(angle) + x * np.sin(angle)
        values.append(2 * pi * np.dot(fixed, string_profile(n, other_projection).mean(axis=1)))
    return np.array(values)


def galerkin_sphere(n, angles, max_degree):
    degree = np.arange(0, max_degree + 1, 2)
    band = np.zeros((3, len(degree)))
    square_up = (degree + 1) * (degree + 2) / ((2 * degree + 1) * (2 * degree + 3))
    square_mid = ((degree + 1) ** 2 / ((2 * degree + 1) * (2 * degree + 3))
                  + degree ** 2 / ((2 * degree + 1) * (2 * degree - 1)))
    band[1] = 2 * (1 - square_mid) / (2 * degree + 1)
    adjacent = -2 * square_up[:-1] / (2 * degree[:-1] + 5)
    band[0, 1:] = adjacent
    band[2, :-1] = adjacent
    rhs = -2 * (-1.0) ** (n + degree // 2) * spherical_jn(degree, n * pi)
    rhs[0] += 2
    coefficients = solve_banded((1, 1), band, rhs)
    angular = eval_legendre(degree[:, None], np.cos(angles)[None, :])
    return 4 * pi * (coefficients ** 2 / (2 * degree + 1)) @ angular


def check_cosmic_strings():
    harmonics = (1, 2, 4, 8, 16, 32, 64)
    angles = np.array([0, 0.01, 0.1, pi / 6, pi / 3, pi / 2, pi - 0.1, pi])
    records = []
    for n in harmonics:
        reference = direct_sphere(n, angles, 384, 768)
        second_grid = direct_sphere(n, angles, 256, 512)
        assert np.all(reference >= 0)
        assert np.allclose(reference[[0, 2]], reference[[7, 6]], rtol=1e-10)
        errors = {}
        for cutoff in (16, 32, 64, 128, 256):
            calculated = galerkin_sphere(n, angles, cutoff)
            errors[cutoff] = float(np.max(np.abs(calculated - reference) / reference))
        grid_error = float(np.max(np.abs(second_grid - reference) / reference))
        assert grid_error < 1e-9 and errors[256] < 1e-8
        records.append({"harmonic": n, "relative_errors_by_degree": errors,
                        "relative_grid_change": grid_error})
    return {"cases": len(harmonics) * len(angles), "angles_radians": angles.tolist(),
            "harmonics": records}


def single_particle_partition(x):
    return (6 * x + 12 * x ** 2 - 2 * x ** 3 + 16 * x ** 1.5) / (1 - x) ** 3


def gapped_wall(u):
    delta = u - 0.5
    return -0.5 * np.log1p(-2 * delta) - delta - delta ** 2


def wall_derivative(u):
    delta = u - 0.5
    return 4 * delta ** 2 / (1 - 2 * delta)


def check_transition():
    x_h = brentq(lambda x: single_particle_partition(x) - 1, 0.01, 0.25, xtol=1e-15)
    assert abs(x_h - (7 - 4 * sqrt(3))) < 1e-14
    beta_free = -log(x_h)
    coefficient = -1.481e-3
    records = []
    for coupling in (0.4, 0.2, 0.1, 0.05):
        b = coefficient * coupling ** 2
        # At coexistence the gapped stationary point has both S(u)=0 and S'(u)=0.
        u = brentq(lambda u: gapped_wall(u) - 0.5 * u * wall_derivative(u) - b * u ** 4,
                   0.5, 0.5 + sqrt(-b), xtol=1e-15)
        mass_squared = -2 * b * u ** 2 - wall_derivative(u) / (2 * u)
        saddle = sqrt(mass_squared / (-2 * b))
        gapped_action = gapped_wall(u) + mass_squared * u ** 2 + b * u ** 4
        saddle_action = mass_squared * saddle ** 2 + b * saddle ** 4
        assert 0 < saddle < 0.5 < u and saddle_action > 0
        assert abs(gapped_action) < 1e-14
        # Independent direct scan of the effective action at coexistence.
        grid = np.linspace(0, 0.999, 10000)
        wall = np.where(grid > 0.5, gapped_wall(grid), 0)
        action = wall + mass_squared * grid ** 2 + b * grid ** 4
        assert action.min() >= -1e-12
        records.append({"lambda": coupling, "gapped_u_at_coexistence": float(u),
                        "mass_squared_over_abs_b": float(mass_squared / (-b)),
                        "unstable_saddle_u": saddle})
    return {"free_x_hagedorn": x_h, "free_T_hagedorn_in_inverse_radius_units": 1 / beta_free,
            "leading_relative_T_shift_per_lambda_squared": -coefficient / (6 * beta_free),
            "coexistence": records}


def thrust(momentum):
    count = len(momentum)
    signs = np.array([[1, *tail] for tail in product((-1, 1), repeat=count - 1)])
    return float(np.linalg.norm(signs @ momentum, axis=1).max()
                 / np.linalg.norm(momentum, axis=1).sum())


def iterative_unfold(detector, response, prior, iterations):
    efficiency = response.sum(axis=0)
    estimate = prior.astype(float)
    for _ in range(iterations):
        refolded = response @ estimate
        estimate *= (response.T @ (detector / refolded)) / efficiency
    return estimate


def relative_l1(actual, expected):
    return float(np.abs(actual - expected).sum() / expected.sum())


def check_thrust_and_unfolding():
    two_jet = [[1, 0, 0], [-1, 0, 0]]
    three_jet = [[1, 0, 0], [-0.5, sqrt(3) / 2, 0], [-0.5, -sqrt(3) / 2, 0]]
    values = [thrust(np.array(event)) for event in (two_jet, three_jet)]
    assert np.allclose(values, [1, 2 / 3], atol=1e-14)

    rng = np.random.default_rng(20261204)
    rotation, _ = np.linalg.qr(rng.normal(size=(3, 3)))
    for _ in range(64):
        parts = rng.normal(size=(5, 3))
        event = np.vstack([parts, -parts.sum(axis=0)])
        original = thrust(event)
        transformed = thrust(3.7 * event[rng.permutation(len(event))] @ rotation)
        assert 0.5 <= original <= 1 and abs(original - transformed) < 1e-14

    nominal = np.array([[0.69, 0.14, 0.02], [0.19, 0.62, 0.10], [0.04, 0.15, 0.77]])
    alternate = np.array([[0.63, 0.20, 0.02], [0.25, 0.56, 0.15], [0.04, 0.15, 0.72]])
    truth = np.array([1200, 3000, 5800])
    detector = nominal @ truth
    prior = np.full(3, truth.mean())
    assert np.allclose(nominal.sum(axis=0), alternate.sum(axis=0))
    records = {}
    for name, response in (("correct_response", nominal), ("incorrect_response", alternate)):
        records[name] = []
        for iterations in (4, 20, 200):
            unfolded = iterative_unfold(detector, response, prior, iterations)
            records[name].append({"iterations": iterations,
                                  "integrated_truth_relative_L1": relative_l1(unfolded, truth),
                                  "integrated_refold_relative_L1": relative_l1(response @ unfolded, detector),
                                  "unfolded_counts": unfolded.tolist()})
    assert records["correct_response"][-1]["integrated_truth_relative_L1"] < 1e-10
    wrong = records["incorrect_response"][-1]
    assert wrong["integrated_refold_relative_L1"] < 1e-10 < wrong["integrated_truth_relative_L1"]
    return {"two_jet_and_symmetric_three_jet_thrust": values, "invariance_cases": 64,
            "synthetic_detector_counts": detector.tolist(), "unfolding": records}


if __name__ == "__main__":
    print(json.dumps({"cosmic_strings": check_cosmic_strings(),
                      "phase_transition": check_transition(),
                      "thrust_and_unfolding": check_thrust_and_unfolding()}, indent=2))
