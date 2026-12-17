import importlib
from pathlib import Path

ds = importlib.import_module("common.data_sources")

CSV = (
    "country,date_of_symptom_onset_imputed,confirmed_case,total_samples_analysed_daily,"
    "spatial_scale,province,health_zone,rolling_confirmed,rolling_total,"
    "daily_positivity_mean,daily_positivity_lower,daily_positivity_upper\n"
    "NA,2026-05-01,2,3,healthzone,NA,Bunia,2,3,0.5,0.1,0.9\n"
    "NA,2026-05-01,1,1,healthzone,NA,  BUNIA ,1,1,1,0.2,1\n"
    "NA,2026-05-02,0,1,healthzone,NA,Mongbwalu,0,1,0,0,0.8\n"
    "NA,2026-05-01,4,5,national,NA,NA,4,5,0.8,0.3,1\n"
    "NA,2026-05-02,1,2,national,NA,NA,1,2,0.5,0.1,0.9\n"
    "NA,2026-05-01,9,9,province,Ituri,NA,9,9,1,0.5,1\n"
    "NA,not-a-date,1,1,healthzone,NA,Bunia,1,1,1,0.2,1\n"
)


def test_rolling_positivity_aggregates_confirmed_case(tmp_path):
    path = tmp_path / "rolling_positivity.csv"
    path.write_text(CSV, encoding="utf-8")
    res = ds.load_rolling_positivity_case_series(
        csv_path=path,
        known_noms={"Bunia", "Mongbwalu"},
        tree_most_recent="2026-08-16",
    )
    assert res["case_source"] == "rolling_positivity.confirmed_case"
    assert res["source"] == "rolling_positivity"
    assert res["beyond_tree_from"] == "2026-08-16"
    # Two healthzone rows for Bunia on 2026-05-01 (2 + 1), case-folded to Bunia
    assert res["by_zone"]["Bunia"]["2026-05-01"] == {"observed": 3, "imputed": 0}
    assert res["by_zone"]["Mongbwalu"]["2026-05-02"] == {"observed": 0, "imputed": 0}
    # Scatterplot totals: health-zone confirmed_case sums only (province row ignored).
    assert res["zone_case_totals"] == {"Bunia": 3, "Mongbwalu": 0}
    # National rows preferred over summing zones / provinces
    assert res["national"]["2026-05-01"] == {"observed": 4, "imputed": 0}
    assert res["national"]["2026-05-02"] == {"observed": 1, "imputed": 0}
    assert res["dates"] == ["2026-05-01", "2026-05-02"]


def test_rolling_positivity_absent_returns_empty(tmp_path):
    assert ds.load_rolling_positivity_case_series(csv_path=tmp_path / "missing.csv") == {}


def test_rolling_positivity_sums_zones_when_no_national(tmp_path):
    path = tmp_path / "rolling_positivity.csv"
    path.write_text(
        "date_of_symptom_onset_imputed,confirmed_case,spatial_scale,health_zone\n"
        "2026-06-01,2,healthzone,Bunia\n"
        "2026-06-01,3,healthzone,Gety\n",
        encoding="utf-8",
    )
    res = ds.load_rolling_positivity_case_series(
        csv_path=path, known_noms={"Bunia", "Gety"},
    )
    assert res["national"]["2026-06-01"]["observed"] == 5


def test_zone_case_totals_stop_at_the_last_sampled_genome(tmp_path):
    """Cases vs genomes compares like with like: genomes stop at the tree's
    most recent sample, so cases after it are not counted in the totals
    (#100). The time series keeps them for the "beyond tree" view."""
    path = tmp_path / "rolling_positivity.csv"
    path.write_text(
        "date_of_symptom_onset_imputed,confirmed_case,spatial_scale,health_zone\n"
        "2026-10-25,2,healthzone,Beni\n"
        "2026-10-26,3,healthzone,Beni\n"
        "2026-10-27,5,healthzone,Beni\n"
        "2026-12-10,7,healthzone,Mandima\n",
        encoding="utf-8",
    )
    res = ds.load_rolling_positivity_case_series(
        csv_path=path, known_noms={"Beni", "Mandima"},
        tree_most_recent="2026-10-26",
    )
    # 2026-10-26 is the last sampled genome: on that day counts, after it not.
    assert res["zone_case_totals"] == {"Beni": 5, "Mandima": 0}
    assert res["by_zone"]["Beni"]["2026-10-27"] == {"observed": 5, "imputed": 0}
    assert res["by_zone"]["Mandima"]["2026-12-10"] == {"observed": 7, "imputed": 0}

    # Without a tree date every case counts, as before.
    res = ds.load_rolling_positivity_case_series(
        csv_path=path, known_noms={"Beni", "Mandima"},
    )
    assert res["zone_case_totals"] == {"Beni": 10, "Mandima": 7}
