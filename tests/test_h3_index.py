import pytest

import src.geo.h3_index as h3_index


@pytest.mark.skipif(not h3_index.H3_AVAILABLE, reason="h3 no instalado")
def test_h3_latlon_cell_roundtrip():
    cell = h3_index.latlon_to_cell(40.4168, -3.7038, resolution=9)
    lat, lon = h3_index.cell_to_latlon(cell)
    assert abs(lat - 40.4168) < 0.1
    assert abs(lon - (-3.7038)) < 0.1


@pytest.mark.skipif(not h3_index.H3_AVAILABLE, reason="h3 no instalado")
def test_h3_prefilter_by_h3():
    candidates = [
        {"id": 1, "lat": 40.4168, "lon": -3.7038},
        {"id": 2, "lat": 41.0, "lon": -3.7},  # far enough in another cell ring maybe
    ]
    out = h3_index.prefilter_by_h3(40.4168, -3.7038, candidates, resolution=7, k_ring=1)
    assert any(c["id"] == 1 for c in out)


def test_h3_unavailable_raises():
    if h3_index.H3_AVAILABLE:
        pytest.skip("h3 instalado")
    with pytest.raises(RuntimeError):
        h3_index.latlon_to_cell(40.0, -3.0, 9)
