"""Literaturwerte für die Grenze des Reihe-nach-Betriebs.

* Grosof und Harchol-Balter, „ServerFilling: A better approach to packing multiserver jobs“ (ApPLIED 2023): in der Lage von Abbildung 2 (k = 8, zwei Drittel der Aufträge brauchen
  1 Server, ein Drittel alle 8, Laufzeiten exponentiell) wird „der Reihe nach“ laut Text um 0,6 instabil; hier rechnet die Formel 59,5 %.
* Brauchen alle Aufträge 3 von 4 oder 3 von 8 Servern, laufen höchstens ⌊k/3⌋·3 Server zugleich: 75 % (3 von 4: nur ein Auftrag zugleich, 3/4)."""

import pytest

import mpa_grenze as G


def test_lage_aus_der_veroeffentlichung_liegt_um_sechzig_prozent():
    g = G.fcfs_grenze_1k(8, 1 / 3)
    assert g == pytest.approx(0.595, abs=5e-4)
    kette, _ = G.fcfs_grenze_kette(8, (1, 8), (2 / 3, 1 / 3))
    assert kette == pytest.approx(g, rel=1e-9)
    assert 0.55 < g < 0.65


def test_alle_drei_server_bei_vier_oder_acht_ist_drei_viertel():
    assert G.fcfs_grenze_alle_gleich(4, 3) == 0.75
    assert G.fcfs_grenze_alle_gleich(8, 3) == 0.75
    kette, _ = G.fcfs_grenze_kette(4, (3,), (1.0,))
    assert kette == pytest.approx(0.75, rel=1e-9)
