"""Eingaben der Modellrechnung: Ankünfte, Platzbedarf, Laufzeiten und die angegebenen Höchstlaufzeiten.

Alles ist erzeugt (erfundener Online-Dienst, keine Messdaten). Zeiteinheit: mittlere Laufzeit eines Auftrags = 1.
Zufall nur über `mpa_rng` (SplitMix64, ganzzahlig), nie über `hash()`; die Zufalls-Seeds sind ganze Zahlen.
Eigener Code dieser Demo; die Vorüberlegungen der Messreihe sind nicht importiert."""

import numpy as np

import mpa_rng as R

GROSS = 1e6  # „alle nennen dieselbe, sehr große Höchstlaufzeit“: größer als jede vorkommende Laufzeit, aber noch auflösbar
STUFEN = (1.0, 4.0, 16.0, 64.0, GROSS)  # grobe Stufen für die angegebene Höchstlaufzeit (nächsthöhere Stufe)

# Ströme des Zufalls-Seeds (jeder Zweck zieht aus einem eigenen Strom, damit eine Änderung an einem Zweck die anderen nicht verschiebt)
_S_ANKUNFT, _S_KLASSE, _S_LAUFZEIT, _S_ZWEIG = 0, 1, 2, 3
_S_ANGABE_A, _S_ANGABE_B = 10, 11

LAUFZEIT_ARTEN = ("exponentiell", "gleichverteilt", "fest", "hyperexponentiell")
ANGABE_ARTEN = ("exakt", "faktor10", "faktor100", "stufen", "sigma1", "gleich", "ohne20", "ohne50", "ohne80")
C2_HYPER = 4.0  # Quadrat des Variationskoeffizienten der hyperexponentiellen Laufzeit (Mittel 1)


def anteil_gross(k: int, platzzeit_anteil: float) -> float:
    """Anteil der Aufträge, die alle k Server brauchen, wenn sie `platzzeit_anteil` der Server-Zeit ausmachen (Mittel der Laufzeit gleich).

    Herleitung: q·k / (q·k + (1 − q)) = a  ⇒  q = a / (a + (1 − a)·k)."""
    a = platzzeit_anteil
    return a / (a + (1.0 - a) * k)


def laufzeiten(art: str, seed: int, n: int) -> np.ndarray:
    """n Laufzeiten mit dem Mittel 1 und der Streuung `art`."""
    if art == "exponentiell":
        return R.exponentialverteilte(seed, _S_LAUFZEIT, n)
    if art == "fest":
        return np.ones(n)
    if art == "gleichverteilt":  # gleichverteilt von 0,5 bis 1,5
        return 0.5 + R.gleichverteilte(seed, _S_LAUFZEIT, n)
    if art == "hyperexponentiell":  # zwei Äste mit gleichem Anteil an der Gesamtzeit (balancierte Mittel), c² = 4
        p = 0.5 * (1.0 + np.sqrt((C2_HYPER - 1.0) / (C2_HYPER + 1.0)))
        erster = R.gleichverteilte(seed, _S_ZWEIG, n) < p
        mittel = np.where(erster, 1.0 / (2.0 * p), 1.0 / (2.0 * (1.0 - p)))
        return R.exponentialverteilte(seed, _S_LAUFZEIT, n) * mittel
    raise ValueError(f"unbekannte Laufzeitart: {art}")


def ziehe(seed: int, n: int, k: int, needs, probs, last: float, vorlauf: int = 0, laufzeit_art: str = "exponentiell"):
    """n Aufträge: (Ankunftszeiten, Klassen, Laufzeiten) als Listen.

    `last` = Anteil der Server-Zeit, den die ankommende Arbeit verlangt (Ankunftsrate = last·k / mittlerer Bedarf, mittlere Laufzeit 1).
    `vorlauf` = Zahl der Aufträge, die schon vor Zeit 0 angekommen sind (Rückstand nach einem Ausfall): der letzte von ihnen kommt zur Zeit 0,
    die Ankunftszeiten der früheren sind negativ."""
    p = np.asarray(probs, float)
    p = p / p.sum()
    bedarf = float(np.dot(p, needs))
    rate = last * k / bedarf
    arr = np.cumsum(R.exponentialverteilte(seed, _S_ANKUNFT, n, 1.0 / rate))
    if vorlauf:
        arr = arr - arr[vorlauf - 1]
    u = R.gleichverteilte(seed, _S_KLASSE, n)
    cls = np.searchsorted(np.cumsum(p), u, side="right")
    cls = np.minimum(cls, len(p) - 1)
    dur = laufzeiten(laufzeit_art, seed, n)
    return arr.tolist(), cls.tolist(), dur.tolist()


def angaben(art: str, dur, seed: int) -> list:
    """Die angegebene Höchstlaufzeit je Auftrag. Sie ändert nie die wirkliche Laufzeit; kein Auftrag wird abgebrochen, der länger läuft als angegeben.

    exakt          die wirkliche Laufzeit
    faktorF        Laufzeit mal Zufallsfaktor aus [1, F] (nur zu hoch), z. B. faktor10
    stufen         nächsthöhere Stufe aus 1, 4, 16, 64 und der großen Angabe (nur zu hoch)
    sigmaS         lognormal verrauscht, im Mittel richtig (E = Laufzeit), überwiegend zu niedrig (σ = 1: rund 69 % zu niedrig)
    gleich         alle nennen dieselbe sehr große Angabe (GROSS)
    ohneP          P Prozent der Aufträge nennen nur GROSS, die übrigen Laufzeit mal Faktor aus [1, 10]"""
    d = np.asarray(dur, float)
    n = len(d)
    if art == "exakt":
        e = d
    elif art.startswith("faktor"):
        f = float(art[len("faktor"):])
        e = d * (1.0 + (f - 1.0) * R.gleichverteilte(seed, _S_ANGABE_A, n))
    elif art == "gleich":
        e = np.full(n, GROSS)
    elif art == "stufen":
        e = np.array(STUFEN)[np.searchsorted(np.array(STUFEN), d, side="left")]
    elif art.startswith("sigma"):
        s = float(art[len("sigma"):])
        e = d * np.exp(s * R.normalverteilte(seed, _S_ANGABE_A, n) - s * s / 2.0)
    elif art.startswith("ohne"):
        p = float(art[len("ohne"):]) / 100.0
        e = d * (1.0 + 9.0 * R.gleichverteilte(seed, _S_ANGABE_A, n))
        e = np.where(R.gleichverteilte(seed, _S_ANGABE_B, n) < p, GROSS, e)
    else:
        raise ValueError(f"unbekannte Art der Angabe: {art}")
    return e.tolist()
