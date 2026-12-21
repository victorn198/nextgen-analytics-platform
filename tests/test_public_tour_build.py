from pathlib import Path

import pytest

from scripts import build_public_tour as tour


def test_only_reviewed_files_reach_a_fresh_artifact(tmp_path: Path, monkeypatch):
    root, output = tmp_path / "repo", tmp_path / "site"
    keep = ("public-demo/index.html", "public-demo/data/account-health.json", "assets/gallery/clip.webm")
    monkeypatch.setattr(tour, "APPROVED_FILES", keep)
    for name in (*keep, "public-demo/data/new-source.csv", "assets/gallery/debug.json"):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name)
    tour.build_tour(root, output)
    assert {p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()} == {
        "index.html", "data/account-health.json", "assets/gallery/clip.webm",
    }
    with pytest.raises(FileExistsError):
        tour.build_tour(root, output)


def test_missing_approved_input_stops_before_building(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(tour, "APPROVED_FILES", ("public-demo/index.html",))
    with pytest.raises(ValueError, match="Missing or linked"):
        tour.build_tour(tmp_path, tmp_path / "site")
    assert not (tmp_path / "site").exists()
