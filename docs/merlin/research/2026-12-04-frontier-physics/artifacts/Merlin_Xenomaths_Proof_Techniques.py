"""Reproduce the finite checks in Merlin_Xenomaths_Proof_Techniques.md."""

from bisect import bisect_left
from collections import deque
from fractions import Fraction
from functools import lru_cache
from itertools import combinations, product
import json


def norm_squared(point):
    return sum(value * value for value in point)


def walk_peak(vectors, signs):
    current = (0, 0)
    peak = 0
    for (x, y), sign in zip(vectors, signs, strict=True):
        current = (current[0] + sign * x, current[1] + sign * y)
        peak = max(peak, norm_squared(current))
    return peak


def optimal_peak(vectors, greedy_only=False):
    states = {(0, 0): 0}
    for vx, vy in vectors:
        next_states = {}
        for (x, y), peak in states.items():
            candidates = [(x + vx, y + vy), (x - vx, y - vy)]
            norms = [norm_squared(point) for point in candidates]
            for point, squared in zip(candidates, norms):
                if greedy_only and squared > min(norms):
                    continue
                candidate_peak = max(peak, squared)
                next_states[point] = min(next_states.get(point, candidate_peak), candidate_peak)
        states = next_states
    return min(states.values())


def check_prefixes():
    # Opposite vectors are equivalent by flipping the corresponding signing choice.
    alphabet = [(1, 0), (0, 1), (1, 1), (1, -1), (2, 0), (0, 2),
                (2, 1), (1, 2), (2, -1), (1, -2), (2, 2), (2, -2)]
    checked = misses = strict_misses = 0
    first_miss = None
    for length in range(1, 5):
        for vectors in product(alphabet, repeat=length):
            exact = min(walk_peak(vectors, signs) for signs in product((-1, 1), repeat=length))
            assert optimal_peak(vectors) == exact
            greedy = optimal_peak(vectors, greedy_only=True)
            if greedy > exact:
                misses += 1
                if not first_miss:
                    first_miss = {"vectors": vectors, "optimal": exact, "greedy": greedy,
                                  "winning_signs": next(
                                      signs for signs in product((-1, 1), repeat=length)
                                      if walk_peak(vectors, signs) == exact)}
                if len(set(vectors)) == length:
                    strict_misses += 1
            checked += 1
    assert checked == 22620 and first_miss
    return {"sequences": checked, "best_tie_greedy_misses": misses,
            "misses_with_distinct_vectors": strict_misses, "first_witness": first_miss}


def distance_table(vertex_count, edges):
    graph = [[] for _ in range(vertex_count)]
    for start, end in edges:
        graph[start].append(end)
        graph[end].append(start)
    result = []
    for start in range(vertex_count):
        distances = {start: 0}
        queue = deque([start])
        while queue:
            site = queue.popleft()
            for neighbor in graph[site]:
                if neighbor not in distances:
                    distances[neighbor] = distances[site] + 1
                    queue.append(neighbor)
        assert len(distances) == vertex_count
        result.append(distances)
    return result


def midpoint(left, right):
    combined = {key: left.get(key, 0) + right.get(key, 0) for key in left.keys() | right.keys()}
    assert all(value % 2 == 0 for value in combined.values())
    return {key: value // 2 for key, value in combined.items() if value}


def squared_distance(left, right):
    return sum((left.get(key, 0) - right.get(key, 0)) ** 2 for key in left.keys() | right.keys())


def check_diamond(depth):
    # All coordinates and final graph distances use the same 2**depth scale.
    vectors = [{}, {0: 2 ** depth}]
    stages = [[(0, 1)]]
    diamonds = []
    for stage in range(1, depth + 1):
        children = []
        stage_diamonds = []
        for start, end in stages[-1]:
            first = len(vectors)
            second = first + 1
            center = midpoint(vectors[start], vectors[end])
            offset = 2 ** (depth - stage)
            vectors.extend(({**center, first: offset}, {**center, first: -offset}))
            children.extend(((start, first), (first, end), (start, second), (second, end)))
            stage_diamonds.append((start, first, end, second))
        stages.append(children)
        diamonds.append(stage_diamonds)

    distances = distance_table(len(vectors), stages[-1])
    for stage, edges in enumerate(stages):
        length = 2 ** (depth - stage)
        assert all(distances[a][b] == length for a, b in edges)
        total = sum(squared_distance(vectors[a], vectors[b]) for a, b in edges)
        assert total == (stage + 1) * 4 ** depth
    for stage, entries in enumerate(diamonds):
        assert all(distances[u][v] == 2 ** (depth - stage) for _, u, _, v in entries)

    ratios = [(Fraction(squared_distance(vectors[a], vectors[b]), distances[a][b] ** 2), a, b)
              for a, b in combinations(range(len(vectors)), 2)]
    smallest, a, b = min(ratios)
    largest = max(ratios)[0]
    assert largest == depth + 1
    return {"depth": depth, "vertices": len(vectors), "pairs": len(ratios),
            "distortion_lower_bound_squared": depth + 1,
            "lift_min_ratio_squared": str(smallest), "lift_worst_pair": [a, b],
            "lift_worst_pair_graph_distance": str(Fraction(distances[a][b], 2 ** depth)),
            "lift_worst_pair_euclidean_distance_squared": str(
                Fraction(squared_distance(vectors[a], vectors[b]), 4 ** depth)),
            "lift_distortion_squared": str(largest / smallest)}


@lru_cache(maxsize=None)
def restricted_values(base, digits, cutoff):
    values = [0]
    place = 1
    while place < cutoff:
        values = [value + digit * place for value in values for digit in digits
                  if value + digit * place < cutoff]
        place *= base
    return values


def sumset_count(first_base, first_digits, second_base, second_digits, cutoff):
    left = restricted_values(first_base, first_digits, cutoff)
    right = restricted_values(second_base, second_digits, cutoff)
    return len({a + b for a in left for b in right if a + b < cutoff})


def density_certificate(r, digits, s, other, k, m, n):
    first, second = r ** k, s ** m
    scale = min(first, second)
    low_digits = max(digits) * (first - 1) // (r - 1)
    low_digits += max(other) * (second - 1) // (s - 1)
    remainder_count = abs(first - second) * (n - 1) + low_digits + 1
    return scale, remainder_count


def check_density():
    cases = losses = 0
    for r, s in ((3, 4), (4, 5), (3, 3), (5, 3)):
        for d, e in product(((0, 1), (0, 2)), repeat=2):
            for k, m, n in product(range(1, 5), range(1, 5), (1, 2, 3, 5, 11)):
                small = sumset_count(r, d, s, e, n)
                scale, bound = density_certificate(r, d, s, e, k, m, n)
                large = sumset_count(r, d, s, e, scale * n)
                assert large <= small * bound
                losses += bound < scale
                cases += 1

    assert cases == 1280
    digits = (0, 1)
    small_cutoff = 3
    scale, remainder_count = density_certificate(3, digits, 4, digits, 5, 4, small_cutoff)
    before = sumset_count(3, digits, 4, digits, small_cutoff)
    after = sumset_count(3, digits, 4, digits, small_cutoff * scale)
    assert after <= before * remainder_count and remainder_count < scale

    assert all(sumset_count(3, digits, 3, digits, n) == n for n in range(1, 100))
    large_pairs = {}
    powers_of_four = [4 ** m for m in range(801)]
    nearby = []
    for k in range(1, 1001):
        position = bisect_left(powers_of_four, 3 ** k)
        nearby.extend((k, m) for m in (position - 1, position) if 1 <= m < len(powers_of_four))
    for n in (1, 11, 1000, 1_000_000):
        for k, m in sorted(nearby, key=sum):
            scale, bound = density_certificate(3, digits, 4, digits, k, m, n)
            if bound * 10 <= scale * 9:
                large_pairs[n] = {"exponents": [k, m], "factor_upper_bound": float(Fraction(bound, scale))}
                break
        else:
            large_pairs[n] = None
    return {"finite_checks": cases, "strict_contraction_certificates": losses,
            "erdos_example": {"before": [before, small_cutoff],
                              "after": [after, small_cutoff * 243],
                              "factor_bound": str(Fraction(remainder_count, 243))},
            "boundary_full_density_cutoffs": 99,
            "other_scale_search": large_pairs}


if __name__ == "__main__":
    print(json.dumps({"prefix": check_prefixes(),
                      "diamonds": [check_diamond(depth) for depth in range(5)],
                      "sumsets": check_density()}, indent=2))
