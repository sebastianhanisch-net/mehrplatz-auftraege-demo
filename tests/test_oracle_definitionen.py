"""Orakel Kennzahlen: jede Kennzahl der App aus einer zweiten Definition nachgerechnet.

* Auslastung als Zeitintegral der belegten Server (Kern) gegen „erledigte Server-Zeit bis zum Ende, geteilt durch k mal Dauer“ aus den Startzeiten,
* mittlere Zahl Wartender gegen Ankunftsrate mal mittlere Wartezeit (Gesetz von Little, hier als exakte Summe über die Aufträge und als Ereignisintegral),
* Wartezeit und Verweilzeit aus den Startzeiten gegen `normallauf`."""

import numpy as np
import pytest

import mpa_evaluation as E
import mpa_inputs as I
import mpa_sim as S


@pytest.mark.parametrize("regel", ["fcfs", "ff", "age:2", "res:2", "easy", "msf"])
def test_auslastung_zeitintegral_gleich_erledigte_serverzeit(regel):
    lage = E.LAGEN["k8_1248"]
    arr, cls, dur = I.ziehe(21, 3000, lage.k, lage.needs, lage.probs, 0.7)
    est = I.angaben("faktor10", dur, 21)
    lauf = S.simuliere(lage.k, lage.needs, regel, arr, cls, dur, est, protokoll=True)
    ende = lauf.t
    start = np.array(lauf.start, float)
    bedarf = np.array([lage.needs[c] for c in cls], float)
    erledigt = np.sum(bedarf * np.clip(np.minimum(start + np.array(dur), ende) - start, 0.0, None))
    assert erledigt / (lage.k * ende) == pytest.approx(lauf.auslastung, rel=1e-9)


def test_little_wartende_im_mittel_gleich_rate_mal_wartezeit():
    lage = E.LAGEN["k8_halb"]
    arr, cls, dur = I.ziehe(4, 20_000, lage.k, lage.needs, lage.probs, 0.5)
    lauf = S.simuliere(lage.k, lage.needs, "ff", arr, cls, dur, protokoll=True)
    arr_a, start = np.array(arr), np.array(lauf.start, float)
    wartezeit = start - arr_a
    assert np.all(wartezeit >= -1e-12)
    # Ereignisintegral der Zahl Wartender (Ankünfte +1, Starts −1) über [0, Ende]
    zeiten = np.concatenate([arr_a, start])
    delta = np.concatenate([np.ones(len(arr_a)), -np.ones(len(start))])
    ordnung = np.lexsort((-delta, zeiten))  # bei gleicher Zeit zuerst die Ankunft
    t, d = zeiten[ordnung], delta[ordnung]
    stand = np.cumsum(d)
    integral = np.sum(stand[:-1] * np.diff(t))
    assert integral == pytest.approx(wartezeit.sum(), rel=1e-9)
    ende = t[-1]
    assert integral / ende == pytest.approx(len(arr) / ende * wartezeit.mean(), rel=1e-9)


@pytest.mark.parametrize("regel,angabe", [("fcfs", "exakt"), ("ff", "exakt"), ("res:2", "faktor10"), ("msfq:3", "exakt")])
def test_normallauf_gleich_nachrechnung_aus_den_startzeiten(regel, angabe):
    lage = E.lage_eins_oder_k(8, 0.5)
    seed, n, warm, bis, last = 13, 6000, 600, 5400, 0.5
    r = E.normallauf(lage, regel, angabe, last, seed, n=n, warm=warm, bis=bis)
    arr, cls, dur = I.ziehe(seed, n, lage.k, lage.needs, lage.probs, last)
    est = I.angaben(angabe, dur, seed) if regel.split(":")[0] in ("res", "easy", "resk") else dur
    start = np.array(S.simuliere(lage.k, lage.needs, regel, arr, cls, dur, est, protokoll=True).start, float)
    w = (start - np.array(arr))[warm:bis]
    c = np.array(cls)[warm:bis]
    d = np.array(dur)[warm:bis]
    assert r["verweil"] == pytest.approx(np.mean(w + d), rel=1e-12)
    assert r["warte_mittel"][0] == pytest.approx(w[c == 0].mean(), rel=1e-12)
    assert r["warte_mittel"][1] == pytest.approx(w[c == 1].mean(), rel=1e-12)
    assert r["warte_p95"][1] == pytest.approx(np.quantile(w[c == 1], 0.95), rel=1e-12)
    assert r["anzahl"] == [int(np.sum(c == 0)), int(np.sum(c == 1))]
