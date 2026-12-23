import json
from pathlib import Path

from curriculum.cli import backfill, source_files


def test_backfill_batch_and_next_offset(tmp_path: Path) -> None:
    sources = tmp_path / "sources"
    pipeline = tmp_path / "pipeline"
    sources.mkdir()
    (pipeline / "data").mkdir(parents=True)
    (pipeline / "faecher.json").write_text("[]", encoding="utf-8")
    for name in ("lp_bs_eins.md", "lp_bs_zwei.md", "lp_os_drei.md"):
        (sources / name).write_text("# Beispiel\nText", encoding="utf-8")
    (sources / "README.md").write_text("README", encoding="utf-8")

    assert [path.name for path in source_files(sources, "lp_bs_")] == [
        "lp_bs_eins.md",
        "lp_bs_zwei.md",
    ]
    report = backfill(sources, pipeline, prefix="lp_bs_", offset=0, limit=1)

    assert report["quellen"] == 1
    assert report["gesamt"] == 2
    assert report["naechster_offset"] == 1
    assert len(json.loads((pipeline / "faecher.json").read_text(encoding="utf-8"))) == 1
