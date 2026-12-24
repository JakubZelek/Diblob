"""Constrained edge coverage with ONCE and MAX-ONCE limits."""

from collections.abc import Iterable

from ._graph import GraphInput, Node, Pair
from .constrained_edge_coverage import constrained_edge_coverage


def once_max_once_edge_coverage(
    graph: GraphInput,
    source: Node,
    sink: Node,
    *,
    once: Iterable[Pair] = (),
    max_once: Iterable[Pair] = (),
    literal: bool = False,
) -> bool:
    """Decide edge coverage by walks with only ONCE and MAX-ONCE limits."""
    return constrained_edge_coverage(
        graph, source, sink, once=once, max_once=max_once, literal=literal,
    )
