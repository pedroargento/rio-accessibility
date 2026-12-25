import geopandas as gpd
import pytest
from shapely.geometry import box

from rio_accessibility.cases import unit_of_tract

TRACTS = gpd.GeoDataFrame({"CD_MUN": ["1", "1", "2"], "NM_MUN": ["A", "A", "B"],
                           "NM_DIST": ["A", "A", "B"], "NM_BAIRRO": ["North", "South", None]},
                          geometry=[box(0, 0, 1, 1), box(0, 1, 1, 2), box(1, 0, 2, 1)])


def test_units_group_neighbourhoods_and_whole_municipalities():
    units = unit_of_tract(TRACTS, [
        {"unit_id": "n", "municipality_ibge": "1", "level": "bairro", "ibge_name": "North"},
        {"unit_id": "b", "municipality_ibge": "2", "level": "municipality", "ibge_name": "B"}])
    assert list(units.fillna("none")) == ["n", "none", "b"]


def test_a_name_missing_from_the_census_geography_is_an_error():
    with pytest.raises(ValueError, match="no tracts"):
        unit_of_tract(TRACTS, [{"unit_id": "x", "municipality_ibge": "1", "level": "bairro", "ibge_name": "Nowhere"}])
