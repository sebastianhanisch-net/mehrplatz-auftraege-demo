"""Randfälle, an denen Kernroutinen erfahrungsgemäß brechen: ein Server, keine großen, nur große, alle gleich, Last nahe null, Schwellen am Rand, aufgebrauchte Ankünfte."""

import numpy as np
import pytest

import mpa_constants as C
import mpa_evaluation as E
import mpa_grenze as G
import mpa_inputs as I
import mpa_sim as S


def test_ein_server_alle_regeln_gleich_und_grenze_eins():
    arr, cls, dur = I.ziehe(3, 300, 1, (1,), (1.0,), 0.8)
    est = I.angaben("faktor10", dur, 3)
    erste = S.simuliere(1, (1,), "fcfs", arr, cls, dur, est, protokoll=True).start
    for regel in ("ff", "msf", "age:1", "res:1", "easy", "resk:2"):
        assert S.simuliere(1, (1,), regel, arr, cls, dur, est, protokoll=True).start == pytest.approx(erste), regel
    assert G.fcfs_grenze_alle_gleich(1, 1) == 1.0


def test_keine_grossen_auftraege_formel_lehnt_ab_und_kette_ist_voll():
    with pytest.raises(ValueError):
        G.fcfs_grenze_1k(8, 0.0)
    kette, _ = G.fcfs_grenze_kette(8, (1, 8), (1.0, 0.0))
    assert kette == pytest.approx(1.0)


def test_nur_grosse_auftraege_grenze_eins():
    assert G.fcfs_grenze_1k(8, 1.0) == pytest.approx(1.0)
    kette, _ = G.fcfs_grenze_kette(8, (1, 8), (0.0, 1.0))
    assert kette == pytest.approx(1.0)


def test_alle_brauchen_zwei_von_acht():
    kette, zustaende = G.fcfs_grenze_kette(8, (2,), (1.0,))
    assert kette == pytest.approx(1.0) and zustaende >= 1


def test_bedarf_ausserhalb_von_eins_bis_k_wird_abgelehnt():
    with pytest.raises(ValueError):
        G.fcfs_grenze_kette(4, (1, 5), (0.5, 0.5))
    with pytest.raises(ValueError):
        G.fcfs_grenze_alle_gleich(4, 5)


def test_last_nahe_null_fast_keine_wartezeit():
    lage = E.lage_eins_oder_k(8, 0.5)
    r = E.normallauf(lage, "fcfs", "exakt", 0.02, 5, n=4000, warm=400, bis=3600)
    assert r["warte_mittel"][0] < 0.05 and r["warte_mittel"][1] < 0.2  # ein großer wartet nur, wenn gerade ein kleiner läuft


def test_alle_vier_klassen_auf_acht_servern_laufen_ohne_fehler():
    lage = E.LAGEN["k8_1248"]
    for regel in ("fcfs", "ff", "msf", "age:2", "res:2", "easy", "resk:4"):
        r = E.normallauf(lage, regel, "faktor10", 0.5, 7, n=2000, warm=200, bis=1800)
        assert r["verweil"] > 1.0 and r["offen"] == 0, regel


@pytest.mark.parametrize("ell", C.ELL_WERTE)
def test_schwelle_ell_am_rand(ell):
    k = 8
    w = E.ell_wert(ell, k)
    assert 0 <= w <= k - 1
    r = E.normallauf(E.lage_eins_oder_k(k, 0.5), f"msfq:{w}", "exakt", 0.5, 4, n=2000, warm=200, bis=1800)
    assert r["verweil"] > 1.0


def test_ell_werte_fuer_k_vier():
    assert [E.ell_wert(x, 4) for x in C.ELL_WERTE] == [0, 1, 2, 3]


def test_aufgebrauchte_ankuenfte_zaehlen_nie_als_abgebaut():
    """Zweig-Test: reichen die Ankünfte nicht, um den Rückstand zu bewerten, ist das Ergebnis „offen“, auch wenn das System am Ende leer läuft."""
    lage = E.LAGEN["k8_halb"]
    r = E.rueckstandsprobe(lage, "fcfs", "exakt", 0.3, 1, nmax=E.VORLAUF + 50)
    assert r["status"] == "offen" and r["ankuenfte"] == 50


def test_rueckstandsprobe_baut_ab_und_kippt():
    lage = E.LAGEN["k8_halb"]
    assert E.rueckstandsprobe(lage, "fcfs", "exakt", 0.4, 1)["status"] == "abgebaut"
    assert E.rueckstandsprobe(lage, "fcfs", "exakt", 0.9, 1)["status"] == "wächst"


def test_gleichzeitige_ankuenfte_werden_in_ankunftsfolge_behandelt():
    start = S.simuliere(4, (1, 4), "fcfs", [0.0, 0.0, 0.0], [0, 1, 0], [1.0, 1.0, 1.0], protokoll=True).start
    assert start == [0.0, 1.0, 2.0]


def test_regelparser_lehnt_unbekanntes_ab():
    for schlecht in ("", "foo", "age", "res:abc"):
        with pytest.raises((ValueError, KeyError, IndexError)):
            S.parse_regel(schlecht)


def test_regler_ecken_der_app_rechnen_unter_zwei_sekunden():
    import time

    t0 = time.time()
    E.normallauf(E.lage_eins_oder_k(C.K_MAX, C.ANTEIL_MAX / 100), "res:2", "faktor10", C.LAST_MAX / 100, 1, n=C.LIVE_N, warm=C.LIVE_WARM, bis=C.LIVE_N - C.LIVE_N // 10)
    assert time.time() - t0 < 2.0
    t0 = time.time()
    E.rueckstandsprobe(E.LAGEN["k8_halb"], "res:2", "faktor10", 0.9, 1, verlauf_punkte=240)
    assert time.time() - t0 < 2.0
    assert np.isfinite(E.lage_eins_oder_k(C.K_GRENZE_MAX, 0.8).grenze())
