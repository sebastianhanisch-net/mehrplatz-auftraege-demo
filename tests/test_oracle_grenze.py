"""Orakel Grenze: die höchste Last von „der Reihe nach“ auf drei Wegen, die einander prüfen.

1. Formel für „1 oder k“ (Erneuerungsrechnung, `mpa_grenze.fcfs_grenze_1k`),
2. gesättigte Zustandskette (`mpa_grenze.fcfs_grenze_kette`, rechnet ohne die Formel),
3. Messung: Auslastung bei Dauerrückstand und Zeit, bis ein Rückstand von 2000 auf 4000 wächst, aus der Simulation (`mpa_sim`).
Literaturwerte stehen in `tests/test_literatur_grenze.py`."""

import numpy as np
import pytest

import mpa_evaluation as E
import mpa_grenze as G


@pytest.mark.parametrize("k", [2, 3, 4, 8, 16, 32])
@pytest.mark.parametrize("q", [0.01, 0.1, 1 / 3, 0.5, 0.9])
def test_formel_gleich_kette_fuer_eins_oder_k(k, q):
    kette, zustaende = G.fcfs_grenze_kette(k, (1, k), (1 - q, q))
    assert G.fcfs_grenze_1k(k, q) == pytest.approx(kette, rel=1e-9), (k, q, zustaende)


@pytest.mark.parametrize("k,s", [(4, 1), (4, 3), (8, 2), (8, 3), (8, 5), (16, 5), (16, 16)])
def test_kette_bei_gleichem_bedarf_ist_packbarkeit(k, s):
    kette, _ = G.fcfs_grenze_kette(k, (s,), (1.0,))
    assert kette == pytest.approx(G.fcfs_grenze_alle_gleich(k, s), rel=1e-9)


def test_kette_gegen_unabhaengige_summe_ueber_blocklaengen_bei_mehreren_klassen():
    """Größen 1, 2, 4 auf 4 Servern: die Kette gegen eine ganz andere Rechnung (Simulation des gesättigten Systems: Warteraum immer voll)."""
    needs, probs, k = (1, 2, 4), (0.5, 0.3, 0.2), 4
    rng = np.random.default_rng(5)
    kette, _ = G.fcfs_grenze_kette(k, needs, probs)
    # gesättigtes System: der Älteste startet, sobald er passt; Laufzeiten exponentiell
    n_auftraege = 60_000
    klassen = rng.choice(len(needs), size=n_auftraege, p=probs)
    dauer = rng.exponential(1.0, size=n_auftraege)
    laufend = []  # (Ende, Bedarf)
    t = 0.0
    belegt_zeit = 0.0
    for c, d in zip(klassen, dauer):
        n = needs[c]
        while True:
            laufend = [(e, b) for e, b in laufend if e > t]
            if k - sum(b for _, b in laufend) >= n:
                break
            t = min(e for e, _ in laufend)
        laufend.append((t + d, n))
        belegt_zeit += n * d
    gemessen = belegt_zeit / (k * t)
    assert gemessen == pytest.approx(kette, rel=0.02)


@pytest.mark.parametrize("lage_name", ["k8_halb", "k16_20", "k8_1248"])
def test_auslastung_bei_dauerrueckstand_trifft_die_exakte_grenze(lage_name):
    lage = E.LAGEN[lage_name]
    g = lage.grenze()
    u = [E.auslastung_dauerrueckstand(lage, "fcfs", "exakt", s) for s in (1, 2, 3)]
    assert np.mean(u) == pytest.approx(g, rel=0.02), (lage_name, u, g)


@pytest.mark.parametrize("last", [0.7, 0.8])
def test_rueckstand_waechst_mit_der_rate_der_formel(last):
    """H5: Zeit, bis aus 2000 Wartenden mehr als 4000 im System sind, gegen 2000 / ((Last − Grenze)·k / mittlerer Bedarf); Median über 3 Zufalls-Seeds, 15 %."""
    lage = E.LAGEN["k8_halb"]
    g = lage.grenze()
    rate = (last - g) * lage.k / lage.mittlerer_bedarf
    zeiten = []
    for s in (0, 1, 2):
        r = E.rueckstandsprobe(lage, "fcfs", "exakt", last, s)
        assert r["status"] == "wächst"
        zeiten.append(r["zeit"])
    erwartet = (E.KIPP - E.VORLAUF) / rate
    assert np.median(zeiten) == pytest.approx(erwartet, rel=0.15), (zeiten, erwartet)


def test_unter_der_grenze_baut_sich_der_rueckstand_ab():
    lage = E.LAGEN["k8_halb"]
    for s in (0, 1, 2):
        assert E.rueckstandsprobe(lage, "fcfs", "exakt", 0.5, s)["status"] == "abgebaut"
