"""Graph operations for constrained edge coverage."""

from collections.abc import Hashable, Iterable, Mapping
from typing import TypeAlias, TypeVar

from diblob.digraph_manager import DigraphManager


Node: TypeAlias = Hashable
Pair: TypeAlias = tuple[Node, Node]
GraphInput: TypeAlias = Mapping[Node, Iterable[Node]] | DigraphManager
Vertex = TypeVar("Vertex", bound=Hashable)


def normalize_graph(
    graph: GraphInput, source: Node, sink: Node
) -> dict[Node, tuple[Node, ...]]:
    if isinstance(graph, DigraphManager):
        graph = {
            node: graph[node].outgoing_nodes
            for node in graph.nodes
        }
    adjacency = {node: tuple(dict.fromkeys(successors))
                 for node, successors in graph.items()}
    for successors in tuple(adjacency.values()):
        for node in successors:
            adjacency.setdefault(node, ())
    if source == sink or source not in adjacency or sink not in adjacency:
        raise ValueError("source and sink must be distinct vertices of the graph")
    if adjacency[sink] or any(source in successors for successors in adjacency.values()):
        raise ValueError("source must have no incoming edges and sink no outgoing edges")
    return adjacency


def validate_pairs(
    pairs: Iterable[Pair], adjacency: Mapping[Node, Iterable[Node]]
) -> tuple[Pair, ...]:
    unique = {}
    for source, target in pairs:
        if source not in adjacency or target not in adjacency:
            raise ValueError("constraint endpoints must be vertices of the graph")
        unique[source, target] = None
    return tuple(unique)


def reverse_edges(
    graph: Mapping[Vertex, Iterable[Vertex]],
) -> dict[Vertex, list[Vertex]]:
    reverse = {node: [] for node in graph}
    for node, successors in graph.items():
        for successor in successors:
            reverse[successor].append(node)
    return reverse


def reachable(
    graph: Mapping[Vertex, Iterable[Vertex]], starts: Iterable[Vertex],
    *, stop_at: Iterable[Vertex] = (),
) -> set[Vertex]:
    """Find reachable vertices without expanding any vertex in stop_at."""
    stopped = set(stop_at)
    seen = set(starts)
    pending = list(seen - stopped)
    while pending:
        for node in graph[pending.pop()]:
            if node not in seen:
                seen.add(node)
                if node not in stopped:
                    pending.append(node)
    return seen


def condense(graph: Mapping[Vertex, Iterable[Vertex]]) -> tuple[
    list[tuple[Vertex, ...]], dict[Vertex, int], list[set[int]]
]:
    """Return SCCs in topological order, their vertex index, and their DAG."""
    # Iterative Kosaraju also works when a CFG or product exceeds the
    # recursion limit, and does not require constructing a DigraphManager.
    seen = set()
    finishing_order = []
    for start in graph:
        if start in seen:
            continue
        seen.add(start)
        stack = [(start, iter(graph[start]))]
        while stack:
            node, successors = stack[-1]
            for successor in successors:
                if successor not in seen:
                    seen.add(successor)
                    stack.append((successor, iter(graph[successor])))
                    break
            else:
                finishing_order.append(node)
                stack.pop()

    reverse = reverse_edges(graph)
    components = []
    component_of = {}
    for start in reversed(finishing_order):
        if start in component_of:
            continue
        index = len(components)
        component_of[start] = index
        pending = [start]
        members = []
        while pending:
            node = pending.pop()
            members.append(node)
            for predecessor in reverse[node]:
                if predecessor not in component_of:
                    component_of[predecessor] = index
                    pending.append(predecessor)
        components.append(tuple(members))

    outgoing = [set() for _ in components]
    for node, successors in graph.items():
        index = component_of[node]
        outgoing[index].update(component_of[successor] for successor in successors)
        outgoing[index].discard(index)
    return components, component_of, outgoing
