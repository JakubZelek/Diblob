"""Edge coverage by fixed-endpoint walks inside one profile."""

from itertools import accumulate, product

from ._graph import condense


def cover_profile(graph, vertices, segments):
    """Return whether the named segments can cover all edges in the profile."""
    induced = {
        node: tuple(successor for successor in graph[node] if successor in vertices)
        for node in vertices
    }
    components, component_of, _ = condense(induced)
    outgoing = [[] for _ in components]
    has_internal_edges = [False] * len(components)
    changes = [0] * len(components)
    for node, successors in induced.items():
        start = component_of[node]
        for successor in successors:
            end = component_of[successor]
            if start == end:
                has_internal_edges[start] = True
            else:
                # Distinct original edges must still be covered separately.
                outgoing[start].append((node, successor))
                changes[start] += 1
                changes[end] -= 1

    # Each segment crosses a topological cut at most once.
    if any(width > len(segments) for width in accumulate(changes)):
        return False

    endpoints = [(component_of[start], component_of[end]) for start, end in segments]
    empty_cut = (None,) * len(segments)
    states = {empty_cut}
    for component, edges in enumerate(outgoing):
        next_states = set()
        for state in states:
            choices = []
            visited = False
            for incoming, (start, end) in zip(state, endpoints):
                arrives = incoming is not None and component_of[incoming[1]] == component
                if arrives or start == component:
                    visited = True
                    choices.append((None,) if end == component else edges)
                elif end == component:
                    break
                else:
                    choices.append((incoming,))
            else:
                if visited or not has_internal_edges[component]:
                    # Visiting an SCC suffices to traverse all its internal
                    # edges before leaving through the chosen outgoing edge.
                    next_states.update(
                        assignment for assignment in product(*choices)
                        if all(edge in assignment for edge in edges)
                    )
        if not next_states:
            return False
        states = next_states
    return empty_cut in states
