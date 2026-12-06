"""Eigenschaften der Regeln auf Zufallsinstanzen (feste Zufalls-Seeds): was jede Regel nach ihrer Definition einhalten muss, unabhängig vom Zweitkern."""

import numpy as np
import pytest

import mpa_inputs as I
import mpa_sim as S

MISCHUNGEN = [(4, (1, 4), (0.75, 0.25)), (8, (1, 8), (8 / 9, 1 / 9)), (8, (1, 2, 4, 8), (1, 1, 1, 1)), (6, (1, 2, 3), (3, 2, 1))]


def _instanz(z, n=300, last=1.0):
    k, needs, probs = MISCHUNGEN[z % len(MISCHUNGEN)]
    arr, cls, dur = I.ziehe(700 + z, n, k, needs, probs, last)
    return k, needs, arr, cls, dur


def _starts(k, needs, regel, arr, cls, dur, est=None):
    lauf = S.simuliere(k, needs, regel, arr, cls, dur, est, protokoll=True)
    assert all(s is not None for s in lauf.start), "alle Aufträge müssen starten"
    return np.array(lauf.start)


def _belegt(k, needs, cls, dur, start, t):
    return sum(needs[c] for c, d, s in zip(cls, dur, start) if s <= t < s + d)


@pytest.mark.parametrize("z", range(8))
@pytest.mark.parametrize("regel", ["fcfs", "ff", "msf", "age:2", "res:2", "easy", "resk:3"])
def test_nie_mehr_als_k_server_belegt_und_niemand_startet_vor_der_ankunft(z, regel):
    k, needs, arr, cls, dur = _instanz(z)
    est = I.angaben("faktor10", dur, 1)
    start = _starts(k, needs, regel, arr, cls, dur, est)
    assert np.all(start >= np.array(arr) - 1e-12)
    for t in np.concatenate([start, start + np.array(dur)]):
        assert _belegt(k, needs, cls, dur, start, t) <= k, (regel, t)


@pytest.mark.parametrize("z", range(8))
def test_fcfs_startet_in_ankunftsfolge(z):
    k, needs, arr, cls, dur = _instanz(z)
    start = _starts(k, needs, "fcfs", arr, cls, dur)
    assert np.all(np.diff(start) >= -1e-12)


@pytest.mark.parametrize("z", range(8))
def test_first_fit_laesst_nach_jedem_ereignis_keinen_passenden_zurueck(z):
    k, needs, arr, cls, dur = _instanz(z)
    start = _starts(k, needs, "ff", arr, cls, dur)
    ereignisse = np.unique(np.concatenate([arr, start + np.array(dur)]))
    for t in ereignisse:
        frei = k - _belegt(k, needs, cls, dur, start, t)
        for c, a, s in zip(cls, arr, start):
            if a <= t < s:  # wartet zur Zeit t
                assert needs[c] > frei, (t, c, frei)


@pytest.mark.parametrize("z", range(8))
def test_easy_ist_reservierung_mit_schwelle_null_und_eine_reservierung(z):
    k, needs, arr, cls, dur = _instanz(z)
    est = I.angaben("faktor10", dur, 2)
    a = _starts(k, needs, "easy", arr, cls, dur, est)
    assert np.array_equal(a, _starts(k, needs, "res:0", arr, cls, dur, est))
    assert np.array_equal(a, _starts(k, needs, "resk:1", arr, cls, dur, est))


@pytest.mark.parametrize("z", [1])
def test_in_eins_oder_k_aendern_mehr_reservierungen_die_startzeiten_nicht(z):
    k, needs, arr, cls, dur = _instanz(z, n=600, last=0.9)
    est = I.angaben("faktor10", dur, 3)
    eins = _starts(k, needs, "resk:1", arr, cls, dur, est)
    for kk in (4, 16):
        assert np.array_equal(eins, _starts(k, needs, f"resk:{kk}", arr, cls, dur, est))


@pytest.mark.parametrize("z", range(4))
def test_bei_gleichen_angaben_ist_deren_hoehe_ohne_wirkung(z):
    k, needs, arr, cls, dur = _instanz(z)
    n = len(dur)
    a = _starts(k, needs, "res:1", arr, cls, dur, [1e3] * n)
    b = _starts(k, needs, "res:1", arr, cls, dur, [5e5] * n)
    assert np.array_equal(a, b)


@pytest.mark.parametrize("z", range(4))
def test_harte_sperre_mit_riesiger_schwelle_ist_first_fit_und_mit_null_nahe_fcfs(z):
    k, needs, arr, cls, dur = _instanz(z, last=1.1)
    assert np.array_equal(_starts(k, needs, "age:1e9", arr, cls, dur), _starts(k, needs, "ff", arr, cls, dur))
    fcfs = _starts(k, needs, "fcfs", arr, cls, dur)
    sperre = _starts(k, needs, "age:1e-9", arr, cls, dur)
    # kleinste Schwelle: nur im Augenblick der Ankunft darf gefüllt werden; die Startfolge bleibt fast die der Ankunft
    assert np.mean(np.abs(sperre - fcfs)) < 0.5 * np.mean(np.abs(_starts(k, needs, "ff", arr, cls, dur) - fcfs))


@pytest.mark.parametrize("z", range(8))
def test_bei_exakten_angaben_startet_der_aelteste_nicht_nach_seinem_reservierungstermin(z):
    """Der Älteste h wird zur Zeit t_h (alle früheren gestartet, h angekommen) erstmals Ältester. Passt er nicht, ist der Termin t* der frühste Zeitpunkt, an dem nach den
    (hier exakten) Angaben genug Server frei sind; er startet spätestens dann."""
    k, needs, arr, cls, dur = _instanz(z, n=200, last=1.0)
    start = _starts(k, needs, "easy", arr, cls, dur, dur)
    dur_a = np.array(dur)
    for h in range(len(dur)):
        t_h = max(arr[h], start[:h].max() if h else -np.inf)
        if start[h] <= t_h + 1e-9:
            continue
        laufend = [(start[i] + dur_a[i], needs[cls[i]]) for i in range(len(dur)) if start[i] <= t_h + 1e-9 and start[i] + dur_a[i] > t_h + 1e-9 and (start[i] < t_h - 1e-9 or i < h)]
        frei = k - sum(b for _, b in laufend)
        t_stern = t_h
        for ende, b in sorted(laufend):
            if frei >= needs[cls[h]]:
                break
            frei += b
            t_stern = ende
        assert start[h] <= t_stern + 1e-9, (h, start[h], t_stern)


@pytest.mark.parametrize("ell", [0, 1, 3, 7])
def test_quickswap_gilt_fuer_eins_oder_k_und_startet_alle(ell):
    k, needs = 8, (1, 8)
    arr, cls, dur = I.ziehe(11, 400, k, needs, (8 / 9, 1 / 9), 0.9)
    start = _starts(k, needs, f"msfq:{ell}", arr, cls, dur)
    assert len(start) == 400
    for t in start:
        assert _belegt(k, needs, cls, dur, start, t) <= k


def test_quickswap_verlangt_eins_oder_k():
    arr, cls, dur = I.ziehe(1, 20, 8, (1, 2, 8), (0.5, 0.3, 0.2), 0.5)
    with pytest.raises(AssertionError):
        S.simuliere(8, (1, 2, 8), "msfq:3", arr, cls, dur)
