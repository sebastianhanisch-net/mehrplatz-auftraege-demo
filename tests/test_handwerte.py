"""Handrechnung: vier Aufträge auf vier Servern und die Zahlen, die sich ohne Simulation herleiten lassen (Brüche, `fractions`).

Die Handwerte stammen aus einer eigenen kleinen Ablaufrechnung aus den Definitionen und stehen hier als feste Zahlen; die Tests prüfen den Kern (`mpa_sim`),
die Formel (`mpa_grenze`) und die Verdikt-Hilfen der App (`mpa_evaluation`) gegen sie."""

from fractions import Fraction as Bruch
from math import isclose

import pytest

import mpa_constants as C
import mpa_evaluation as E
import mpa_grenze as G

K = C.BEISPIEL_K
NAMEN = "ABCD"


def _starts(regel, angabe="exakt"):
    s = E.beispiel_lauf(regel, angabe, C.BEISPIEL, K)
    return [s[n] for n in NAMEN]


def _verweil(starts):
    return [starts[i] - C.BEISPIEL[n][0] + C.BEISPIEL[n][2] for i, n in enumerate(NAMEN)]


def test_h2_vier_auftraege_der_reihe_nach_fuellen_reservieren():
    assert _starts("fcfs") == [0, 4, 6, 6]
    assert _starts("ff") == [0, 7, 2, 2]
    assert _starts("easy") == [0, 4, 2, 6]
    assert [sum(_verweil(_starts(r))) for r in ("fcfs", "ff", "easy")] == [24, 19, 20]
    assert [_verweil(_starts(r))[1] for r in ("fcfs", "ff", "easy")] == [5, 8, 5]


def test_h2_arbeit_der_vier_auftraege():
    assert sum(n * d for _, n, d in C.BEISPIEL.values()) == 23


def test_h3_angaben_aendern_die_reservierung():
    assert _starts("easy", "d_niedrig") == _starts("ff")  # D nennt 2 statt 5: B startet erst bei 7
    assert _starts("easy", "alle_1000") == _starts("fcfs")  # alle nennen dasselbe: wie der Reihe nach
    assert _starts("easy", "alle_doppelt") == _starts("easy")  # alle doppelt so hoch: hier unverändert
    assert _starts("easy", "d_hoch") == _starts("easy")  # D nennt 10: D passt schon mit der wahren Angabe 5 nicht vor die Reservierung (2 + 5 > 4)


def test_h4_schwelle_der_sperre_und_der_reservierung():
    assert _starts("age:0.5") == _starts("fcfs")
    assert _starts("age:2") == _starts("ff")
    assert _starts("res:0.5") == _starts("easy")
    assert _starts("res:2") == _starts("ff")
    assert _starts("age:1") == _starts("ff")  # „länger als T“ ist streng: B wartet bei Zeit 2 genau 1, nicht länger als 1


def test_h1_grenze_bei_zwei_servern_ist_sechs_siebtel():
    zyklus = Bruch(1, 4) + Bruch(1, 4) * (Bruch(1, 1) / 2 + Bruch(3, 2)) + 1  # Block aus L kleinen und einem großen Auftrag
    assert zyklus == Bruch(7, 4)
    assert Bruch(2) / zyklus * Bruch(3, 2) / 2 == Bruch(6, 7)
    assert isclose(G.fcfs_grenze_1k(2, 0.5), 6 / 7, rel_tol=1e-12)


def test_h5_grenze_und_wachstum_bei_acht_servern_halb_halb():
    q = Bruch(1, 9)
    assert 8 * q == 1 - q  # große Aufträge verlangen die Hälfte der Server-Zeit
    g = G.fcfs_grenze_1k(8, float(q))
    assert isclose(g, 0.593748, abs_tol=5e-7)
    assert round(100 * g, 2) == 59.37
    e_bedarf = float((1 - q) + 8 * q)
    wachstum = (0.65 - g) * 8 / e_bedarf
    assert isclose(wachstum, 0.2532, abs_tol=5e-4)
    assert isclose(G.wachstum_rueckstand(0.65, g, 8, (1, 8), (8 / 9, 1 / 9)), wachstum, rel_tol=1e-9)


def test_h6_packbarkeit():
    assert G.fcfs_grenze_alle_gleich(8, 2) == 1.0
    assert G.fcfs_grenze_alle_gleich(8, 3) == 0.75
    assert G.fcfs_grenze_alle_gleich(4, 3) == 0.75


def test_h7_lage_aus_der_literatur():
    assert isclose(G.fcfs_grenze_1k(8, 1 / 3), 0.595, abs_tol=5e-4)


def test_leere_serverzeit_bis_b():
    s = E.beispiel_lauf("fcfs", "exakt", C.BEISPIEL, K)
    assert E.leere_serverzeit_bis(K, C.BEISPIEL, s, "B") == pytest.approx(4 * 4 - 2 * 4)  # bis Zeit 4: 16 Server-Zeit, A belegt 2 Server von 0 bis 4
    f = E.beispiel_lauf("ff", "exakt", C.BEISPIEL, K)
    assert E.leere_serverzeit_bis(K, C.BEISPIEL, f, "B") == pytest.approx(4 * 7 - (2 * 4 + 1 * 2 + 1 * 5))  # A bis 4, C von 2 bis 4, D von 2 bis 7


def test_belegungsbild_nie_mehr_als_k_server():
    for regel in ("fcfs", "ff", "easy", "age:2", "msf"):
        s = E.beispiel_lauf(regel, "exakt", C.BEISPIEL, K)
        rows = E.belegung_zeilen(K, C.BEISPIEL, s)  # wirft, wenn ein Auftrag ohne freie Server startet
        for _, zeilen, _, _ in rows:
            assert len(set(zeilen)) == len(zeilen) and all(0 <= z < K for z in zeilen)
