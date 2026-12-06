"""Ereignissimulation: k gleiche Server, Aufträge mit Bedarf von n Servern gleichzeitig, Startregeln im Vergleich.

Modell: Ein Auftrag der Klasse c braucht needs[c] Server, hält sie während seiner ganzen Laufzeit (kein Unterbrechen, kein Verkleinern) und gibt sie dann
zusammen frei. Der Warteraum ist unbegrenzt, niemand gibt auf. Gerechnet wird mit Ankunftszeiten, Klassen und Laufzeiten, die `mpa_inputs` liefert.

Regeln (Text von `regel`):
  fcfs      der Reihe nach: passt der Älteste nicht, startet niemand
  ff        Lücken füllen (First-Fit): in Ankunftsfolge startet jeder, der gerade passt
  msf       größter Bedarf zuerst (Most Servers First), soweit er passt (nur im Methodenvergleich)
  age:T     harte Sperre: wie ff; wartet der Älteste länger als T (streng) und passt nicht, startet nichts, bis er läuft
  res:T     Reservierung: wie ff; wartet der Älteste länger als T und passt nicht, bekommt er den frühesten Start laut Angaben,
            andere starten nur, wenn sie ihn nach den Angaben nicht verzögern
  easy      EASY-Backfilling = res:0
  resk:K    Reservierungen für die ersten K Wartenden (nach jedem Ereignis neu geplant); resk:1 = easy
  msfq:l    Räumen nach Schwelle (Quickswap, nur „1 oder k“): sind höchstens l kleine im System und wartet ein großer, wird geräumt, dann laufen
            alle wartenden großen nacheinander

Die angegebene Höchstlaufzeit (`est`) benutzen nur res, easy und resk. Sie ändert nie die wirkliche Laufzeit; ein Auftrag wird nicht abgebrochen,
wenn er länger läuft als angegeben (er gilt für die Planung dann als „endet jetzt“).

Aufbau: je Regel eine Einheit (`_plane_*`), dazu die Hilfen `_go`, `_kopf`, `_aeltester_passender`, `_nachruecken`; `simuliere` ruft nur der Reihe nach auf.
Eigener Code dieser Demo (kein Import aus einer anderen Demo oder Messreihe); die Minimum-Baum-Idee („ältester Wartender der Klasse mit Angabe <= x“)
ist ein Standardverfahren, die unabhängige Zweitfassung zur Prüfung steht in tests/reference_sim.py."""

import heapq
from collections import deque
from dataclasses import dataclass, field

INF = float("inf")
TOL = 1e-12  # Toleranz nur für die Baum-Anfrage (relativ zur Zeit); die endgültige Prüfung rechnet exakt (t + Angabe <= Schattenzeit)
JEDER = 1e300  # Schranke für „irgendein Wartender“ in der Baum-Anfrage (Wartende haben endliche Angaben, Nicht-Wartende unendlich)


@dataclass(frozen=True)
class Regel:
    name: str  # fcfs, ff, msf, age, res, resk, msfq
    T: float = 0.0
    K: int = 1
    ell: int = 0


def parse_regel(text: str) -> Regel:
    """'fcfs', 'ff', 'msf', 'easy', 'age:20', 'res:20', 'resk:4', 'msfq:7' -> Regel; ungültige Texte werfen ValueError."""
    name, _, par = text.partition(":")
    if name in ("fcfs", "ff", "msf", "easy"):
        if par:
            raise ValueError(f"{name} hat keinen Parameter: {text}")
        return Regel("res", 0.0) if name == "easy" else Regel(name)
    if name in ("age", "res"):
        t = float(par)
        if t < 0:
            raise ValueError("T muss >= 0 sein")
        return Regel(name, T=t)
    if name == "resk":
        k = int(par)
        if k < 1:
            raise ValueError("K muss >= 1 sein")
        return Regel("resk", K=k)
    if name == "msfq":
        ell = int(par)
        if ell < 0:
            raise ValueError("l muss >= 0 sein")
        return Regel("msfq", ell=ell)
    raise ValueError(f"unbekannte Regel: {text}")


class MinBaum:
    """Segmentbaum über die Indizes 0..n-1 mit dem Minimum der Werte; Wert = Angabe, falls der Auftrag wartet, sonst unendlich."""

    def __init__(self, n: int):
        m = 1
        while m < n:
            m *= 2
        self.m = m
        self.t = [INF] * (2 * m)

    def setze(self, i: int, v: float) -> None:
        t = self.t
        p = i + self.m
        t[p] = v
        p >>= 1
        while p:
            a, b = t[2 * p], t[2 * p + 1]
            w = a if a < b else b
            if t[p] == w:
                return
            t[p] = w
            p >>= 1

    def erster(self, x: float) -> int:
        """Kleinster Index mit Wert <= x, sonst -1."""
        t = self.t
        if not t[1] <= x:
            return -1
        p = 1
        while p < self.m:
            p *= 2
            if not t[p] <= x:
                p += 1
        return p - self.m


@dataclass
class Lauf:
    status: str  # "ende" (alle Ankünfte bearbeitet oder Grenze erreicht), "kippt" (mehr als `kipp` im System), "abgebaut" (höchstens `leer` im System)
    t: float  # Zeit am Ende
    ia: int  # Zahl der angenommenen Aufträge (inklusive Rückstand)
    nsys: int  # Aufträge im System am Ende (wartend und laufend)
    hoechst: int
    auslastung: float  # belegte Server-Zeit / (k · Dauer), ab Zeit 0
    spaet: float  # dasselbe, nur ab dem Ankunftsindex `fenster_ab` (NaN, wenn nicht verlangt)
    start: list | None = None  # Startzeit je Auftrag (None = nicht gestartet), nur mit protokoll=True
    verlauf: list = field(default_factory=list)  # [(Zeit, Aufträge im System)], nur mit verlauf_punkte > 0


class _Sim:
    def __init__(self, k, needs, regel: Regel, arr, cls, dur, est, protokoll):
        self.k, self.needs, self.regel = k, list(needs), regel
        self.arr, self.cls, self.dur, self.est = arr, cls, dur, est
        n, m = len(arr), len(self.needs)
        self.n, self.m = n, m
        self.q = [deque() for _ in range(m)]
        self.wartet = bytearray(n)
        self.start = [None] * n
        self.laufend = {}  # Index -> Ende laut Angabe
        self.ende = []  # Heap (wirkliches Ende, Index)
        self.frei = k
        self.t = 0.0
        self.nsys = 0
        self.baum = [MinBaum(n) for _ in range(m)] if regel.name in ("res", "resk") else None
        self.phase = 0  # msfq: 0 klein, 1 räumen, 2 groß
        self.klein_laufen = 0
        self.klein_warten = 0
        if regel.name == "msfq":
            assert m == 2 and self.needs[0] == 1 and self.needs[1] == k, "msfq gilt nur für „1 oder k“"

    # ---- Hilfen -------------------------------------------------------------------------------------------------------
    def _front(self, c):
        d, w = self.q[c], self.wartet
        while d and not w[d[0]]:
            d.popleft()
        return d[0] if d else -1

    def _kopf(self):
        """(Index, Klasse) des ältesten Wartenden, sonst (-1, -1)."""
        bi, bc = -1, -1
        for c in range(self.m):
            i = self._front(c)
            if i >= 0 and (bi < 0 or i < bi):
                bi, bc = i, c
        return bi, bc

    def _aeltester_passender(self):
        bi = -1
        for c in range(self.m):
            if self.needs[c] <= self.frei:
                i = self._front(c)
                if i >= 0 and (bi < 0 or i < bi):
                    bi = i
        return bi

    def _go(self, i):
        c = self.cls[i]
        self.start[i] = self.t
        self.wartet[i] = 0
        if self.baum is not None:
            self.baum[c].setze(i, INF)
        self.frei -= self.needs[c]
        assert self.frei >= 0
        self.laufend[i] = self.t + self.est[i]
        heapq.heappush(self.ende, (self.t + self.dur[i], i))
        if self.regel.name == "msfq" and c == 0:
            self.klein_laufen += 1
            self.klein_warten -= 1

    def aufnehmen(self, i):
        c = self.cls[i]
        self.wartet[i] = 1
        self.q[c].append(i)
        if self.baum is not None:
            self.baum[c].setze(i, self.est[i])
        self.nsys += 1
        if self.regel.name == "msfq" and c == 0:
            self.klein_warten += 1

    def fertig(self, i):
        del self.laufend[i]
        c = self.cls[i]
        self.frei += self.needs[c]
        self.nsys -= 1
        if self.regel.name == "msfq" and c == 0:
            self.klein_laufen -= 1

    # ---- eine Einheit je Regel ------------------------------------------------------------------------------------------
    def _plane_fcfs(self):
        while True:
            i, c = self._kopf()
            if i < 0 or self.needs[c] > self.frei:
                return
            self._go(i)

    def _plane_ff(self):
        while self.frei:
            j = self._aeltester_passender()
            if j < 0:
                return
            self._go(j)

    def _plane_msf(self):
        for c in sorted(range(self.m), key=lambda x: -self.needs[x]):
            while self.needs[c] <= self.frei:
                i = self._front(c)
                if i < 0:
                    break
                self._go(i)

    def _plane_age_res(self):
        """age:T und res:T: passt der Älteste nicht und wartet er länger als T (bei T = 0 sofort), greift die Sperre bzw. die Reservierung."""
        T = self.regel.T
        while True:
            i, c = self._kopf()
            if i < 0:
                return
            if self.needs[c] <= self.frei:
                self._go(i)
                continue
            if not self.frei:
                return
            if self.t - self.arr[i] > T or T == 0.0:
                if self.regel.name == "res":
                    self._nachruecken(i)
                return
            j = self._aeltester_passender()
            if j < 0:
                return
            self._go(j)

    def _nachruecken(self, h):
        """Der Älteste h passt nicht: frühester Start laut Angaben (Schattenzeit) und überzählige Server (extra) bestimmen, dann nur die starten
        lassen, die h nach den Angaben nicht verzögern (fertig vor der Schattenzeit, oder sie nehmen nur überzählige Server)."""
        needs, cls, est, t = self.needs, self.cls, self.est, self.t
        need = needs[cls[h]]
        f = self.frei
        schatten = None
        for e, j in sorted((max(e, t), j) for j, e in self.laufend.items()):
            if schatten is not None and e > schatten:
                break
            f += needs[cls[j]]
            if schatten is None and f >= need:
                schatten = e
        extra = f - need
        slack = schatten - t
        baum = self.baum
        baum[cls[h]].setze(h, INF)  # der Älteste ist kein Nachrücker
        while self.frei:
            bi, nutzt_extra = -1, False
            for c in range(self.m):
                d = needs[c]
                if d > self.frei:
                    continue
                if d <= extra:
                    j = baum[c].erster(JEDER)
                else:
                    j = baum[c].erster(slack + TOL * (1.0 + abs(schatten)))
                    if j >= 0 and not t + est[j] <= schatten:
                        j = -1
                if j >= 0 and (bi < 0 or j < bi):
                    bi = j
                    nutzt_extra = not (t + est[j] <= schatten)
            if bi < 0:
                break
            if nutzt_extra:
                extra -= needs[cls[bi]]
            self._go(bi)
        baum[cls[h]].setze(h, est[h])

    @staticmethod
    def _passt_ab(profil, s, dauer, d):
        """Sind in [s, s + dauer) durchgehend d Server frei? profil = [[Zeit, frei ab dieser Zeit], ...]."""
        z = s + dauer
        for idx, (a, f) in enumerate(profil):
            b = profil[idx + 1][0] if idx + 1 < len(profil) else INF
            if b <= s:
                continue
            if a >= z:
                break
            if f < d:
                return False
        return True

    @staticmethod
    def _belege(profil, a, b, d):
        """Zieht d Server in [a, b) vom Profil ab (Bruchstellen bei a und b werden eingefügt)."""
        for grenze in (a, b):
            if grenze == INF:
                continue
            for idx, (x, _f) in enumerate(profil):
                if x == grenze:
                    break
                if x > grenze:
                    profil.insert(idx, [grenze, profil[idx - 1][1]])
                    break
            else:
                profil.append([grenze, profil[-1][1]])
        for seg in profil:
            if a <= seg[0] < b:
                seg[1] -= d

    def _plane_resk(self):
        """Reservierungen für die ersten K Wartenden (jeder bekommt den frühesten Start laut Angaben, die späteren sehen die früheren), dann Nachrücken."""
        needs, cls, est, t, baum = self.needs, self.cls, self.est, self.t, self.baum
        profil = [[t, self.frei]]
        f = self.frei
        for e, j in sorted((max(e, t), j) for j, e in self.laufend.items()):
            f += needs[cls[j]]
            if e == profil[-1][0]:
                profil[-1][1] = f
            else:
                profil.append([e, f])
        reserviert = []
        while len(reserviert) < self.regel.K:
            h = -1
            for c in range(self.m):
                j = baum[c].erster(JEDER)
                if j >= 0 and (h < 0 or j < h):
                    h = j
            if h < 0:
                break
            d = needs[cls[h]]
            for s, _f in list(profil):
                if self._passt_ab(profil, s, est[h], d):
                    break
            else:
                s = profil[-1][0]
            if s <= t and d <= self.frei:
                self._belege(profil, t, t + est[h], d)
                self._go(h)
                continue
            self._belege(profil, s, s + est[h], d)
            reserviert.append(h)
            baum[cls[h]].setze(h, INF)
        while self.frei:
            bi = -1
            for c in range(self.m):
                d = needs[c]
                if d > self.frei:
                    continue
                grenze = INF  # erste Zeit, ab der weniger als d Server frei sind: der Nachrücker muss laut Angabe vorher fertig sein
                for a, f in profil:
                    if f < d:
                        grenze = a
                        break
                if grenze < t:
                    continue
                j = baum[c].erster(JEDER if grenze == INF else (grenze - t) + TOL * (1.0 + abs(grenze)))
                if j >= 0 and grenze != INF and not t + est[j] <= grenze:
                    j = -1
                if j >= 0 and (bi < 0 or j < bi):
                    bi = j
            if bi < 0:
                break
            self._belege(profil, t, t + est[bi], needs[cls[bi]])
            self._go(bi)
        for h in reserviert:
            baum[cls[h]].setze(h, est[h])

    def _plane_msfq(self):
        ell = self.regel.ell
        ks, gs = self.q[0], self.q[1]
        while True:
            self._front(0)
            self._front(1)
            if self.phase == 0:
                while ks and self.frei:
                    self._go(ks.popleft())
                    self._front(0)
                if gs and (self.klein_laufen + self.klein_warten) <= ell:
                    self.phase = 1
                    continue
                return
            if self.phase == 1:
                if self.klein_laufen == 0:
                    self.phase = 2
                    continue
                return
            if self.frei == self.k:
                if gs:
                    self._go(gs.popleft())
                    return
                self.phase = 0
                continue
            return

    def plane(self):
        name = self.regel.name
        if name == "fcfs":
            self._plane_fcfs()
        elif name == "ff":
            self._plane_ff()
        elif name == "msf":
            self._plane_msf()
        elif name in ("age", "res"):
            self._plane_age_res()
        elif name == "resk":
            if self.frei:
                self._plane_resk()
        elif name == "msfq":
            self._plane_msfq()


def simuliere(k, needs, regel, arr, cls, dur, est=None, *, vorlauf=0, kipp=None, leer=None, ende_index=None, protokoll=False, fenster_ab=None,
              verlauf_punkte=0) -> Lauf:
    """Läuft, bis alle Ankünfte bearbeitet sind oder eine Grenze erreicht ist.

    vorlauf       die ersten `vorlauf` Aufträge warten schon bei Zeit 0 (Rückstand)
    kipp, leer    Abbruch, wenn mehr als `kipp` bzw. höchstens `leer` Aufträge im System sind. Sind in einem solchen Lauf die Ankünfte aufgebraucht, endet er mit
                  Status "ende" (offen), nie mit "abgebaut": das Leerlaufen nach dem letzten Zugang ist kein Abbau des Rückstands.
    ende_index    Abbruch, sobald so viele Aufträge angenommen sind
    fenster_ab    Ankunftsindex, ab dem `spaet` (Auslastung im späten Fenster) gemessen wird
    verlauf_punkte  höchstens so viele (Zeit, im System)-Punkte aufzeichnen
    Rückgabe: `Lauf`."""
    r = parse_regel(regel) if isinstance(regel, str) else regel
    est = dur if est is None else est
    s = _Sim(k, needs, r, arr, cls, dur, est, protokoll)
    n = s.n
    ia = 0
    while ia < vorlauf:
        s.aufnehmen(ia)
        ia += 1
    if vorlauf:
        s.plane()
    status = "ende"
    arbeit = 0.0
    t_letzt = s.t
    t_anfang = s.t
    hoechst = s.nsys
    marke = None
    verlauf = []
    schritt = max(1, (2 * n) // verlauf_punkte) if verlauf_punkte else 0
    zaehler = 0
    if schritt:
        verlauf.append((s.t, s.nsys))
    arr_ = arr
    while ia < n or s.ende:
        ta = arr_[ia] if ia < n else INF
        td = s.ende[0][0] if s.ende else INF
        tn = ta if ta <= td else td
        arbeit += (k - s.frei) * (tn - t_letzt)
        t_letzt = tn
        s.t = tn
        while ia < n and arr_[ia] <= tn:
            s.aufnehmen(ia)
            ia += 1
        while s.ende and s.ende[0][0] <= tn:
            _, i = heapq.heappop(s.ende)
            s.fertig(i)
        s.plane()
        if s.nsys > hoechst:
            hoechst = s.nsys
        if schritt:
            zaehler += 1
            if zaehler % schritt == 0:
                verlauf.append((tn, s.nsys))
        if kipp is not None and s.nsys > kipp:
            status = "kippt"
            break
        if leer is not None and s.nsys <= leer:
            status = "abgebaut"
            break
        if (leer is not None or kipp is not None) and ia >= n:
            break
        if fenster_ab is not None and marke is None and ia >= fenster_ab:
            marke = (tn, arbeit)
        if ende_index is not None and ia >= ende_index:
            break
    if schritt:
        verlauf.append((s.t, s.nsys))
    spaet = (arbeit - marke[1]) / (k * (s.t - marke[0])) if marke and s.t > marke[0] else float("nan")
    return Lauf(status, s.t, ia, s.nsys, hoechst, arbeit / (k * (s.t - t_anfang)) if s.t > t_anfang else 0.0, spaet,
                s.start if protokoll else None, verlauf)
