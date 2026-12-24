"""Exact FPT decision algorithm for constrained edge coverage by walks."""

from collections import defaultdict
from collections.abc import Iterable
from functools import cache
from itertools import chain
from typing import NamedTuple

from ._constraint_product import ProductVertex, build_product
from ._graph import (
    GraphInput, Node, Pair, condense, normalize_graph, reachable, reverse_edges,
    validate_pairs,
)
from ._profile_cover import cover_profile


class _Walk(NamedTuple):
    end: ProductVertex
    visits: tuple[int, ...]


def _original_edge(start, end):
    return start[0], end[0]


def _profiles(graph, marks):
    """Partition unmarked vertices by which marks can precede and follow them."""
    ordinary = {
        node: tuple(successor for successor in successors if successor not in marks)
        for node, successors in graph.items()
        if node not in marks
    }
    backward = reverse_edges(ordinary)
    graph_backward = reverse_edges(graph)
    entries = dict.fromkeys(ordinary, 0)
    exits = dict.fromkeys(ordinary, 0)
    for index, mark in enumerate(marks):
        bit = 1 << index
        starts = (v for v in graph[mark] if v in ordinary)
        for vertex in reachable(ordinary, starts):
            entries[vertex] |= bit
        ends = (v for v in graph_backward[mark] if v in ordinary)
        for vertex in reachable(backward, ends):
            exits[vertex] |= bit
    profiles = {node: (entries[node], exits[node]) for node in ordinary}
    vertices = defaultdict(set)
    for node, profile in profiles.items():
        vertices[profile].add(node)
    return profiles, vertices


def _can_meet_obligations(signatures, required_once, required_positive):
    """Check suite obligations using only accepting signatures."""
    if not required_once and not required_positive:
        return True
    states = {(0, 0)}
    for used, positive in set(signatures):
        if used:
            next_states = {
                (before | used, (achieved | positive) & required_positive)
                for before, achieved in states if not before & used
            }
            if any(mask & required_once == required_once and achieved == required_positive
                   for mask, achieved in next_states):
                return True
            states.update(next_states)
    return False


def _guess_walks(root_component, dag, marked_components, accepting_by_component):
    """List the possible marked SCC sequences for each accepting signature."""
    @cache
    def next_marked(component):
        return reachable(dag, dag[component], stop_at=marked_components) & marked_components

    choices = defaultdict(list)
    pending = [(root_component,)]
    while pending:
        visits = pending.pop()
        last = visits[-1]
        for end, signature in accepting_by_component.get(last, ()):
            choices[signature].append(_Walk(end, visits))
        pending.extend(visits + (later,) for later in next_marked(last))
    return choices


def _pick_test_sets(choices, required_once, required_positive):
    signatures = list(choices)

    def pick(index, used, positive, tests):
        if tests and used & required_once == required_once and positive == required_positive:
            yield tests
        for i in range(index, len(signatures)):
            mask, achieved = signatures[i]
            if not used & mask:
                for test in choices[mask, achieved]:
                    yield from pick(i + 1, used | mask,
                                    (positive | achieved) & required_positive,
                                    tests + (test,))

    yield from pick(0, 0, 0, ())


def _traces(root, test, components, component_of, marked_components,
            boundary_copies, quiet_reachable, active_profile):
    """Generate boundary edges and fixed-endpoint segments of one test."""
    def gap(start, end):
        if component_of[end] not in quiet_reachable(component_of[start]):
            return None
        first_profile = active_profile.get(start[0])
        last_profile = active_profile.get(end[0])
        if first_profile is None and last_profile is None:
            return ()
        if first_profile == last_profile and start[1] == end[1]:
            return ((first_profile, start[0], end[0]),)
        return None

    visits = test.visits
    pending = [(root, 1, frozenset(), ())]
    while pending:
        vertex, index, covered, segments = pending.pop()
        if index == len(visits):
            # The last component contains the chosen sink state and is a
            # singleton because the sink has no outgoing edges.
            yield covered, segments
            continue

        current_hub, next_hub = visits[index - 1:index + 1]
        representative = components[next_hub][0]
        tail = gap(vertex, representative)
        if tail is not None:
            pending.append((representative, index + 1, covered, segments + tail))
        for start, end in boundary_copies:
            before, after = component_of[start], component_of[end]
            if before in marked_components and before != current_hub:
                continue
            if after in marked_components and after != next_hub:
                continue
            tail = gap(vertex, start)
            if tail is not None:
                pending.append((
                    end, index + (after == next_hub),
                    covered | {_original_edge(start, end)}, segments + tail,
                ))


def _covers_after_choosing_tests(
    graph, root, tests, components, component_of, marked_components,
    product_edges, boundary, active_profile, active_vertices,
):
    quiet = [set() for _ in components]
    boundary_copies = []
    for start, end in product_edges:
        before, after = component_of[start], component_of[end]
        if before == after:
            continue
        if _original_edge(start, end) in boundary:
            boundary_copies.append((start, end))
        else:
            quiet[before].add(after)

    if {_original_edge(*edge) for edge in boundary_copies} != boundary:
        return False

    @cache
    def quiet_reachable(component):
        # A gap may end at a marked SCC, but visiting it must be scheduled.
        # Every edge entering or leaving an active profile is in boundary.
        return {component} | reachable(quiet, quiet[component], stop_at=marked_components)

    def combine(index, covered, segments):
        if index == len(tests):
            if covered != boundary:
                return False
            by_profile = defaultdict(list)
            for profile, start, end in segments:
                by_profile[profile].append((start, end))
            return all(cover_profile(graph, vertices, by_profile[profile])
                       for profile, vertices in active_vertices.items())
        for edges, pieces in _traces(
            root, tests[index], components, component_of, marked_components,
            boundary_copies, quiet_reachable, active_profile,
        ):
            if combine(index + 1, covered | edges, segments + pieces):
                return True
        return False

    return combine(0, frozenset(), ())


def constrained_edge_coverage(
    graph: GraphInput,
    source: Node,
    sink: Node,
    *,
    positive: Iterable[Pair] = (),
    negative: Iterable[Pair] = (),
    once: Iterable[Pair] = (),
    max_once: Iterable[Pair] = (),
    always: Iterable[Pair] = (),
    literal: bool = False,
) -> bool:
    """Decide if admissible source-to-sink walks can cover every edge.

    Pass an adjacency mapping or a DigraphManager and the entry and exit
    vertices. Each constraint type takes an iterable of ordered vertex pairs.
    Order is strict, including adjacent positions, and occurrence limits count
    all ordered pairs of positions. Set literal=True to require the nonempty
    fragments in the paper's formal definitions.

    The algorithm is exact and FPT in the total number of typed constraints.
    Its product and the number of schedules can be large in that parameter.
    """
    graph = normalize_graph(graph, source, sink)
    positive = validate_pairs(positive, graph)
    negative = validate_pairs(negative, graph)
    once = validate_pairs(once, graph)
    max_once = validate_pairs(max_once, graph)
    always = validate_pairs(always, graph)
    product_graph, root, accepting = build_product(
        graph, source, sink, positive=positive, negative=negative,
        once=once, max_once=max_once, always=always, literal=literal,
    )
    required_once = (1 << len(once)) - 1
    required_positive = (1 << len(positive)) - 1
    product_reverse = reverse_edges(product_graph)
    neutral = []
    for end, (used, achieved) in accepting.items():
        if not used:
            neutral.append(end)
            required_positive &= ~achieved
    if not _can_meet_obligations(accepting.values(), required_once, required_positive):
        return False

    useful = reachable(product_reverse, accepting)
    neutral_prefixes = reachable(product_reverse, neutral)
    original_edges = {(node, successor) for node in graph for successor in graph[node]}
    product_edges = [(start, end) for start, successors in product_graph.items()
                     for end in successors if end in useful]
    if original_edges != {_original_edge(*edge) for edge in product_edges}:
        return False
    required = original_edges - {
        _original_edge(start, end) for start, end in product_edges
        if end in neutral_prefixes
    }
    if not required:
        return True

    # Keep only prefixes of individually admissible tests.
    product_graph = {
        start: tuple(end for end in product_graph[start] if end in useful)
        for start in useful
    }
    components, component_of, dag = condense(product_graph)
    marks = {source, sink}
    for a, b in chain(positive, negative, once, max_once, always):
        marks.update((a, b))
    profiles, vertices_by_profile = _profiles(graph, marks)
    marked_components = {i for i, members in enumerate(components)
                         if any(vertex in marks for vertex, _ in members)}
    inside = defaultdict(set)
    for start, end in product_edges:
        component = component_of[start]
        if component in marked_components and component == component_of[end]:
            inside[component].add(_original_edge(start, end))

    accepting_by_component = defaultdict(list)
    for end, (used, achieved) in accepting.items():
        if used:
            signature = used, achieved & required_positive
            accepting_by_component[component_of[end]].append((end, signature))
    if not accepting_by_component:
        return False
    choices = _guess_walks(component_of[root], dag, marked_components,
                           accepting_by_component)
    for tests in _pick_test_sets(choices, required_once, required_positive):
        visits = sum(len(test.visits) for test in tests)
        selected = set(chain.from_iterable(test.visits for test in tests))
        remaining = required - set().union(*(inside[component] for component in selected))
        boundary = {edge for edge in remaining
                    if edge[0] in marks or edge[1] in marks
                    or profiles[edge[0]] != profiles[edge[1]]}
        # A run without marks changes profile at most 2|marks| times.
        # Each marked SCC visit also allows one entering and one leaving edge.
        if len(boundary) > 2 * len(marks) * (visits + len(tests)) + 2 * visits:
            continue
        unresolved = {profiles[node] for node, _ in remaining - boundary}
        active_vertices = {p: vertices_by_profile[p] for p in unresolved}
        active_profile = {node: p for p, nodes in active_vertices.items() for node in nodes}
        if _covers_after_choosing_tests(
            graph, root, tests, components, component_of, marked_components,
            product_edges, boundary, active_profile, active_vertices,
        ):
            return True
    return False
