"""Eigener Zufallsgenerator (SplitMix64): gleiche Zufalls-Seeds geben auf jeder Python-Version und Plattform dieselben Folgen (bitgleich, auch bei den Normalzahlen).

Vorlage aus tools/templates/ (geprüft von tests/test_rng_template.py): nach `<präfix>_rng.py` kopieren und umbenennen, nicht hier ändern.
Python-`random` ist für feste Zufalls-Seeds über Versionen hinweg nicht zugesichert; Messreihen der README, die „neu gerechnet“ und exakt verglichen
werden, hängen an solchen Folgen."""

import decimal
import math

MASK = (1 << 64) - 1

# Plattformfest: `math.log` und `math.cos` kommen aus der C-Bibliothek des Systems (Windows: MSVC, Linux: glibc) und weichen in einzelnen Fällen in der
# letzten Binärstelle voneinander ab (gemessen: 139 von 5.000 Normalzahlen). Das kippt später Gleichstände von Plänen und Tauschentscheidungen und
# lässt eine „neu gerechnete“ Messreihe unter Linux von der unter Windows abweichen. Darum rechnen die beiden Funktionen hier mit `decimal`
# (reine Ganzzahlarithmetik, auf jeder Plattform dieselben Bits) und runden einmal auf double. `math.sqrt` ist nach IEEE 754 exakt gerundet und darf bleiben.
_CTX = decimal.Context(prec=45)


def exact_log(x: float) -> float:
    """Natürlicher Logarithmus, für x > 0, auf jeder Plattform bitgleich (praktisch auf das nächste double gerundet)."""
    return float(_CTX.ln(decimal.Decimal(x)))


def exact_cos(x: float) -> float:
    """Kosinus für |x| bis etwa 10, auf jeder Plattform bitgleich (Taylorreihe in 45 Stellen, dann einmal auf double gerundet)."""
    d = decimal.Decimal(x)
    x2 = _CTX.multiply(d, d)
    term = decimal.Decimal(1)
    total = decimal.Decimal(1)
    k = 0
    limit = decimal.Decimal(10) ** -48
    while True:
        k += 2
        term = _CTX.divide(_CTX.multiply(term, x2), k * (k - 1))
        total = _CTX.subtract(total, term) if (k // 2) % 2 == 1 else _CTX.add(total, term)
        if term < limit:
            break
    return float(total)


class SplitMix64:
    def __init__(self, seed: int):
        self.state = seed & MASK

    def next_u64(self) -> int:
        self.state = (self.state + 0x9E3779B97F4A7C15) & MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
        return z ^ (z >> 31)

    def random(self) -> float:
        """Gleichverteilt in [0, 1) mit 53 Bit."""
        return (self.next_u64() >> 11) / float(1 << 53)

    def below(self, n: int) -> int:
        """Ganzzahl in 0..n-1 (Rest der Division; der Fehler 2^-64 · n ist hier ohne Belang)."""
        return self.next_u64() % n

    def shuffle(self, items: list) -> None:
        for i in range(len(items) - 1, 0, -1):
            j = self.below(i + 1)
            items[i], items[j] = items[j], items[i]

    def expovariate(self, mean: float) -> float:
        """Exponentialverteilt mit dem Mittel `mean` (Inversionsverfahren, 1 - u liegt in (0, 1])."""
        return -mean * exact_log(1.0 - self.random())

    def normal(self) -> float:
        """Standardnormalverteilt (Box-Muller)."""
        u1 = max(self.random(), 1e-12)
        u2 = self.random()
        return math.sqrt(-2.0 * exact_log(u1)) * exact_cos(2.0 * math.pi * u2)

    def choice(self, probs) -> int:
        """Index nach den Wahrscheinlichkeiten `probs` (Summe 1)."""
        u = self.random()
        acc = 0.0
        for i, p in enumerate(probs):
            acc += p
            if u < acc:
                return i
        return len(probs) - 1


# ---------------------------------------------------------------------------------------------------------------------
# Zusatz dieser Demo (der Teil oberhalb ist die Vorlage tools/templates/rng_splitmix64_exact.py, unverändert kopiert).
# Für Läufe mit Hunderttausenden Ankünften werden die Gleichverteilten blockweise mit numpy-Ganzzahlen (uint64, Überlauf
# gewollt) erzeugt; sie sind bitgleich zur Folge von `SplitMix64(start).random()` (Test: tests/test_rng.py). Die weitere
# Umrechnung (Logarithmus für Exponentialverteilte) läuft über numpy und kann auf anderen Plattformen in der letzten
# Binärstelle abweichen; Messzahlen aus Zufallsläufen werden deshalb nur als Band geprüft.
import numpy as np  # noqa: E402

_GAMMA = 0x9E3779B97F4A7C15
_M1 = 0xBF58476D1CE4E5B9
_M2 = 0x94D049BB133111EB


def strom_start(zufalls_seed: int, strom: int) -> int:
    """Startzustand des Stroms `strom` (0, 1, 2 ...) zu einem Zufalls-Seed: zwei Mischschritte, damit benachbarte Seeds und Ströme unabhängig wirken."""
    g = SplitMix64((zufalls_seed & MASK) * 0xD1B54A32D192ED03 + (strom + 1) * 0xA0761D6478BD642F)
    g.next_u64()
    return g.next_u64()


def gleichverteilte(zufalls_seed: int, strom: int, n: int) -> np.ndarray:
    """n Gleichverteilte in [0, 1) aus dem Strom (Seed, strom): dieselbe Folge wie `SplitMix64(strom_start(...)).random()` n-mal."""
    z0 = np.uint64(strom_start(zufalls_seed, strom))
    z = z0 + np.arange(1, n + 1, dtype=np.uint64) * np.uint64(_GAMMA)
    z = (z ^ (z >> np.uint64(30))) * np.uint64(_M1)
    z = (z ^ (z >> np.uint64(27))) * np.uint64(_M2)
    z = z ^ (z >> np.uint64(31))
    return (z >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def exponentialverteilte(zufalls_seed: int, strom: int, n: int, mittel: float = 1.0) -> np.ndarray:
    """n Exponentialverteilte mit dem Mittel `mittel` (Inversion, wie `SplitMix64.expovariate`, aber mit dem Logarithmus von numpy)."""
    return -mittel * np.log(1.0 - gleichverteilte(zufalls_seed, strom, n))


def normalverteilte(zufalls_seed: int, strom: int, n: int) -> np.ndarray:
    """n Standardnormalverteilte (Box-Muller, zwei Gleichverteilte je Wert, mit numpy-Funktionen)."""
    u = gleichverteilte(zufalls_seed, strom, 2 * n)
    u1 = np.maximum(u[:n], 1e-12)
    return np.sqrt(-2.0 * np.log(u1)) * np.cos(2.0 * np.pi * u[n:])
