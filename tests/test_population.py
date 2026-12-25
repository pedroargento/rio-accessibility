import geopandas as gpd
from shapely.geometry import box

from rio_accessibility.population import assign


def test_shoreline_cell_goes_to_the_municipality_it_overlaps_most():
    # Municipality A is the left half of a 1 km square. A cell whose centre
    # lies in the water beyond A's shore overlaps only A.
    towns = gpd.GeoDataFrame({"municipality_ibge": ["A", "B"]},
                             geometry=[box(0, 0, 500, 1000), box(500, 0, 1000, 1000)], crs="EPSG:31983")
    cells = gpd.GeoDataFrame(geometry=[box(100, 100, 300, 300),     # inside A
                                       box(-150, 400, 50, 600),     # centre in water, touches A
                                       box(5000, 5000, 5200, 5200)],  # far offshore
                             crs="EPSG:31983")
    code, method = assign(cells, towns, "EPSG:31983")
    assert list(code.fillna("none")) == ["A", "A", "none"]
    assert list(method) == ["centre", "largest_overlap", "unassigned"]
