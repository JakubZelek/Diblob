import pytest

from diblob.digraph_manager import DigraphManager
from diblob.side_algorithms import (
    constrained_edge_coverage,
    negative_edge_coverage,
    once_max_once_edge_coverage,
)


def test_solvers_accept_a_digraph_manager_without_modifying_it():
    graph_data = {"root": {"s": ["x"], "x": ["y"], "y": ["t"], "t": []}}
    graph = DigraphManager(graph_data)
    pair = [("x", "y")]

    assert constrained_edge_coverage(graph, "s", "t", once=pair, always=pair)
    assert once_max_once_edge_coverage(graph, "s", "t", max_once=pair)
    assert not negative_edge_coverage(graph, "s", "t", pair)
    assert graph("root") == graph_data


def test_positive_obligations_share_the_once_budget_globally():
    graph = {
        "s": ["x"],
        "x": ["a", "b", "c"],
        "a": ["join"],
        "b": ["join"],
        "c": ["join"],
        "join": ["u", "v", "w"],
        "u": ["t"],
        "v": ["t"],
        "w": ["t"],
    }
    constraints = {
        "negative": [("a", "w")],
        "once": [("x", "u")],
        "max_once": [("x", "v"), ("x", "w")],
        "always": [("c", "w")],
    }
    positive = [("a", "u"), ("b", "v"), ("c", "w")]

    assert constrained_edge_coverage(graph, "s", "t", positive=positive, **constraints)
    # Both a -> u and b -> u have witnesses, but no single test can
    # visit both branches and only one test may use x -> u.
    assert not constrained_edge_coverage(
        graph, "s", "t", positive=positive + [("b", "u")], **constraints
    )


def test_always_pending_state_can_toggle_inside_a_product_component():
    graph = {
        "s": ["a"],
        "a": ["x"],
        "x": ["y"],
        "y": ["x", "b"],
        "b": ["t"],
    }
    # Covering y -> x requires the sole test to reopen its ALWAYS
    # obligation, then discharge it before exiting through b.
    assert constrained_edge_coverage(
        graph, "s", "t", once=[("a", "b")], always=[("x", "y")]
    )
    assert not constrained_edge_coverage(
        graph, "s", "t", once=[("a", "b")], always=[("y", "x")]
    )


def test_neutral_tests_can_satisfy_positive_obligations_independently():
    graph = {
        0: [1, 2, 3],
        1: [4],
        2: [4],
        3: [5],
        4: [5],
        5: [6],
    }
    # Use one exceptional test through 3, and two neutral tests
    # through 1 and 2, respectively.
    assert constrained_edge_coverage(
        graph, 0, 6, once=[(3, 5)], positive=[(1, 5), (2, 5)]
    )
    assert not constrained_edge_coverage(
        graph, 0, 6, once=[(3, 5)], positive=[(1, 2)]
    )


@pytest.mark.parametrize("branches,feasible", [(2, True), (3, False)])
def test_two_budgeted_tests_cover_a_profile_only_up_to_cut_width(branches, feasible):
    arms = [f"arm-{i}" for i in range(branches)]
    graph = {
        "s": ["x"],
        "x": ["entry"],
        "entry": arms,
        **{arm: ["exit"] for arm in arms},
        "exit": ["y1", "y2"],
        "y1": ["t"],
        "y2": ["t"],
    }
    assert (
        once_max_once_edge_coverage(
            graph, "s", "t", once=[("x", "y1")], max_once=[("x", "y2")]
        )
        is feasible
    )


def test_once_counts_both_sources_before_a_single_target():
    graph = {"s": ["x"], "x": ["loop", "y"], "loop": ["x"], "y": ["t"]}
    pair = [("x", "y")]
    # Traversing x -> loop forces two occurrences of x before the one y.
    assert not once_max_once_edge_coverage(graph, "s", "t", once=pair)
    assert not once_max_once_edge_coverage(graph, "s", "t", max_once=pair)


def test_negative_edge_coverage_keeps_prefixes_at_a_merge_separate():
    graph = {
        "s": ["a", "b"],
        "a": ["middle"],
        "b": ["middle"],
        "middle": ["u", "v"],
        "u": ["t"],
        "v": ["t"],
    }
    negative = [("a", "u"), ("b", "v")]
    assert negative_edge_coverage(graph, "s", "t", negative)
    assert not negative_edge_coverage(graph, "s", "t", negative + [("b", "u")])
    assert constrained_edge_coverage(graph, "s", "t", negative=negative)
    assert not constrained_edge_coverage(
        graph, "s", "t", negative=negative + [("b", "u")]
    )


def test_negative_self_pair_blocks_a_return_to_the_phase_endpoint():
    graph = {0: [1], 1: [2, 3], 2: [1]}
    negative = [(1, 1)]
    # Covering the cycle forces a walk to visit 1 twice.
    assert not negative_edge_coverage(graph, 0, 3, negative)
    assert not constrained_edge_coverage(graph, 0, 3, negative=negative)


def test_negative_unavailable_target_still_forbids_an_earlier_source():
    graph = {"s": ["a"], "a": ["x"], "x": ["c", "t"], "c": ["b"], "b": ["x"]}
    negative = [("x", "a"), ("x", "b"), ("b", "c")]
    # From a, covering c -> b forces x to occur before b.
    assert not negative_edge_coverage(graph, "s", "t", negative)
    assert not constrained_edge_coverage(graph, "s", "t", negative=negative)


def test_literal_semantics_require_an_intervening_vertex():
    graph = {"s": ["x"], "x": ["y"], "y": ["t"]}
    spaced_graph = {**graph, "x": ["gap"], "gap": ["y"]}
    pair = [("x", "y")]

    assert once_max_once_edge_coverage(graph, "s", "t", once=pair)
    assert not once_max_once_edge_coverage(graph, "s", "t", once=pair, literal=True)
    assert once_max_once_edge_coverage(spaced_graph, "s", "t", once=pair, literal=True)
    assert not negative_edge_coverage(graph, "s", "t", pair)
    assert negative_edge_coverage(graph, "s", "t", pair, literal=True)
    assert not negative_edge_coverage(spaced_graph, "s", "t", pair, literal=True)
    assert not constrained_edge_coverage(graph, "s", "t", always=pair, literal=True)
    assert constrained_edge_coverage(
        spaced_graph, "s", "t", always=pair, positive=pair, literal=True
    )
