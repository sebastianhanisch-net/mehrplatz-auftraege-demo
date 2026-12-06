"""Erzeugte Aufträge: gleiche Zufalls-Seeds, gleiche Aufträge; Eigenschaften der Angabenarten; Verteilungen im Band."""

import numpy as np
import pytest

import mpa_inputs as I
import mpa_rng as R


def test_gleicher_zufalls_seed_gleiche_auftraege_anderer_seed_andere():
    a = I.ziehe(5, 500, 8, (1, 8), (0.9, 0.1), 0.6)
    b = I.ziehe(5, 500, 8, (1, 8), (0.9, 0.1), 0.6)
    c = I.ziehe(6, 500, 8, (1, 8), (0.9, 0.1), 0.6)
    assert a == b and a != c


def test_splitmix64_bekannter_wert():
    """Erste Ausgaben von SplitMix64 mit dem Zustand 0 (Referenzwerte der Veröffentlichung von Steele, Lea und Flood)."""
    assert R.SplitMix64(0).next_u64() == 0xE220A8397B1DCDAF


def test_vektorisierter_strom_gleich_skalarer_erzeugung():
    g = R.SplitMix64(R.strom_start(17, 3))
    skalar = [g.random() for _ in range(200)]
    assert R.gleichverteilte(17, 3, 200) == pytest.approx(skalar, abs=0.0, rel=0.0)
    assert not np.array_equal(R.gleichverteilte(17, 3, 5), R.gleichverteilte(17, 4, 5))


def test_anteil_gross_und_platzzeit():
    q = I.anteil_gross(8, 0.5)
    assert q == pytest.approx(1 / 9)
    assert q * 8 / (q * 8 + (1 - q)) == pytest.approx(0.5)


def test_last_ist_der_anteil_der_server_zeit():
    arr, cls, dur = I.ziehe(9, 60_000, 8, (1, 8), (8 / 9, 1 / 9), 0.5)
    arbeit = sum((8 if c else 1) * d for c, d in zip(cls, dur))
    assert arbeit / (8 * arr[-1]) == pytest.approx(0.5, rel=0.02)


def test_vorlauf_letzter_rueckstandsauftrag_kommt_zur_zeit_null():
    arr, _, _ = I.ziehe(2, 100, 8, (1, 8), (8 / 9, 1 / 9), 0.6, vorlauf=40)
    assert arr[39] == pytest.approx(0.0, abs=1e-12) and arr[0] < 0 and arr[40] > 0


@pytest.mark.parametrize("art", I.LAUFZEIT_ARTEN)
def test_laufzeiten_haben_das_mittel_eins(art):
    d = I.laufzeiten(art, 3, 100_000)
    assert np.mean(d) == pytest.approx(1.0, rel=0.03)
    if art == "fest":
        assert np.all(d == 1.0)
    if art == "gleichverteilt":
        assert d.min() >= 0.5 and d.max() <= 1.5
    if art == "hyperexponentiell":
        assert np.var(d) / np.mean(d) ** 2 == pytest.approx(4.0, rel=0.15)


def test_angabenarten():
    dur = I.laufzeiten("exponentiell", 1, 20_000).tolist()
    d = np.array(dur)
    assert I.angaben("exakt", dur, 1) == dur
    for art, f in (("faktor10", 10), ("faktor100", 100)):
        e = np.array(I.angaben(art, dur, 1))
        assert np.all(e >= d - 1e-12) and np.all(e <= f * d + 1e-9)
    st = np.array(I.angaben("stufen", dur, 1))
    assert np.all(st >= d) and set(np.unique(st)) <= set(I.STUFEN)
    assert set(I.angaben("gleich", dur, 1)) == {I.GROSS}
    for p in (20, 50, 80):
        e = np.array(I.angaben(f"ohne{p}", dur, 1))
        assert np.mean(e == I.GROSS) == pytest.approx(p / 100, abs=0.02)
        assert np.all(e[e != I.GROSS] >= d[e != I.GROSS] - 1e-12)
    s1 = np.array(I.angaben("sigma1", dur, 1))
    assert np.mean(s1 < d) == pytest.approx(0.69, abs=0.02)  # Φ(0,5) = 0,6915: überwiegend zu niedrig
    assert np.mean(s1 / d) == pytest.approx(1.0, rel=0.05)  # im Mittel richtig


def test_unbekannte_art_wird_abgelehnt():
    with pytest.raises(ValueError):
        I.angaben("quatsch", [1.0], 1)
    with pytest.raises(ValueError):
        I.laufzeiten("quatsch", 1, 3)
