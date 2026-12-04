"""Reproduce the planar checks from the Merlin tensor geometry walkthrough."""

from itertools import combinations, product
from math import comb, cos, dist, fsum, isclose, pi, sin, sqrt


def turn(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def half_perimeter(points):
    """Return the planar normalized mean width, including degenerate hulls."""
    ordered = sorted(set(points))
    assert ordered
    if len(ordered) == 1:
        return 0.0

    chains = []
    for traversal in (ordered, reversed(ordered)):
        chain = []
        for point in traversal:
            while len(chain) >= 2 and turn(chain[-2], chain[-1], point) <= 0:
                chain.pop()
            chain.append(point)
        chains.append(chain[:-1])
    hull = chains[0] + chains[1]
    return fsum(dist(a, b) for a, b in zip(hull, hull[1:] + hull[:1])) / 2


def projection_width(points, directions):
    """Approximate the direction integral without constructing a hull."""
    spans = []
    for ux, uy in directions:
        heights = [ux * x + uy * y for x, y in points]
        spans.append(max(heights) - min(heights))
    return (pi / 2) * fsum(spans) / len(directions)


def check_examples():
    triangle = [(0, 0), (3, 0), (0, 4)]
    square = [(0, 0), (1, 0), (1, 1), (0, 1)]
    cases = [
        ([(0, 0)], 0.0),
        ([(0, 0), (1, 0), (2, 0)], 2.0),
        (triangle, 6.0),
        (square, 2.0),
        (square + [(0.5, 0.5)], 2.0),
        (square + [(2, 0.5)], 2.0 + (sqrt(5) - 1) / 2),
    ]
    for sites, expected in cases:
        assert isclose(half_perimeter(sites), expected, abs_tol=1e-12)

    lengths = sorted(dist(a, b) for a, b in combinations(triangle, 2))
    assert sum(lengths) == 12.0 and sum(lengths[:2]) == 7.0
    rank_u = (2, 1)
    rank_v = (1, 2)
    averaged_on_sum = sqrt((rank_u[0] + rank_v[0]) * (rank_u[1] + rank_v[1]))
    sum_of_averages = sqrt(rank_u[0] * rank_u[1]) + sqrt(rank_v[0] * rank_v[1])
    assert averaged_on_sum == 3.0 and sum_of_averages < averaged_on_sum
    print("Triangle: common=6, independent=12, cheapest tree on the terminals=7")
    print(f"Square additions: center=0, exterior={(sqrt(5) - 1) / 2:.12f}")
    print("Averaged log rank: direct sum gives 3 while additivity would give 2√2")


def check_phase_metric():
    # The character and its quarter-turn are the two existing phase readings.
    character = (0, 1, 0, -1)
    readings = [(character[r], character[(r + 1) % 4]) for r in range(4)]
    assert len(set(readings)) == 4

    def arc_squared(a, b):
        gap = abs(a - b)
        return min(gap, 4 - gap) ** 2

    def chord_squared(a, b):
        return sum((x - y) ** 2 for x, y in zip(readings[a], readings[b]))

    adjacent = [(0, 1), (1, 2), (2, 3), (3, 0)]
    opposite = [(0, 2), (1, 3)]
    arc = (sum(arc_squared(*p) for p in opposite), sum(arc_squared(*p) for p in adjacent))
    chord = (sum(chord_squared(*p) for p in opposite), sum(chord_squared(*p) for p in adjacent))
    assert arc == (8, 4) and chord == (8, 8)
    print(f"Phase squared diagonals vs sides: shortest arc {arc}, chord {chord}")


def cheapest_multicast_tree(terminals, edges):
    """Find the minimum number of links connecting terminals on a unit grid."""
    for link_count in range(len(edges) + 1):
        for links in combinations(edges, link_count):
            reached = {terminals[0]}
            frontier = list(reached)
            while frontier:
                site = frontier.pop()
                for a, b in links:
                    if site == a and b not in reached:
                        reached.add(b)
                        frontier.append(b)
                    if site == b and a not in reached:
                        reached.add(a)
                        frontier.append(a)
            if reached.issuperset(terminals):
                return link_count
    raise ValueError("The terminals cannot be connected")


def terminal_graph_diameter(terminals, edges):
    """Return the largest shortest-path distance between two terminals."""
    diameter = 0
    for start in terminals:
        distances = {start: 0}
        frontier = [start]
        for site in frontier:
            for a, b in edges:
                for endpoint, neighbor in ((a, b), (b, a)):
                    if endpoint == site and neighbor not in distances:
                        distances[neighbor] = distances[site] + 1
                        frontier.append(neighbor)
        diameter = max(diameter, *(distances[terminal] for terminal in terminals))
    return diameter


def check_multicast():
    a, b, c, d = (0, 0), (1, 0), (1, 1), (0, 1)
    e, f = (-1, 0), (-1, 1)
    terminals = [a, b, c, d]
    perimeter = [(a, b), (b, c), (c, d), (d, a)]
    detour = [(a, b), (b, c), (a, e), (e, f), (f, d)]
    assert all(dist(u, v) == 1 for u, v in perimeter + detour)
    layouts = [perimeter, detour]
    exact_costs = [cheapest_multicast_tree(terminals, edges) for edges in layouts]
    graph_bounds = [terminal_graph_diameter(terminals, edges) for edges in layouts]
    assert half_perimeter(terminals) == 2.0 and exact_costs == [3, 5]
    assert graph_bounds == [2, 5]
    print("Square multicast: invariant=2, cheapest perimeter tree=3, cheapest detour tree=5")
    print("Graph shortest-path diameter: perimeter=2, detour=5")


def check_grid():
    # Entire 3x3 integer grid, every nonempty subset, 2,048 midpoint directions.
    grid = list(product(range(3), repeat=2))
    direction_count = 2048
    angles = [pi * (i + 0.5) / direction_count for i in range(direction_count)]
    directions = [(cos(angle), sin(angle)) for angle in angles]
    masks = range(1, 1 << len(grid))
    widths = {mask: half_perimeter([p for i, p in enumerate(grid) if mask & (1 << i)])
              for mask in masks}
    max_error = max(abs(widths[mask] - projection_width(
        [p for i, p in enumerate(grid) if mask & (1 << i)], directions)) for mask in masks)
    assert max_error < 1e-5

    monotonic_checks = submodular_checks = 0
    for a in masks:
        for i in range(len(grid)):
            bit = 1 << i
            if not a & bit:
                assert widths[a | bit] >= widths[a] - 1e-12
                monotonic_checks += 1
        for b in range(a + 1, len(masks) + 1):
            if a & b:
                assert widths[a] + widths[b] + 1e-12 >= widths[a | b] + widths[a & b]
                submodular_checks += 1
    point_count = len(grid)
    disjoint_pairs = (3 ** point_count - 2 * 2 ** point_count + 1) // 2
    assert monotonic_checks == point_count * (2 ** (point_count - 1) - 1)
    assert submodular_checks == comb(len(masks), 2) - disjoint_pairs
    print(f"Grid: {len(masks)} subsets, {direction_count} directions, max error {max_error:.3g}")
    print(f"Grid: {monotonic_checks} one-site additions, {submodular_checks} intersecting pairs")


if __name__ == "__main__":
    check_examples()
    check_phase_metric()
    check_multicast()
    check_grid()
