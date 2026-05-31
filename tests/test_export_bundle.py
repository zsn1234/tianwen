import json
from datetime import datetime, timezone
from pathlib import Path

from solar_system.export_bundle import export_observing_bundle
from solar_system.model_cache import get_model


def test_export_bundle_creates_files(tmp_path: Path):
    when = datetime(2026, 6, 15, 14, 0, tzinfo=timezone.utc)
    model = get_model(when, frame="geocentric")
    out = export_observing_bundle(
        tmp_path / "pack", model, 39.9, 116.4,
        location_label="北京", bortle=5, gear="binocular", tz_hours=8.0,
    )
    assert out.is_dir()
    assert (out / "report.md").is_file()
    assert (out / "report.json").is_file()
    data = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert "score" in data
    assert (out / "README.txt").is_file()
