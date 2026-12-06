"""Verdikte an von Hand gesetzten Werten: jede Zahl im Text und jede Schwelle der Art steht hier.

Ein Verdikt ist eine reine Funktion (Art, Text) und bekommt berechnete Werte, nicht Zufalls-Seeds. So prüft der Test jede Grenze (genau 2 Prozentpunkte, strenger Vergleich)
und jede genannte Zahl direkt."""

import pytest

import mpa_evaluation as E


def test_zahlenformat_mit_dezimalkomma():
    assert E.zahl(3.14159, 2) == "3,14" and E.zahl(2.0, 0) == "2" and E.prozent(0.59375) == "59,4 %" and E.prozent(0.0154, 2) == "1,54 %"
    assert E.tausend(40000) == "40 000" and E.tausend(999) == "999"


def test_zaehlung_text_drei_zweige():
    assert E.zaehlung_text((10, 0, 0)) == "abgebaut in 10 von 10"
    assert E.zaehlung_text((0, 10, 0)) == "wächst in 10 von 10"
    assert E.zaehlung_text((7, 0, 3)) == "7 abgebaut, 0 wächst, 3 offen (von 10)"
    assert E.zaehlung_text((4, 6, 0)) == "4 abgebaut, 6 wächst (von 10)"
    assert E.zaehlung_text(None) == "nicht vorgerechnet"


def test_verdict_ablauf_nennt_startzeit_und_wer_vorher_startet():
    kind, text = E.verdict_ablauf("Der Reihe nach", False, {"A": 0, "B": 4, "C": 6, "D": 6}, "exakt")
    assert kind == "info" and text == "Mit der Regel „Der Reihe nach“ startet B bei 4; weder C noch D startet vorher."
    assert "C und D starten vorher" in E.verdict_ablauf("Lücken füllen", False, {"A": 0, "B": 7, "C": 2, "D": 2}, "exakt")[1]
    assert "nur C startet vorher" in E.verdict_ablauf("EASY-Backfilling", True, {"A": 0, "B": 4, "C": 2, "D": 6}, "exakt")[1]


def test_verdict_ablauf_gegenfall_zu_niedrige_angabe_nur_bei_reservierung():
    s = {"A": 0, "B": 7, "C": 2, "D": 2}
    mit = E.verdict_ablauf("EASY-Backfilling", True, s, "d_niedrig")[1]
    assert "D nennt 2 und braucht 5" in mit and "B startet deshalb erst bei 7" in mit and "kein Abbruch am Limit" in mit
    assert "D nennt 2" not in E.verdict_ablauf("Lücken füllen", False, s, "d_niedrig")[1]
    assert "D nennt 2" not in E.verdict_ablauf("EASY-Backfilling", True, s, "exakt")[1]


def _z(key, verweil, klein, gross):
    return {"name": key, "key": key, "verweil": verweil, "klein": klein, "gross": gross}


def test_verdict_wartezeit_ff_besser_und_schlechter_mit_den_zahlen():
    kind, text = E.verdict_wartezeit([_z("fcfs", 8.27, 3.0, 10.1), _z("ff", 3.06, 1.2, 4.5)])
    assert kind == "success" and "im Mittel besser als der Reihe nach" in text and "Verweilzeit 3,06 gegen 8,27" in text and "kleine Aufträge warten im Mittel 1,20, große 4,5" in text
    aus = {"faktor": 0.7, "raster_schlecht": 2, "raster_von": 18, "zufall": [(0.6, 0, 120), (0.9, 1, 120)]}
    kind, text = E.verdict_wartezeit([_z("fcfs", 2.84, 1.6, 4.2), _z("ff", 3.79, 1.4, 100.0)], aus)
    assert kind == "warning" and "schlechter als der Reihe nach" in text
    assert "ebenso gezählt: bei 60 % der Grenze" in text and "Last 70 % der Grenze" in text and "in 2 von 18 Lagen" in text and "bei 60 % der Grenze in 0 von 120" in text and "bei 90 % der Grenze in 1 von 120" in text
    assert "Das ist die Ausnahme" not in E.verdict_wartezeit([_z("fcfs", 2.0, 1, 1), _z("ff", 3.0, 1, 1)], None)[1]
    assert "Das ist die Ausnahme" not in E.verdict_wartezeit([_z("fcfs", 3.0, 1, 1), _z("ff", 2.0, 1, 1)], aus)[1]


def test_verdict_wartezeit_gleichstand_ist_nicht_besser():
    assert E.verdict_wartezeit([_z("fcfs", 2.0, 1, 1), _z("ff", 2.0, 1, 1)])[0] == "warning"


def test_verdict_wartezeit_ohne_paar_nennt_die_kuerzeste():
    kind, text = E.verdict_wartezeit([_z("easy", 1.54, 1, 1), _z("age", 2.69, 1, 1)])
    assert kind == "info" and "Kürzeste mittlere Verweilzeit hat hier easy (1,54" in text


def test_verdict_stau_nennt_last_grenze_zaehlung():
    kind, text = E.verdict_stau(0.80, 0.5937, [("Der Reihe nach", (0, 10, 0)), ("Reservierung", (10, 0, 0))], 80)
    assert kind == "info" and "Last 80,0 %" in text and "über der Grenze 59,4 %" in text and "vorgerechnet für 80 %" in text
    assert "Der Reihe nach: wächst in 10 von 10" in text and "Reservierung: abgebaut in 10 von 10" in text
    assert "unter der Grenze" in E.verdict_stau(0.5, 0.5937, [("x", (10, 0, 0))], 55)[1]


def test_verdict_angaben_schwelle_zwei_prozentpunkte():
    assert "mehr als beim Reihe-nach-Betrieb (60,0 %" in E.verdict_angaben("exakt", 0.6201, 0.60, None, "exponentiell")[1]
    kind, text = E.verdict_angaben("exakt", 0.62, 0.60, None, "exponentiell")  # genau 2 Prozentpunkte: noch „so viel“
    assert "so viel wie beim" in text
    kind, text = E.verdict_angaben("20 % ohne", 0.578, 0.60, None, "fest")
    assert kind == "warning" and "weniger als beim Reihe-nach-Betrieb" in text and "Laufzeiten fest" in text and "57,8 %" in text
    assert E.verdict_angaben("exakt", 0.5, 0.5, 0.5, "x")[0] == "info"


def test_verdict_monoton():
    sinkt = {"ohne20": 0.85, "ohne50": 0.68, "ohne80": 0.62, "gleich": 0.60}
    kind, text = E.verdict_monoton(sinkt, "M")
    assert kind == "info" and "20 % ohne 0,850" in text and "alle gleich 0,600" in text
    kind, text = E.verdict_monoton({"ohne20": 0.79, "ohne50": 0.655, "ohne80": 0.622, "gleich": 0.697}, "k = 16")
    assert kind == "warning" and "bei „alle gleich“ ist sie höher als bei „80 % ohne“" in text and "nicht untersucht" in text
    assert E.verdict_monoton({"ohne20": 0.8, "ohne50": 0.7, "ohne80": 0.6, "gleich": 0.603}, "M")[0] == "info"  # Anstieg unter 0,005 zählt nicht


def test_verdict_grenze_nennt_alle_zahlen():
    kind, text = E.verdict_grenze(8, 50, 0.593748, 1 / 9)
    assert kind == "info" and "k = 8" in text and "50 % der Server-Zeit" in text and "11,11 % der Aufträge" in text and "höchstens 59,4 % Last" in text


def test_regel_anzeige_und_regeltext():
    assert E.regel_anzeige("fcfs", 2, "k/2", 8) == "Der Reihe nach"
    assert E.regel_anzeige("age", 20.0, "k/2", 8) == "Harte Sperre nach T = 20"
    assert E.regel_anzeige("res", 0.5, "k/2", 8) == "Reservierung nach T = 0,5"
    assert E.regel_anzeige("msfq", 2, "k/2", 8) == "Quickswap (ℓ = 4)"
    assert E.regel_text("age", T=20.0) == "age:20" and E.regel_text("res", T=0.5) == "res:0.5" and E.regel_text("msfq", ell=3) == "msfq:3" and E.regel_text("easy") == "easy"
    with pytest.raises(ValueError):
        E.regel_text("quatsch")


def test_frozen_regel_key_und_naechste_last():
    assert E.frozen_regel_key("age", 20.0, "k − 1", 8, "exakt") == ("age:20", "exakt")
    assert E.frozen_regel_key("age", 2.0, "k − 1", 8, "exakt") is None
    assert E.frozen_regel_key("res", 20.0, "k − 1", 8, "faktor10") == ("res:20", "faktor10")
    assert E.frozen_regel_key("res", 20.0, "k − 1", 8, "ohne20") is None
    assert E.frozen_regel_key("res", 2.0, "k − 1", 8, "exakt") is None
    assert E.frozen_regel_key("msfq", 2.0, "k − 1", 8, "exakt") == ("msfq:7", "exakt")
    assert E.frozen_regel_key("msfq", 2.0, "0", 8, "exakt") == ("msfq:0", "exakt")
    assert E.frozen_regel_key("msfq", 2.0, "1", 8, "exakt") is None
    assert E.naechste_last(70.0) == 70 and E.naechste_last(70.04) == 70 and E.naechste_last(70.1) is None and E.naechste_last(48.1) is None


def test_raster_satz_und_ausnahme_satz_nennen_die_zaehlung():
    z = {"zellen": 27, "seeds_probe": 10, "ohne": {50: {"schlechter": 4, "probe_wie_f7": 5}}}
    t = E.raster_satz(z, 50)
    assert "27 Lagen" in t and "50 % ohne brauchbare Angabe" in t and "in 4 von 27 Lagen" in t and "in 5 von 27 Lagen" in t and "in allen 10 Läufen" in t
    a = {"faktor": 0.7, "raster_schlecht": 0, "raster_von": 18, "zufall": [(0.6, 0, 120)]}
    assert "in 0 von 18 Lagen" in E.ausnahme_satz(a)
