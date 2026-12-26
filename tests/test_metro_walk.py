import numpy as np

from rio_accessibility.metro_walk import component_labels, nearest_approach, route


def network(edges, n):
    """Build the engine's arrays from undirected (a, b, minutes) edges."""
    u = np.array([a for a, b, _ in edges] + [b for a, b, _ in edges])
    v = np.array([b for a, b, _ in edges] + [a for a, b, _ in edges])
    w = np.array([m for *_, m in edges] * 2, dtype=float)
    order = np.lexsort((v, u))
    indptr = np.zeros(n + 1, dtype=np.int64)
    np.add.at(indptr, u[order] + 1, 1)
    return {"node_id": np.arange(n), "indptr": np.cumsum(indptr), "indices": v[order],
            "minutes": w[order], "component": component_labels(n, u, v)}


# 0 - 1 - 2 - 3   and an island 4 - 5
NET = network([(0, 1, 10), (1, 2, 10), (2, 3, 50), (4, 5, 1)], 6)


def test_nearest_approach_adds_connectors_and_breaks_ties_by_label():
    cost, label, labels, _ = nearest_approach(NET, [(0, 5.0, "b"), (2, 5.0, "a")], horizon=60)
    assert cost.tolist()[:3] == [5.0, 15.0, 5.0]
    # Node 1 is 15 minutes from both approaches; label "a" wins the tie.
    assert labels[label[1]] == "a"


def test_unreached_nodes_are_beyond_the_horizon_or_disconnected():
    cost, label, labels, reachable = nearest_approach(NET, [(0, 0.0, "a")], horizon=30)
    assert route(1, cost, label, labels, 30, NET["component"], reachable)["minutes"] == 10.0
    assert route(3, cost, label, labels, 30, NET["component"], reachable)["status"] == "beyond_horizon"
    assert route(4, cost, label, labels, 30, NET["component"], reachable)["status"] == "no_path"
    assert route(-1, cost, label, labels, 30)["status"] == "unsnapped"


def test_scenarios_restore_bay_segments_and_hold_alternatives_fixed():
    from rio_accessibility.metro_walk import eligible
    screen = {
        "bay-split": {"area": "bay", "baseline": "partial", "recent": "partial",
                      "segments": [{"station": "A", "baseline": "pass", "recent": "pass"},
                                   {"station": "B", "baseline": "fail", "recent": "fail"}]},
        "bay-unknown": {"area": "bay", "baseline": "unknown", "recent": "unknown", "segments": []},
        "ocean": {"area": "alternative", "baseline": "pass", "recent": "pass", "segments": []},
        "ocean-bad": {"area": "alternative", "baseline": "fail", "recent": "pass", "segments": []},
    }
    rows = [{"beach_id": b, "segment": s, "node_id": i, "index": i, "connector_minutes": 0.0}
            for i, (b, s) in enumerate([("bay-split", "A"), ("bay-split", "B"), ("bay-unknown", None),
                                        ("ocean", None), ("ocean-bad", None)])]

    def ids(items):
        return sorted(i[0] for i in items)

    base, restored = eligible(rows, screen, "baseline", "restore")
    assert ids(base) == [0, 3] and ids(restored) == [0, 1, 2, 3]
    assert ids(eligible(rows, screen, "baseline", "exclude")[1]) == [0, 1, 3]
    assert ids(eligible(rows, screen, "baseline", "eligible_in_both")[0]) == [0, 2, 3]
    # Alternatives keep their 2023-2025 status even under the recent period.
    assert 4 not in ids(eligible(rows, screen, "recent", "restore")[0])


def test_basins_reuse_proxy_beach_approaches():
    from rio_accessibility.metro_walk import basin_items
    rows = [{"beach_id": "ramos", "node_id": 5, "index": 2, "connector_minutes": 0.1},
            {"beach_id": "flamengo", "node_id": 6, "index": 3, "connector_minutes": 0.0}]
    assert basin_items(rows) == [(2, 0.1, "piscinao-ramos|basin|5")]
