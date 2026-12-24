"""Exact edge coverage with NEGATIVE constraints on directed walks."""

from collections.abc import Iterable
from itertools import permutations

from ._graph import GraphInput, Node, Pair, normalize_graph, reverse_edges, validate_pairs


def _reachable(adjacency, start, allowed, stop_at):
    seen = {start}
    pending = [start]
    while pending:
        for successor in adjacency[pending.pop()]:
            if successor in allowed and successor not in seen:
                seen.add(successor)
                if successor not in stop_at:
                    pending.append(successor)
    return seen


def _covers_by_last_visits(adjacency, source, sink, pairs):
    """Use the last-visit order algorithm from arXiv:2602.18774, section 4."""
    reverse = reverse_edges(adjacency)

    targets = {vertex: set() for vertex in adjacency}
    single_visit = set()
    for left, right in pairs:
        if left == right:
            single_visit.add(left)
        else:
            targets[left].add(right)

    markers = tuple(dict.fromkeys(vertex for pair in pairs for vertex in pair
                                  if vertex not in (source, sink)))
    unmarked = set(adjacency).difference(markers, (source, sink))
    uncovered = {(u, v) for u, adjacent in adjacency.items() for v in adjacent}
    if not uncovered:
        return True

    for size in range(len(markers) + 1):
        for order in permutations(markers, size):
            position = {vertex: i for i, vertex in enumerate((source, *order, sink))}
            if any(left != right and left in position and right in position
                   and position[left] < position[right] for left, right in pairs):
                continue

            remaining = set(order) | {sink}
            covered = set()
            start = source
            for end in (*order, sink):
                # A target that has not had its last visit is pending even
                # when the target itself is temporarily unavailable.
                allowed = unmarked | {
                    vertex for vertex in remaining - single_visit
                    if not targets[vertex] & remaining
                }
                destinations = allowed | {end}
                prefix = _reachable(adjacency, start, destinations, {end} - allowed)
                if end not in prefix:
                    break
                origins = allowed | {start}
                suffix = _reachable(reverse, end, origins, {start})
                covered.update((u, v) for u in prefix & origins for v in adjacency[u]
                               if v in suffix and v in destinations)
                remaining.remove(end)
                start = end
            else:
                # Every phase has a witness. Any chosen edge witness in one
                # phase can be joined to the other phases at their anchors.
                uncovered.difference_update(covered)
                if not uncovered:
                    return True
    return False


def _covers_with_gap(adjacency, source, sink, pairs):
    # In the literal formulation there must be a nonempty prefix, middle,
    # and suffix around x and y. The source and sink cannot participate.
    pairs = tuple((left, right) for left, right in pairs
                  if left not in (source, sink) and right not in (source, sink))
    bit = {right: 1 << i for i, right in enumerate(dict.fromkeys(
        right for _, right in pairs
    ))}
    forbidden_after = {vertex: 0 for vertex in adjacency}
    for left, right in pairs:
        forbidden_after[left] |= bit[right]

    # At (u, mask), only vertices strictly before u have activated their
    # constraints. This lets v immediately follow u without violating a pair.
    start = (source, 0)
    reverse = {start: []}
    pending = [start]
    accepting = set()
    while pending:
        state = pending.pop()
        vertex, forbidden = state
        if vertex == sink:
            accepting.add(state)
            continue
        next_mask = forbidden | forbidden_after[vertex]
        for successor in adjacency[vertex]:
            if forbidden & bit.get(successor, 0):
                continue
            child = (successor, next_mask)
            if child not in reverse:
                reverse[child] = []
                pending.append(child)
            reverse[child].append(state)

    covered = set()
    pending = list(accepting)
    while pending:
        state = pending.pop()
        for predecessor in reverse[state]:
            covered.add((predecessor[0], state[0]))
            if predecessor not in accepting:
                accepting.add(predecessor)
                pending.append(predecessor)
    return len(covered) == sum(map(len, adjacency.values()))


def negative_edge_coverage(
    graph: GraphInput,
    source: Node,
    sink: Node,
    negative: Iterable[Pair],
    *,
    literal: bool = False,
) -> bool:
    """Decide whether eligible source-to-sink walks cover every edge.

    Each pair ``(x, y)`` forbids an occurrence of ``x`` before ``y`` in
    any one walk. With ``literal=True``, a forbidden occurrence must
    have a nonempty prefix, middle, and suffix as in the paper's formal
    definition. This case uses a forbidden-set product graph.
    """
    adjacency = normalize_graph(graph, source, sink)
    pairs = validate_pairs(negative, adjacency)
    if literal:
        return _covers_with_gap(adjacency, source, sink, pairs)
    return _covers_by_last_visits(adjacency, source, sink, pairs)
