"""Orakel Ablauf: die schnelle Simulation (`mpa_sim`, mit Minimum-Baum) gegen die schlichte Zweitfassung aus den Definitionen (`tests/reference_sim.py`).

Verglichen werden die Startzeiten Auftrag für Auftrag auf Zufallsinstanzen mit 60 Aufträgen: 5 Mischungen, 5 Arten der Angabe, 3 Lasten (auch über 100 %,
damit sich lange Warteschlangen bilden), jede Regel. Im Scratch-Lauf des Baus waren es 300 Instanzen zu 80 Aufträgen (siehe README, „Verifikation“)."""

import pytest

import mpa_inputs as I
import mpa_sim as S
from reference_sim import referenz

MISCHUNGEN = [
    (4, [1, 4], [0.75, 0.25]),
    (8, [1, 8], [8 / 9, 1 / 9]),
    (8, [1, 2, 4, 8], [1, 1, 1, 1]),
    (6, [1, 2, 3, 5], [3, 2, 2, 1]),
    (16, [1, 16], [0.97, 0.03]),
]
ARTEN = ["exakt", "faktor10", "gleich", "stufen", "sigma1"]
LASTEN = [0.5, 0.8, 1.2]
REGELN = ["fcfs", "ff", "msf", "age:1.5", "res:1.5", "easy", "resk:1", "resk:3"]


def _instanz(z, n=60):
    k, needs, probs = MISCHUNGEN[z % len(MISCHUNGEN)]
    art = ARTEN[(z // len(MISCHUNGEN)) % len(ARTEN)]
    last = LASTEN[z % len(LASTEN)]
    arr, cls, dur = I.ziehe(1000 + z, n, k, needs, probs, last)
    return k, needs, arr, cls, dur, I.angaben(art, dur, 1000 + z)


@pytest.mark.parametrize("z", range(15))
def test_startzeiten_wie_die_zweitfassung(z):
    k, needs, arr, cls, dur, est = _instanz(z)
    for regel in REGELN:
        schnell = S.simuliere(k, needs, regel, arr, cls, dur, est, protokoll=True).start
        ref = referenz(k, needs, regel, arr, cls, dur, est)
        assert schnell == pytest.approx(ref, abs=1e-9), (z, regel)


def test_quickswap_gegen_die_zweitfassung():
    for z in range(10):
        k = 8
        arr, cls, dur = I.ziehe(300 + z, 80, k, [1, k], [8 / 9, 1 / 9], [0.5, 0.8, 1.2][z % 3])
        for ell in (0, 1, 4, 7):
            schnell = S.simuliere(k, [1, k], f"msfq:{ell}", arr, cls, dur, protokoll=True).start
            assert schnell == pytest.approx(referenz(k, [1, k], f"msfq:{ell}", arr, cls, dur), abs=1e-9), (z, ell)


def test_rueckstandslauf_mit_langer_warteschlange_gegen_die_zweitfassung():
    """Last über 100 % und Rückstand: die Warteschlange wird lang, der Baum wird wirklich gebraucht (sonst bleibt er ungeprüft)."""
    k, needs, probs = 8, [1, 8], [8 / 9, 1 / 9]
    arr, cls, dur = I.ziehe(7, 150, k, needs, probs, 1.1, vorlauf=40)
    est = I.angaben("faktor10", dur, 7)
    for regel in ("ff", "res:2", "easy", "resk:2", "age:2"):
        schnell = S.simuliere(k, needs, regel, arr, cls, dur, est, vorlauf=40, protokoll=True)
        assert schnell.hoechst >= 40
        assert schnell.start == pytest.approx(referenz(k, needs, regel, arr, cls, dur, est, vorlauf=40), abs=1e-9), regel
