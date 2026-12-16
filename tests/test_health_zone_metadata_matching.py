import importlib

ds = importlib.import_module("common.data_sources")


def test_local_fields_match_codes_and_normalized_names(tmp_path, monkeypatch, capsys):
    metadata = tmp_path / "health_zone_metadata.csv"
    metadata.write_text(
        "ref_dhis2,name,relative_risk\n"
        "kalamu,Kalamu I,0.1\n"
        "bili-north,Bili,0.2\n"
        "bili-south,Bili,0.3\n"
        "lubunga-tshopo,Lubunga,0.4\n"
        "lubunga-kasai,Lubunga,0.5\n"
        "makiso,Makiso-Kisangani,0.6\n"
        "haut,Hauts-Plateaux,0.7\n"
        "djalo,Djalo Djeka,0.8\n"
        "mampoko,Lolanga Mampoko,0.85\n"
        "mwene,Mwene Ditu,0.9\n"
        "orphan,Unmapped Zone,1.0\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(ds, "METADATA_CSV", metadata)
    build_props = {
        "Kalamu 1": {"ref_dhis2": "kalamu"},
        "Bili (Bas-Uele)": {"ref_dhis2": "bili-north"},
        "Bili (Nord-Ubangi)": {"ref_dhis2": "bili-south"},
        "Lubunga (Tshopo)": {"ref_dhis2": "lubunga-tshopo"},
        "Lubunga (Kasaï-Central)": {"ref_dhis2": "lubunga-kasai"},
        "Makiso Kisangani": {},
        "Haut Plateau": {},
        "Djalo Ndjeka": {},
        "Mampoko": {},
        "Mweneditu": {},
        "Ruashi": {},
    }

    fields = ds._load_local_csv_fields(build_props)

    assert {
        nom: rec["relative_risk"] for nom, rec in fields.items()
    } == {
        "Kalamu 1": 0.1,
        "Bili (Bas-Uele)": 0.2,
        "Bili (Nord-Ubangi)": 0.3,
        "Lubunga (Tshopo)": 0.4,
        "Lubunga (Kasaï-Central)": 0.5,
        "Makiso Kisangani": 0.6,
        "Haut Plateau": 0.7,
        "Djalo Ndjeka": 0.8,
        "Mampoko": 0.85,
        "Mweneditu": 0.9,
    }

    warnings = capsys.readouterr().out
    assert "Unmapped Zone [orphan]" in warnings
    assert "without relative_risk metadata: Ruashi" in warnings
