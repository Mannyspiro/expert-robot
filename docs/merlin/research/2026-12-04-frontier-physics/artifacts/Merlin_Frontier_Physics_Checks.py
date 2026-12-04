"""Bounded checks for three late-November and December 2026 physics preprints."""

from itertools import combinations
import json
from math import exp, pi, sqrt

import numpy as np
import sympy as sp
from scipy.integrate import quad, solve_ivp
from scipy.linalg import eigvalsh
from scipy.special import erfi


def expanding_cone_clock(focusing_density):
    # rho is the area radius and the target radius is one.
    def rhs(_affine, y):
        radius, velocity = y
        return velocity, -focusing_density(radius) * velocity ** 2

    def target(_affine, y):
        return y[0] - 1.0

    target.terminal = True
    target.direction = 1
    answer = solve_ivp(rhs, (0, 8.0), (0.0, 1.0), events=target,
                       rtol=5e-12, atol=5e-13, max_step=0.02)
    if len(answer.t_events[0]) != 1:
        raise RuntimeError("The expanding solution did not reach area radius one.")
    return float(answer.t_events[0][0]), float(answer.y_events[0][0, 1])


def check_null_cone():
    records = []
    max_difference = 0.0
    for slope in (0.0, 0.25, 0.5, 1.0, 1.5, 2.0):
        density = lambda v: slope ** 2 * v
        integral = quad(lambda v: exp(slope ** 2 * v ** 2 / 2), 0, 1, epsabs=1e-12)[0]
        exact = sqrt(pi / 2) * erfi(slope / sqrt(2)) / slope if slope else 1.0
        affine, velocity = expanding_cone_clock(density)
        assert abs(integral - exact) < 1e-12 and abs(velocity - exp(-slope ** 2 / 2)) < 1e-10
        max_difference = max(max_difference, abs(affine - exact))
        records.append({"area_coordinate_shear_slope": slope,
                        "normalized_clock": affine, "terminal_expansion_speed": velocity})

    pulses = []
    strength = 0.6
    for lo, hi in ((0.10, 0.30), (0.65, 0.85)):
        width = hi - lo

        def pulse_density(v):
            x = (v - lo) / width
            return strength * 6 * x * (1 - x) / width if 0 < x < 1 else 0.0

        def integrated_pulse(v):
            x = min(1.0, max(0.0, (v - lo) / width))
            return strength * (3 * x ** 2 - 2 * x ** 3)

        integral = quad(lambda v: exp(integrated_pulse(v)), 0, 1, points=[lo, hi])[0]
        affine, velocity = expanding_cone_clock(pulse_density)
        max_difference = max(max_difference, abs(affine - integral))
        assert abs(velocity - exp(-strength)) < 1e-9
        pulses.append({"pulse_range": [lo, hi], "normalized_clock": affine,
                       "terminal_expansion_speed": velocity})
    assert pulses[0]["normalized_clock"] > pulses[1]["normalized_clock"]
    assert max_difference < 1e-8

    # A different profile, linear in affine time, can turn before the target cut.
    affine_slope = 1.5
    turning_time = pi / (2 * affine_slope)
    turning = solve_ivp(lambda _t, y: (y[1], -affine_slope ** 2 * y[0]),
                        (0, turning_time), (0, 1), rtol=2e-12, atol=1e-13)
    assert abs(turning.y[0, -1] - 1 / affine_slope) < 1e-11
    return {"smooth_profile_cases": records, "equal_strength_pulses": pulses,
            "largest_clock_disagreement": max_difference,
            "turning_affine_time": turning_time, "turning_radius": float(turning.y[0, -1])}


def sector_bases(sites):
    result = []
    for particles in range(sites + 1):
        configs = list(combinations(range(sites), particles))
        index = {config: i for i, config in enumerate(configs)}
        hops = np.zeros((len(configs), len(configs)))
        occupations = np.zeros((len(configs), sites), dtype=int)
        pairs = np.zeros((len(configs), sites - 1), dtype=int)
        for i, config in enumerate(configs):
            occupations[i, list(config)] = 1
            for left, right in combinations(config, 2):
                pairs[i, right - left - 1] += 1
            for site in config:
                destination = site + 1
                if destination < sites and destination not in config:
                    updated = tuple(sorted((set(config) - {site}) | {destination}))
                    j = index[updated]
                    hops[i, j] = hops[j, i] = -1
        result.append((configs, occupations, pairs, hops))
    return result


def sector_energies(bases, external, interaction, spacing):
    energies = []
    for n, (_configs, occupations, pairs, hops) in enumerate(bases):
        diagonal = 2 * n / spacing ** 2 + occupations @ external + pairs @ interaction
        hamiltonian = np.diag(diagonal) + hops / spacing ** 2
        energies.append(float(eigvalsh(hamiltonian, subset_by_index=[0, 0])[0]))
    return np.array(energies)


def check_fermions():
    rng = np.random.default_rng(20261204)
    sites = 8
    bases = sector_bases(sites)
    cases = 0
    smallest_second_difference = float("inf")
    for spacing in (0.5, 1.0):
        radii = spacing * np.arange(1, sites)
        interactions = (np.zeros(sites - 1), 1 / (1 + radii),
                        2 * np.exp(-radii), np.maximum(0.0, 3 - radii) ** 2)
        for _ in range(16):
            external = rng.normal(0, 3, sites)
            for profile in interactions:
                energies = sector_energies(bases, external, profile, spacing)
                gap = float(np.min(np.diff(energies, n=2)))
                assert gap >= -1e-10
                smallest_second_difference = min(smallest_second_difference, gap)
                if not np.any(profile):
                    one_body = np.diag(2 / spacing ** 2 + external) + bases[1][3] / spacing ** 2
                    assert np.allclose(energies, np.r_[0, np.linalg.eigvalsh(one_body).cumsum()],
                                       atol=1e-11)
                cases += 1

    def pair_energy(config, weights):
        return sum(weights[b - a - 1] for a, b in combinations(config, 2))

    pairs_checked = 0
    convex = [max(0, 4 - d) ** 2 for d in range(1, sites)]
    for n in range(1, sites):
        for a in bases[n - 1][0]:
            for b in bases[n + 1][0]:
                ordered = sorted(a + b)
                assert pair_energy(a, convex) + pair_energy(b, convex) >= (
                    pair_energy(ordered[::2], convex) + pair_energy(ordered[1::2], convex))
                pairs_checked += 1
    assert pairs_checked == 8008

    shoulder = np.array([int(d <= 2) for d in range(1, sites)])
    a, b = (0, 3), (1, 2, 4, 5)
    ordered = sorted(a + b)
    before = pair_energy(a, shoulder) + pair_energy(b, shoulder)
    after = pair_energy(ordered[::2], shoulder) + pair_energy(ordered[1::2], shoulder)
    assert (before, after) == (3, 4)
    # Retain nonzero hopping but strengthen the nonconvex shoulder and external potential.
    external = np.array([1, 0, -4, -3, -2, -1, 2, 3])
    classical = [int(np.min(bases[n][1] @ external + 5 * (bases[n][2] @ shoulder)))
                 for n in (2, 3, 4)]
    assert classical == [-5, 0, 4]
    energies = sector_energies(bases, 20 * external, 100 * shoulder, 1.0)
    gap = float(energies[4] + energies[2] - 2 * energies[3])
    assert gap < -1.0
    return {"valid_profiles_and_potential_cases": cases, "sector_second_differences": 7 * cases,
            "minimum_second_difference": smallest_second_difference,
            "midpoint_inequalities_checked": pairs_checked,
            "shoulder_midpoint_energy_before_and_after": [int(before), int(after)],
            "unscaled_classical_minima_in_sectors_2_3_4": classical,
            "exact_second_difference_upper_bound": -8,
            "shoulder_E2_E3_E4": energies[2:5].tolist(), "shoulder_second_difference_at_n3": gap}


def check_unread_measurement():
    x = sp.symbols("x", real=True)
    cosine = (1 - x ** 2) / (1 + x ** 2)
    sine = 2 * x / (1 + x ** 2)
    no_jump = sp.diag(1, cosine)
    jump = sp.Matrix([[0, sine], [0, 0]])
    identity = sp.eye(2)

    def reduced_bob(matrix):
        return (matrix[:2, :2] + matrix[2:, 2:]).applyfunc(sp.simplify)

    assert (no_jump.H * no_jump + jump.H * jump - identity).applyfunc(sp.simplify).is_zero_matrix
    bell = sp.Matrix([1, 0, 0, 1]) / sp.sqrt(2)
    rho = bell * bell.H
    branches = []
    for kraus in (no_jump, jump):
        local_map = sp.kronecker_product(kraus, identity)
        branches.append(local_map * rho * local_map.H)
    assert reduced_bob(sum(branches, sp.zeros(4))) == reduced_bob(rho) == identity / 2

    # x=1/2 gives exact rational amplitudes and a nonzero jump probability.
    selected = branches[1].subs(x, sp.Rational(1, 2))
    probability = sp.trace(selected)
    conditional = reduced_bob(selected) / probability
    assert probability == sp.Rational(8, 25) and conditional == sp.diag(0, 1)
    assert sp.trace(branches[1].subs(x, 0)) == 0
    return {"unread_Bob_state_diagonal": ["1/2", "1/2"],
            "selected_jump_probability_for_x_half": str(probability),
            "conditional_Bob_state_diagonal": ["0", "1"],
            "zero_probability_branch_at_x_zero": True}


if __name__ == "__main__":
    print(json.dumps({"null_cone": check_null_cone(),
                      "fermions": check_fermions(),
                      "unread_measurement": check_unread_measurement()}, indent=2))
