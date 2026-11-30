import json
import sys
from pathlib import Path

sys.path.insert(0, ".")

from src.api.main import app


def test_openapi_snapshot_is_current():
    repo = Path(__file__).resolve().parents[1]
    snap = repo / "docs" / "openapi.json"
    assert snap.exists(), "docs/openapi.json missing; regenerate it"
    current = app.openapi()
    saved = json.loads(snap.read_text(encoding="utf-8"))
    assert current == saved, "OpenAPI snapshot desactualizado. Regenera con: python -c \"import json,sys; sys.path.insert(0,'.'); from src.api.main import app; open('docs/openapi.json','w',encoding='utf-8').write(json.dumps(app.openapi(), indent=2, ensure_ascii=False)+'\\n')\""