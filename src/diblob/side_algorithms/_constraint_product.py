"""Finite-state test-walk constraints used by the edge-coverage solvers."""

from collections import defaultdict
from collections.abc import Mapping
from typing import NamedTuple

from ._graph import Node, Pair



class _State(NamedTuple):
    seen_sources: int = 0
    repeated_sources: int = 0
    positive: int = 0
    seen_ordered: int = 0
    repeated_ordered: int = 0
    used_limited: int = 0
    pending: int = 0


ProductVertex = tuple[Node, _State]


class _TestAutomaton:
    def __init__(self, source, target, positive, negative, limited, always, literal):
        endpoints = {source, target}
        self.literal = literal
        self.source_bits = {}
        self.counted_sources = 0

        def index_pairs(pairs, count_sources=False):
            by_target = defaultdict(list)
            for i, (x, y) in enumerate(pairs):
                if literal and (x in endpoints or y in endpoints):
                    # The paper's p1 and p3 must be nonempty.
                    continue
                source_bit = self.source_bits.setdefault(x, 1 << len(self.source_bits))
                if count_sources or literal:
                    self.counted_sources |= source_bit
                by_target[y].append((x, source_bit, 1 << i))
            return by_target

        self.positive_targets = index_pairs(positive)
        self.negative_targets = index_pairs(negative)
        self.limited_targets = index_pairs(limited, count_sources=True)
        self.always_triggers = defaultdict(int)
        self.always_targets = defaultdict(list)
        for i, (x, y) in enumerate(always):
            if literal and x in endpoints:
                # The prefix and suffix around the triggering x are nonempty.
                continue
            bit = 1 << i
            self.always_triggers[x] |= bit
            if not literal or y not in endpoints:
                self.always_targets[y].append((x, bit))

    def _occurs(self, earlier, source_bit, previous, x):
        if not earlier.seen_sources & source_bit:
            return False
        # If the previous vertex is x, a second earlier x is needed to
        # witness the nonempty segment between x and the arriving y.
        return (not self.literal or previous != x
                or bool(earlier.repeated_sources & source_bit))

    def advance(self, earlier, previous, vertex):
        for x, source_bit, _ in self.negative_targets.get(vertex, ()):
            if self._occurs(earlier, source_bit, previous, x):
                return None

        positive = earlier.positive
        for x, source_bit, bit in self.positive_targets.get(vertex, ()):
            if self._occurs(earlier, source_bit, previous, x):
                positive |= bit

        seen_ordered = earlier.seen_ordered
        repeated_ordered = earlier.repeated_ordered
        used_limited = earlier.used_limited
        for x, source_bit, bit in self.limited_targets.get(vertex, ()):
            if not earlier.seen_sources & source_bit:
                continue
            if seen_ordered & bit or earlier.repeated_sources & source_bit:
                repeated_ordered |= bit
            seen_ordered |= bit
            if self._occurs(earlier, source_bit, previous, x):
                used_limited |= bit
        # In literal mode, ordinary pairs can be repeated without a
        # recognized occurrence. Once both flags are set, rejection is final.
        if repeated_ordered & used_limited:
            return None

        pending = earlier.pending
        for x, bit in self.always_targets.get(vertex, ()):
            if not self.literal or previous != x:
                pending &= ~bit
        pending |= self.always_triggers.get(vertex, 0)

        source_bit = self.source_bits.get(vertex, 0)
        return _State(
            earlier.seen_sources | source_bit,
            earlier.repeated_sources | (earlier.seen_sources & source_bit & self.counted_sources),
            positive,
            seen_ordered,
            repeated_ordered,
            used_limited,
            pending,
        )


def build_product(
    graph: Mapping[Node, tuple[Node, ...]],
    source: Node,
    target: Node,
    *,
    positive: tuple[Pair, ...] = (),
    negative: tuple[Pair, ...] = (),
    once: tuple[Pair, ...] = (),
    max_once: tuple[Pair, ...] = (),
    always: tuple[Pair, ...] = (),
    literal: bool = False,
) -> tuple[
    dict[ProductVertex, tuple[ProductVertex, ...]], ProductVertex,
    dict[ProductVertex, tuple[int, int]],
]:
    """Return reachable product vertices and accepting target signatures.

    A signature contains the mask of used ONCE and MAX-ONCE pairs (in that
    order) and the mask of realized POSITIVE pairs. A limited pair counts all
    ordered pairs of positions within a walk, capped at two internally.

    Literal mode follows the nonempty prefix, middle and suffix fragments in
    the paper. In the default mode, adjacent occurrences and graph endpoints
    are allowed. The product state stays fixed between unmarked vertices.
    """
    automaton = _TestAutomaton(
        source, target, positive, negative, once + max_once, always, literal,
    )
    initial_state = automaton.advance(_State(), None, source)
    assert initial_state is not None
    root = (source, initial_state)
    product = {root: ()}
    accepting = {}
    pending = [root]
    while pending:
        node = pending.pop()
        vertex, state = node
        if vertex == target:
            if not state.pending:
                accepting[node] = (state.used_limited, state.positive)
            continue

        successors = []
        for neighbor in graph[vertex]:
            next_state = automaton.advance(state, vertex, neighbor)
            if next_state is None:
                continue
            successor = (neighbor, next_state)
            successors.append(successor)
            if successor not in product:
                product[successor] = ()
                pending.append(successor)
        product[node] = tuple(successors)
    return product, root, accepting
