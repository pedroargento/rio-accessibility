import pandas as pd

from rio_accessibility.regional_network import components


def test_components_counts_each_connected_group():
    nodes = pd.DataFrame({"node_id": [1, 2, 3, 4, 5]})
    edges = pd.DataFrame({"u": [1, 2, 2, 3, 4, 5], "v": [2, 1, 3, 2, 5, 4]})
    assert components(nodes, edges).tolist() == [3, 2]
