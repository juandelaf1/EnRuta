import sys

sys.path.insert(0, ".")

from src.ingestors.gps_traces import ingest_trace_file, parse_trace

GPX = """<?xml version='1.0' encoding='UTF-8'?>
<gpx version='1.1' creator='test' xmlns='http://www.topografix.com/GPX/1/1'>
  <trk><trkseg>
    <trkpt lat='40.0' lon='-3.0'><ele>600</ele><time>2026-11-30T10:00:00Z</time></trkpt>
    <trkpt lat='40.1' lon='-3.1'><ele>610</ele><time>2026-11-30T10:05:00Z</time></trkpt>
  </trkseg></trk>
</gpx>"""

GEOJSON = '{"type":"LineString","coordinates":[[-3.0,40.0,600],[-3.1,40.1,610]]}'


def test_parse_gpx():
    pts = parse_trace(GPX, "gpx")
    assert len(pts) == 2
    assert pts[0]["lat"] == 40.0
    assert pts[0]["lon"] == -3.0
    assert pts[0]["ts"] == "2026-11-30T10:00:00Z"


def test_parse_geojson():
    pts = parse_trace(GEOJSON, "geojson")
    assert len(pts) == 2
    assert pts[1]["lat"] == 40.1


def test_ingest_trace_file_provenance():
    batch = ingest_trace_file(GPX, "gpx", source="partner:test", actor_id=7, fecha_observacion="2026-11-30")
    assert batch.entity == "gps_traces"
    assert batch.provenance is not None
    assert batch.provenance.tipo == "observado"
    assert batch.provenance.fuente == "partner:test"
    assert len(batch.records) == 2
    assert batch.records[0]["actor_id"] == 7
