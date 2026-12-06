"""Vorgerechnete Messreihen (data/mpa_frozen.json): Aufbau, Summen, Querverbindungen zu exakten Rechnungen.

Die Zahlen selbst prüft `tools/mpa_make_frozen.py --check` (rechnet einzelne Zellen neu); hier steht, was an der Datei strukturell stimmen muss, damit die App daraus
nichts Falsches liest."""

import json

import pytest

import mpa_constants as C
import mpa_evaluation as E
import mpa_frozen as Z
import mpa_grenze as G


@pytest.fixture(scope="module")
def d():
    return Z.daten()


def test_alle_abschnitte_sind_da(d):
    assert Z.vollstaendig(), [a for a in Z.ABSCHNITTE if a not in d]


def test_datei_ist_gueltiges_json_mit_echten_umlauten():
    text = Z.DATEI.read_text(encoding="utf-8")
    json.loads(text)
    assert "wächst" in text and "\\u00e4" not in text


def test_rueckstand_zaehlungen_summieren_sich_auf_die_zahl_der_zufalls_seeds(d):
    n = len(d["rueckstand"]["seeds"])
    for lage in d["rueckstand"]["lagen"].values():
        for z in lage["tabelle"]:
            for last, v in z["lasten"].items():
                assert v["abgebaut"] + v["wächst"] + v["offen"] == n, (z["regel"], z["angabe"], last)


def test_grenzen_in_der_datei_sind_die_exakten(d):
    for name, lage in d["rueckstand"]["lagen"].items():
        assert lage["grenze"] == pytest.approx(E.LAGEN[name].grenze(), abs=1e-6)
    for name, lage in d["kapazitaet"]["lagen"].items():
        assert lage["grenze_exponentiell"] == pytest.approx(E.LAGEN[name].grenze(), abs=1e-6)
    for zelle in d["raster"]["zellen"].values():
        assert zelle["grenze"] == pytest.approx(G.fcfs_grenze_kette(zelle["k"], zelle["needs"], zelle["probs"])[0], abs=2e-6)


def test_auslastung_der_reihe_nach_regel_trifft_die_exakte_grenze(d):
    for name, lage in d["kapazitaet"]["lagen"].items():
        z = next(z for z in lage["laufzeiten"]["exponentiell"] if z["regel"] == "fcfs")
        assert z["auslastung"]["median"] == pytest.approx(lage["grenze_exponentiell"], rel=0.02), name


def test_kapazitaet_hat_jede_streuung_und_jede_angabe(d):
    for lage in d["kapazitaet"]["lagen"].values():
        assert set(lage["laufzeiten"]) == set(C.STREUUNG_NAMEN)
        for zeilen in lage["laufzeiten"].values():
            assert {z["angabe"] for z in zeilen if z["regel"] == "res:20"} == set(C.ANGABE_KURZ)
            assert any(z["regel"] == "fcfs" for z in zeilen) and any(z["regel"] == "age:20" for z in zeilen) and any(z["regel"] == "ff" for z in zeilen)


def test_ansicht_4_findet_zu_jeder_auswahl_einen_wert(d):
    for lage in C.LAGE_NAMEN:
        for streuung in C.STREUUNG_NAMEN:
            for angabe in C.ANGABE_NAMEN:
                assert Z.kapazitaet_wert(lage, streuung, "res:20", angabe) is not None


def test_normallast_hat_die_sechs_lagen_und_alle_regeln(d):
    lagen = d["normallast"]["lagen"]
    assert [(lg["k"], round(100 * lg["anteil_platzzeit"]), round(1000 * lg["last"])) for lg in lagen] == [(16, 20, 481), (16, 20, 619), (8, 20, 680), (8, 50, 534), (4, 50, 642), (16, 50, 451)]
    for lg in lagen:
        regeln = {(z["regel"].split(":")[0], z["angabe"]) for z in lg["zeilen"]}
        assert {("fcfs", "exakt"), ("ff", "exakt"), ("msf", "exakt"), ("age", "exakt"), ("msfq", "exakt"), ("easy", "exakt"), ("easy", "faktor10"), ("easy", "gleich")} <= regeln
        assert lg["grenze"] == pytest.approx(E.lage_eins_oder_k(lg["k"], lg["anteil_platzzeit"]).grenze(), abs=1e-6)
        assert lg["last"] < lg["grenze"]  # alle sechs Lagen liegen unter der Grenze des Reihe-nach-Betriebs


def test_normallast_findet_jede_vorgerechnete_lage_ueber_die_reglerwerte(d):
    for lg in d["normallast"]["lagen"]:
        assert Z.normallast_lage(lg["k"], round(100 * lg["anteil_platzzeit"]), round(100 * lg["last"], 1)) is lg
    assert Z.normallast_lage(16, 20, 50.0) is None


def test_lange_laeufe_haben_mindestens_eine_million_ankuenfte(d):
    assert "1 000 000" in d["lang"]["beschreibung"] and d["lang"]["n"] >= 1000  # `n` ist die Zahl der gezählten Aufträge je Klasse; die Ankünfte stehen in der Beschreibung
    assert (d["lang"]["k"], round(100 * d["lang"]["anteil_platzzeit"]), d["lang"]["last"]) == (16, 20, 0.481)


def test_ausnahme_zaehlt_wie_die_zeilen(d):
    a = d["ausnahme"]
    assert a["schlechter_raster"] == sum(x["schlechter"] for x in a["raster"])
    for v in a["zufall"].values():
        assert v["schlechter"] == sum(x["schlechter"] for x in v["mischungen"]) and v["von"] == len(v["mischungen"])


def test_raster_zaehlung_stimmt_mit_den_zellen(d):
    z = Z.raster_zaehlung()
    assert z["zellen"] == len(d["raster"]["zellen"])
    for p, o in z["ohne"].items():
        assert o["schlechter"] == len(o["namen"]) and o["probe_wie_f7"] == len(o["namen_probe"])
        for n in o["namen"]:
            zelle = d["raster"]["zellen"][n]["ohne"][str(p)]
            g = d["raster"]["zellen"][n]["grenze"]
            assert zelle["auslastung"]["max"] < g and zelle["auslastung"]["mittel"] < g - d["raster"]["schwelle"] + 0.01  # die Datei speichert das Mittel, die Marke beruht auf dem Median


def test_kipp_hat_die_drei_faelle(d):
    k = d["kipp"]
    assert [(f["regel"], f["last"]) for f in k["faelle"]] == [("age:20", 0.65), ("age:30", 0.70), ("ff", 0.65)]
    for f in k["faelle"]:
        assert f["zahl_laeufe"] == len(k["seeds"]) and all(0 <= v <= f["zahl_laeufe"] for v in f["gekippt_bis"].values())
