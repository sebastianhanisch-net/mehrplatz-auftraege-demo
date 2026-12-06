"""Die höchste Last, die „der Reihe nach“ (FCFS) verkraftet: geschlossene Formel für „1 oder k“ und die gesättigte Markov-Kette für beliebige Mischungen.

Voraussetzungen (gelten für jede Zahl dieses Moduls): Poisson-Ankünfte, Laufzeiten exponentialverteilt mit demselben Mittel 1 in jeder Klasse, ein Auftrag hält seine
Server ohne Unterbrechung, unbegrenzter Warteraum. Last = Anteil der Server-Zeit, den die ankommende Arbeit verlangt.

Zwei Rechenwege, die einander prüfen (tests/test_oracle_grenze.py):
  1. `fcfs_grenze_1k`  Erneuerungsrechnung für „1 oder k“: Die Aufträge zerfallen in Blöcke aus L kleinen und einem großen; die mittlere Blockdauer ist
     E = Σ_{l=0..k} p^l·q·H_l + p^(k+1)·(H_k + (1 + p/q)/k) + 1 (p = Anteil kleiner, q = Anteil großer Aufträge, H_l = 1 + 1/2 + … + 1/l),
     die Grenze ist (p + q·k) / (q·E·k).
  2. `fcfs_grenze_kette`  Durchsatz der Kette bei stets vollem Warteraum (Zustand: wie viele je Klasse laufen, Klasse des Ältesten); Last = Durchsatz · mittlerer Bedarf / k.
Eigener Code dieser Demo."""

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve


def harmonisch(n: int) -> list[float]:
    """H_0 … H_n."""
    h = [0.0]
    for i in range(1, n + 1):
        h.append(h[-1] + 1.0 / i)
    return h


def fcfs_grenze_1k(k: int, q: float) -> float:
    """Höchste Last von „der Reihe nach“ bei Bedarf 1 (Anteil 1 − q) oder k (Anteil q), exponentielle Laufzeiten mit Mittel 1."""
    if not 0.0 < q <= 1.0:
        raise ValueError("q muss in (0, 1] liegen")
    if k < 1:
        raise ValueError("k >= 1")
    p = 1.0 - q
    h = harmonisch(k)
    e = sum(p**i * q * h[i] for i in range(k + 1))
    if p > 0:
        e += p ** (k + 1) * (h[k] + (1.0 + p / q) / k)
    e += 1.0
    rate = (1.0 / q) / e
    return rate * (p + q * k) / k


def fcfs_grenze_alle_gleich(k: int, s: int) -> float:
    """Brauchen alle Aufträge s von k Servern: es laufen immer floor(k/s) zugleich, die Grenze ist floor(k/s)·s/k (100 %, wenn s die Zahl k teilt)."""
    if not 1 <= s <= k:
        raise ValueError("1 <= s <= k")
    return (k // s) * s / k


def _nach_starts(laufend, kopf, needs, probs, k):
    """Starte den Ältesten, solange er passt; nach jedem Start wird ein neuer Ältester gezogen. Rückgabe: {(laufend, kopf): Wahrscheinlichkeit}.

    Zustände mit gleichem (laufend, kopf) werden in jeder Stufe zusammengefasst, sonst wüchse die Zahl der Pfade mit der Zahl der Starts exponentiell."""
    ergebnis = {}
    aktuell = {(tuple(laufend), kopf): 1.0}
    while aktuell:
        naechste = {}
        for (lf, h), w in aktuell.items():
            belegt = sum(r * n for r, n in zip(lf, needs))
            if belegt + needs[h] <= k:
                neu = list(lf)
                neu[h] += 1
                neu = tuple(neu)
                for c, pc in enumerate(probs):
                    if pc > 0:
                        naechste[(neu, c)] = naechste.get((neu, c), 0.0) + w * pc
            else:
                ergebnis[(lf, h)] = ergebnis.get((lf, h), 0.0) + w
        aktuell = naechste
    return ergebnis


def fcfs_grenze_kette(k: int, needs, probs) -> tuple[float, int]:
    """Höchste Last von „der Reihe nach“ für beliebige Klassen (Bedarf `needs`, Anteil `probs`), exponentielle Laufzeiten mit Mittel 1.

    Rückgabe: (Last, Zahl der Zustände)."""
    p = np.asarray(probs, float)
    p = p / p.sum()
    needs = list(needs)
    m = len(needs)
    if min(needs) < 1 or max(needs) > k:
        raise ValueError("jeder Bedarf muss zwischen 1 und k liegen")
    start = {}
    for h in range(m):
        if p[h] > 0:
            for z, w in _nach_starts([0] * m, h, needs, p, k).items():
                start[z] = start.get(z, 0.0) + p[h] * w
    index = {z: i for i, z in enumerate(start)}
    zustaende = list(start)
    zeilen, spalten, werte, abgang = [], [], [], []
    pos = 0
    while pos < len(zustaende):
        lf, h = zustaende[pos]
        gesamt = 0.0
        for c in range(m):
            if lf[c] == 0:
                continue
            rate = float(lf[c])
            gesamt += rate
            weniger = list(lf)
            weniger[c] -= 1
            for z, w in _nach_starts(weniger, h, needs, p, k).items():
                if z not in index:
                    index[z] = len(zustaende)
                    zustaende.append(z)
                zeilen.append(pos)
                spalten.append(index[z])
                werte.append(rate * w)
        abgang.append(gesamt)
        pos += 1
    n = len(zustaende)
    zeilen += list(range(n))
    spalten += list(range(n))
    werte += [-a for a in abgang]
    q_matrix = coo_matrix((werte, (zeilen, spalten)), shape=(n, n)).tocsr()
    a = q_matrix.T.tolil()
    a[n - 1, :] = 1.0
    rechts = np.zeros(n)
    rechts[n - 1] = 1.0
    pi = spsolve(a.tocsr(), rechts)
    durchsatz = float(np.dot(pi, abgang))
    return durchsatz * float(np.dot(p, needs)) / k, n


def wachstum_rueckstand(last: float, grenze: float, k: int, needs, probs) -> float:
    """Um wie viele Aufträge je Zeiteinheit der Rückstand bei `last` über `grenze` wächst, wenn „der Reihe nach“ die Grenze als Auslastung erreicht (Last und Grenze als Anteile).

    Ankunftsrate = last·k / mittlerer Bedarf, Abgangsrate = grenze·k / mittlerer Bedarf."""
    p = np.asarray(probs, float)
    p = p / p.sum()
    return (last - grenze) * k / float(np.dot(p, needs))
