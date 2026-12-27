"""Zone spellings in the INSP cumulative series are matched to the map's noms."""
from __future__ import annotations

import importlib

import pandas as pd

ds = importlib.import_module("common.data_sources")

NOMS = {"Nia Nia", "Makiso Kisangani", "Gety", "Bunia"}


def _load(monkeypatch, rows):
    df = pd.DataFrame(rows, columns=["nom", "date", "value"])
    monkeypatch.setattr(ds, "_read_insp_cumulative_confirmed_df", lambda: df)
    return ds.load_confirmed_cases_timeseries(NOMS)


def test_series_continues_when_the_upstream_spelling_changes(monkeypatch):
    out = _load(monkeypatch, [
        ("Nia Nia", "2026-07-10", 35),
        ("Makiso Kisangani", "2026-07-10", 2),
        ("Gety", "2026-07-10", 1),
        ("Nia-Nia", "2026-12-21", 352),
        ("Makiso-Kisangani", "2026-12-21", 50),
        ("Gethy", "2026-12-21", 11),
    ])
    assert out["by_nom"] == {
        "Nia Nia": [35, 352],
        "Makiso Kisangani": [2, 50],
        "Gety": [1, 11],
    }


def test_unknown_zone_is_dropped_with_a_warning(monkeypatch, capsys):
    out = _load(monkeypatch, [
        ("Bunia", "2026-07-11", 500),
        ("Rumba", "2026-07-11", 4),
    ])
    assert set(out["by_nom"]) == {"Bunia"}
    printed = capsys.readouterr().out
    assert "WARNING" in printed and "Rumba" in printed


def test_rows_without_a_zone_name_are_skipped(monkeypatch):
    out = _load(monkeypatch, [
        ("Nia-Nia", "2026-07-11", 36),
        (float("nan"), "2026-07-11", 94),
    ])
    assert out["by_nom"] == {"Nia Nia": [36]}


def test_name_close_to_two_zones_is_not_guessed():
    assert ds._match_zone_noms(["Kalemia"], {"Kalemie", "Kalemio"}) == {}
