"""Kennzahlen der Läufe: Lagen (Mischung aus Aufträgen), stetiger Betrieb, Rückstandsprobe, Auslastung bei Dauerrückstand, Verdikte.

Alle Funktionen sind rein (gleiche Eingabe, gleiche Ausgabe) und enthalten alle Eingaben einschließlich des Zufalls-Seeds im Aufruf, damit `st.cache_data` sie
sicher zwischenspeichern kann. Die Verdikte (`verdict_*`) bilden aus berechneten Zahlen einen Satz mit seinen Voraussetzungen und geben (Art, Text) zurück."""

from dataclasses import dataclass

import numpy as np

import mpa_grenze as G
import mpa_inputs as I
import mpa_sim as S


@dataclass(frozen=True)
class Lage:
    """Mischung der Aufträge: Server, Bedarf je Klasse, Anteil je Klasse an den Aufträgen (nicht an der Server-Zeit)."""

    name: str
    k: int
    needs: tuple
    probs: tuple

    @property
    def eins_oder_k(self) -> bool:
        return len(self.needs) == 2 and self.needs[0] == 1 and self.needs[1] == self.k

    def grenze(self) -> float:
        """Höchste Last, die „der Reihe nach“ verkraftet (exponentielle Laufzeiten): Formel bei „1 oder k“, sonst Kette."""
        if self.eins_oder_k:
            return G.fcfs_grenze_1k(self.k, self.probs[1])
        return G.fcfs_grenze_kette(self.k, self.needs, self.probs)[0]

    @property
    def mittlerer_bedarf(self) -> float:
        p = np.asarray(self.probs, float)
        return float(np.dot(p / p.sum(), self.needs))


def lage_eins_oder_k(k: int, platzzeit_anteil: float, name: str = "") -> Lage:
    """Aufträge brauchen 1 oder alle k Server; die großen machen `platzzeit_anteil` der Server-Zeit aus."""
    q = I.anteil_gross(k, platzzeit_anteil)
    return Lage(name or f"k = {k}, große {platzzeit_anteil:.0%}", k, (1, k), (1.0 - q, q))


# Die drei festen Lagen für Nach dem Stau und Zeitangaben
LAGEN = {
    "k8_halb": lage_eins_oder_k(8, 0.5, "k = 8, 1 oder 8 Server, große je halbe Server-Zeit"),
    "k16_20": lage_eins_oder_k(16, 0.2, "k = 16, 1 oder 16 Server, große 20 % der Server-Zeit"),
    "k8_1248": Lage("k = 8, Größen 1, 2, 4, 8 gleich häufig", 8, (1, 2, 4, 8), (0.25, 0.25, 0.25, 0.25)),
}


def regel_text(name: str, T: float = 0.0, ell: int = 0, K: int = 1) -> str:
    """App-Name der Regel -> Text für `mpa_sim`."""
    if name in ("fcfs", "ff", "msf", "easy"):
        return name
    if name == "age":
        return f"age:{T:g}"
    if name == "res":
        return f"res:{T:g}"
    if name == "resk":
        return f"resk:{K}"
    if name == "msfq":
        return f"msfq:{ell}"
    raise ValueError(name)


def braucht_angaben(regel: str) -> bool:
    return regel.split(":")[0] in ("res", "easy", "resk")


# ---------------------------------------------------------------------------------------------------------------------------------------
# Stetiger Betrieb
# ---------------------------------------------------------------------------------------------------------------------------------------


def normallauf(lage: Lage, regel: str, angabe: str, last: float, seed: int, n: int = 40_000, warm: int = 4_000, bis: int | None = None,
               laufzeit_art: str = "exponentiell") -> dict:
    """Ein Lauf im stetigen Betrieb aus dem leeren System. Gezählt werden die Aufträge mit Index in [warm, bis) (Standard: bis = n − n/10; die ersten `warm` zählen nicht).

    Rückgabe: mittlere Verweilzeit, mittlere Wartezeit und 95-%-Quantil der Wartezeit je Klasse, Zahl gezählter Aufträge je Klasse.
    Verweilzeit = Wartezeit + Laufzeit, Wartezeit = Start − Ankunft. Aufträge, die am Ende noch nicht gestartet sind, werden mit ihrer bisherigen Wartezeit gezählt."""
    bis = n - n // 10 if bis is None else bis
    arr, cls, dur = I.ziehe(seed, n, lage.k, lage.needs, lage.probs, last, laufzeit_art=laufzeit_art)
    est = I.angaben(angabe, dur, seed) if braucht_angaben(regel) else dur
    lauf = S.simuliere(lage.k, lage.needs, regel, arr, cls, dur, est, protokoll=True)
    return kennzahlen_aus_lauf(lage, lauf, arr, cls, dur, warm, bis)


def kennzahlen_aus_lauf(lage: Lage, lauf: S.Lauf, arr, cls, dur, warm: int, bis: int) -> dict:
    a = np.asarray(arr[warm:bis], float)
    c = np.asarray(cls[warm:bis])
    d = np.asarray(dur[warm:bis], float)
    st = np.array([lauf.t if s is None else s for s in lauf.start[warm:bis]], float)
    w = st - a
    out = {"verweil": float(np.mean(w + d)), "gezaehlt": len(w), "offen": int(sum(s is None for s in lauf.start[warm:bis]))}
    m = len(lage.needs)
    out["warte_mittel"] = [float(np.mean(w[c == i])) if np.any(c == i) else float("nan") for i in range(m)]
    out["warte_p95"] = [float(np.quantile(w[c == i], 0.95)) if np.any(c == i) else float("nan") for i in range(m)]
    out["anzahl"] = [int(np.sum(c == i)) for i in range(m)]
    return out


# ---------------------------------------------------------------------------------------------------------------------------------------
# Rückstand
# ---------------------------------------------------------------------------------------------------------------------------------------

VORLAUF, KIPP, LEER, NMAX = 2000, 4000, 100, 250_000


def rueckstandsprobe(lage: Lage, regel: str, angabe: str, last: float, seed: int, verlauf_punkte: int = 0, nmax: int = NMAX) -> dict:
    """„Nach dem Stau“: zur Zeit 0 warten 2000 Aufträge, die Ankünfte laufen weiter. abgebaut = höchstens 100 im System, wächst = mehr als 4000 im System,
    offen = keins von beidem bis alle Ankünfte aufgebraucht sind (aufgebrauchte Ankünfte zählen nie als abgebaut)."""
    arr, cls, dur = I.ziehe(seed, nmax, lage.k, lage.needs, lage.probs, last, vorlauf=VORLAUF)
    est = I.angaben(angabe, dur, seed) if braucht_angaben(regel) else dur
    lauf = S.simuliere(lage.k, lage.needs, regel, arr, cls, dur, est, vorlauf=VORLAUF, kipp=KIPP, leer=LEER, verlauf_punkte=verlauf_punkte)
    status = {"abgebaut": "abgebaut", "kippt": "wächst", "ende": "offen"}[lauf.status]
    return {"status": status, "ankuenfte": lauf.ia - VORLAUF, "zeit": lauf.t, "nsys": lauf.nsys, "verlauf": lauf.verlauf}


def auslastung_dauerrueckstand(lage: Lage, regel: str, angabe: str, seed: int, laufzeit_art: str = "exponentiell", n: int = 40_000,
                               vorlauf: int = 3000, last: float = 0.95) -> float:
    """Auslastung bei Dauerrückstand: Anteil belegter Server-Zeit in der zweiten Hälfte eines Laufs mit 95 % Last und 3000 Aufträgen Anfangsrückstand.
    Für „der Reihe nach“ trifft sie die exakte Grenze bis auf Messrauschen (bei exponentiellen Laufzeiten); für die anderen Regeln ist sie ein Messwert dieses Aufbaus, keine bewiesene Kapazität."""
    arr, cls, dur = I.ziehe(seed, n, lage.k, lage.needs, lage.probs, last, vorlauf=vorlauf, laufzeit_art=laufzeit_art)
    est = I.angaben(angabe, dur, seed) if braucht_angaben(regel) else dur
    lauf = S.simuliere(lage.k, lage.needs, regel, arr, cls, dur, est, vorlauf=vorlauf, ende_index=n - 1, fenster_ab=n // 2)
    return lauf.spaet


# ---------------------------------------------------------------------------------------------------------------------------------------
# Ansicht 1: vier Aufträge von Hand
# ---------------------------------------------------------------------------------------------------------------------------------------


def beispiel_angaben(art: str, dauer: dict) -> dict:
    """Angegebene Höchstlaufzeit je Auftrag A bis D für die Auswahl der Ansicht 1."""
    est = dict(dauer)
    if art == "exakt":
        return est
    if art == "d_niedrig":
        est["D"] = 2.0
    elif art == "d_hoch":
        est["D"] = 10.0
    elif art == "alle_doppelt":
        est = {n: 2.0 * d for n, d in dauer.items()}
    elif art == "alle_1000":
        est = {n: 1000.0 for n in dauer}
    else:
        raise ValueError(art)
    return est


def beispiel_lauf(regel: str, angabe_art: str, beispiel: dict, k: int) -> dict:
    """Startzeiten der vier Aufträge unter einer Regel. Rückgabe: {Name: Startzeit}."""
    namen = list(beispiel)
    bedarf = sorted({v[1] for v in beispiel.values()})
    arr = [beispiel[n][0] for n in namen]
    cls = [bedarf.index(beispiel[n][1]) for n in namen]
    dur = [beispiel[n][2] for n in namen]
    est_d = beispiel_angaben(angabe_art, {n: beispiel[n][2] for n in namen})
    est = [est_d[n] for n in namen]
    lauf = S.simuliere(k, bedarf, regel, arr, cls, dur, est, protokoll=True)
    return dict(zip(namen, lauf.start))


def belegung_zeilen(k: int, jobs: dict, starts: dict) -> list:
    """Für das Belegungsbild: welche Server-Zeilen ein Auftrag belegt. jobs: {Name: (Ankunft, Bedarf, Laufzeit)}, starts: {Name: Startzeit}.

    Jeder Auftrag bekommt beim Start die niedrigsten freien Zeilen. Rückgabe: Liste (Name, [Zeilen], Start, Ende). Nie mehr als k Zeilen zugleich (wird geprüft)."""
    frei_ab = [0.0] * k  # Zeile -> Zeit, ab der sie frei ist
    rows = []
    for n in sorted(jobs, key=lambda x: (starts[x], x)):
        s, need, d = starts[n], jobs[n][1], jobs[n][2]
        zeilen = [i for i in range(k) if frei_ab[i] <= s + 1e-12][:need]
        if len(zeilen) < need:
            raise AssertionError(f"Auftrag {n} startet bei {s} ohne genug freie Server")
        for i in zeilen:
            frei_ab[i] = s + d
        rows.append((n, zeilen, s, s + d))
    return rows


def leere_serverzeit_bis(k: int, jobs: dict, starts: dict, name: str) -> float:
    """Server-Zeit, die von Zeit 0 bis zum Start des Auftrags `name` ungenutzt blieb (k · Start minus belegte Server-Zeit bis dahin)."""
    s = starts[name]
    belegt = 0.0
    for n, (a, need, d) in jobs.items():
        von, bis = starts[n], starts[n] + d
        belegt += need * max(0.0, min(bis, s) - min(von, s))
    return k * s - belegt


# ---------------------------------------------------------------------------------------------------------------------------------------
# Einstellungen der App (hashbar, damit st.cache_data sie als Schlüssel nehmen kann)
# ---------------------------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Einstellungen:
    k: int = 16
    anteil: int = 20  # Prozent der Server-Zeit aus großen Aufträgen
    last: float = 48.1  # Prozent der Server-Zeit
    regeln: tuple = ("fcfs", "ff", "easy")
    t: float = 2.0
    ell: str = "k − 1"
    angabe: str = "faktor10"
    bsp: str = "exakt"
    lage: str = "k8_halb"
    streuung: str = "exponentiell"
    seed: int = 101


def ell_wert(ell: str, k: int) -> int:
    """Regler-Text der Schwelle ℓ -> Zahl: '0', '1', 'k/2', 'k − 1'."""
    return {"0": 0, "1": 1, "k/2": k // 2, "k − 1": k - 1}[ell]


def regel_anzeige(key: str, t: float, ell: str, k: int) -> str:
    """Name der Regel mit ihrer Einstellung, wie die App ihn zeigt."""
    namen = {"fcfs": "Der Reihe nach", "ff": "Lücken füllen", "easy": "EASY-Backfilling", "msf": "Größte zuerst (MSF)"}
    if key in namen:
        return namen[key]
    if key == "age":
        return f"Harte Sperre nach T = {zahl(t, 1 if t != int(t) else 0)}"
    if key == "res":
        return f"Reservierung nach T = {zahl(t, 1 if t != int(t) else 0)}"
    if key == "msfq":
        return f"Quickswap (ℓ = {ell_wert(ell, k)})"
    raise ValueError(key)


def regel_aus_app(key: str, t: float, ell: str, k: int) -> str:
    return regel_text(key, T=t, ell=ell_wert(ell, k))


# ---------------------------------------------------------------------------------------------------------------------------------------
# Verdikte: reine Funktionen (Art, Text); jede Zahl im Text kommt aus den Argumenten
# ---------------------------------------------------------------------------------------------------------------------------------------


def zahl(x: float, nd: int = 1) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.{nd}f}".replace(".", ",")


def tausend(n: int) -> str:
    """Ganze Zahl mit Leerzeichen als Tausendertrenner (wie in den übrigen Texten)."""
    return f"{n:,}".replace(",", " ")


def prozent(x: float, nd: int = 1) -> str:
    """Anteil (0 bis 1) als Prozent mit Dezimalkomma."""
    return zahl(100.0 * x, nd) + " %"


def zaehlung_text(z) -> str:
    """(abgebaut, wächst, offen) aus 10 Läufen -> kurzer Text."""
    if z is None:
        return "nicht vorgerechnet"
    ab, wa, of = z
    n = ab + wa + of
    if ab == n:
        return f"abgebaut in {ab} von {n}"
    if wa == n:
        return f"wächst in {wa} von {n}"
    teile = [f"{ab} abgebaut", f"{wa} wächst"] + ([f"{of} offen"] if of else [])
    return ", ".join(teile) + f" (von {n})"


def verdict_ablauf(regel_name: str, ist_reservierung: bool, starts: dict, bsp: str) -> tuple[str, str]:
    """Ansicht 1: Startzeit von B und wer vorher startet. Gegenfall: eine zu niedrige Angabe von D bei einer Regel mit Reservierung."""
    s_b = starts["B"]
    vor = [n for n in ("C", "D") if starts[n] < s_b]
    wer = {2: "C und D starten vorher", 1: f"nur {vor[0] if vor else ''} startet vorher", 0: "weder C noch D startet vorher"}[len(vor)]
    text = f"Mit der Regel „{regel_name}“ startet B bei {zahl(s_b, 0 if s_b == int(s_b) else 1)}; {wer}."
    if ist_reservierung and bsp == "d_niedrig":
        text += (" D nennt 2 und braucht 5: die Reservierung für B rechnet mit dem Ende von D bei 4, D läuft bis 7 weiter (kein Abbruch am Limit), "
                 f"B startet deshalb erst bei {zahl(s_b, 0 if s_b == int(s_b) else 1)}.")
    return "info", text


def verdict_wartezeit(zeilen: list, ausnahme: dict | None = None) -> tuple[str, str]:
    """Ansicht 2: zeilen = [{"name", "key", "verweil", "klein", "gross"}].
    `ausnahme` (aus den vorgerechneten Daten) = {"raster_schlecht", "raster_von", "zufall": [(Anteil der Grenze, schlecht, von), ...]}."""
    by = {z["key"]: z for z in zeilen}
    voraus = "ein Zufalls-Seed, 40 000 Ankünfte (die ersten 4 000 nicht gezählt), erzeugte Aufträge"
    if "ff" in by and "fcfs" in by:
        ff, fc = by["ff"], by["fcfs"]
        besser = ff["verweil"] < fc["verweil"]
        text = (f"Lücken füllen: kleine Aufträge warten im Mittel {zahl(ff['klein'], 2)}, große {zahl(ff['gross'], 1)}; im Mittel {'besser' if besser else 'schlechter'} als der Reihe nach "
                f"(Verweilzeit {zahl(ff['verweil'], 2)} gegen {zahl(fc['verweil'], 2)}; {voraus}).")
        if not besser and ausnahme:
            text += " " + ausnahme_satz(ausnahme)
        return ("warning" if not besser else "success"), text
    best = min(zeilen, key=lambda z: z["verweil"])
    return "info", f"Kürzeste mittlere Verweilzeit hat hier {best['name']} ({zahl(best['verweil'], 2)}; {voraus}). Wähle „Der Reihe nach“ und „Lücken füllen“ zusammen, um beide zu vergleichen."


def ausnahme_satz(a: dict) -> str:
    """Satz über die Häufigkeit der Ausnahme „Lücken füllen ist im Mittel schlechter“ aus den vorgerechneten Daten."""
    zuf = "; ".join(f"bei {zahl(100 * f, 0)} % der Grenze in {s} von {n} zufälligen Mischungen" for f, s, n in a["zufall"])
    return (f"Das ist die Ausnahme: im vorgerechneten Raster (Last {zahl(100 * a['faktor'], 0)} % der Grenze) lag die mittlere Verweilzeit von Lücken füllen in {a['raster_schlecht']} von {a['raster_von']} Lagen mehr als 2 % über der des Reihe-nach-Betriebs; "
            f"ebenso gezählt: {zuf}. Raster und Zufallsmischungen reichen nur bis k = 16; für größere k ist das nicht gemessen.")


def verdict_stau(last: float, grenze: float, zeilen: list, nahe_last: int) -> tuple[str, str]:
    """Ansicht 3: zeilen = [(Name, (abgebaut, wächst, offen) oder None)]; last und grenze als Anteile."""
    liste = "; ".join(f"{n}: {zaehlung_text(z)}" for n, z in zeilen)
    lage = "über" if last > grenze else "unter"
    return "info", (f"Bei Last {prozent(last)} ({lage} der Grenze {prozent(grenze)} des Reihe-nach-Betriebs; vorgerechnet für {nahe_last} %), Rückstand 2000, je 10 Zufalls-Seeds: {liste}. "
                    "Abgebaut heißt höchstens 100 Aufträge im System, wächst mehr als 4000.")


def verdict_angaben(angabe_name: str, u: float, fcfs_u: float, grenze: float | None, streuung: str) -> tuple[str, str]:
    """Ansicht 4: Auslastung bei Rückstand mit dieser Angabenart gegen „der Reihe nach“ (gemessen)."""
    if u > fcfs_u + 0.02:
        v = "mehr"
    elif u < fcfs_u - 0.02:
        v = "weniger"
    else:
        v = "so viel"
    satz = {"mehr": "mehr als", "weniger": "weniger als", "so viel": "so viel wie"}[v]
    text = (f"Mit der Angabe „{angabe_name}“ sind bei Rückstand {prozent(u)} der Server belegt, {satz} beim Reihe-nach-Betrieb ({prozent(fcfs_u)}; "
            f"Median über 8 Zufalls-Seeds, Laufzeiten {streuung}, Reservierung nach T = 20).")
    return ("warning" if v == "weniger" else "info"), text


def verdict_grenze(k: int, anteil: int, g: float, q: float) -> tuple[str, str]:
    """Ansicht 5."""
    return "info", (f"Der Reihe nach verkraftet diese Mischung (k = {k}, große Aufträge {anteil} % der Server-Zeit, das sind {prozent(q, 2)} der Aufträge) höchstens {prozent(g)} Last "
                    "(Poisson-Ankünfte, exponentielle Laufzeiten, ein Auftrag hält seine Server ohne Unterbrechung).")


# ---------------------------------------------------------------------------------------------------------------------------------------
# Vorgerechnete Daten -> Ausdruck in der App
# ---------------------------------------------------------------------------------------------------------------------------------------


def frozen_regel_key(key: str, t: float, ell: str, k: int, angabe: str) -> tuple[str, str] | None:
    """(Regel, Angabe) der vorgerechneten Rückstandsprobe zu den Reglerwerten der App; None, wenn diese Kombination nicht vorgerechnet ist."""
    if key in ("fcfs", "ff", "msf"):
        return key, "exakt"
    if key == "age":
        return (f"age:{t:g}", "exakt") if t in (20.0, 200.0) else None
    if key == "easy":
        return "easy", "exakt"
    if key == "res":
        return (f"res:{t:g}", angabe) if t == 20.0 and angabe != "ohne20" else None
    if key == "msfq":
        w = ell_wert(ell, k)
        return (f"msfq:{k - 1}", "exakt") if w == k - 1 else (("msfq:0", "exakt") if w == 0 else None)
    return None


def naechste_last(last_prozent: float, werte: tuple = (55, 65, 70, 80, 90)) -> int | None:
    """Die vorgerechnete Last, die genau der eingestellten entspricht (auf 0,05 Prozentpunkte), sonst None."""
    for w in werte:
        if abs(last_prozent - w) < 0.05:
            return w
    return None


def raster_satz(z: dict, ohne: int) -> str:
    """Zählung über alle Zellen des Rasters (Reservierung mit `ohne` % fehlenden Angaben gegen „der Reihe nach“) als Satz."""
    o = z["ohne"][ohne]
    n = z["zellen"]
    return (f"Raster aus {n} Lagen (k und Anteil großer Aufträge), {ohne} % ohne brauchbare Angabe: die Reservierung hatte bei Dauerrückstand in {o['schlechter']} von {n} Lagen "
            f"im Median mehr als 2 Prozentpunkte weniger Auslastung als die exakte Grenze des Reihe-nach-Betriebs (und kein Lauf darüber), und in {o['probe_wie_f7']} von {n} Lagen wuchs der Rückstand bei einer Last 5 Prozentpunkte unter der Grenze "
            f"in allen {z['seeds_probe']} Läufen, den der Reihe nach in allen {z['seeds_probe']} Läufen abbaute.")


def verdict_monoton(werte: dict, lage_name: str) -> tuple[str, str]:
    """Ansicht 4: Auslastung bei Dauerrückstand mit 20, 50, 80 % ohne brauchbare Angabe und bei „alle gleich“ (Median über Zufalls-Seeds); sagt, ob sie mit mehr fehlenden Angaben durchweg sinkt."""
    reihe = [("20 % ohne", werte["ohne20"]), ("50 % ohne", werte["ohne50"]), ("80 % ohne", werte["ohne80"]), ("alle gleich", werte["gleich"])]
    liste = ", ".join(f"{n} {zahl(v, 3)}" for n, v in reihe)
    steigt = [(a[0], b[0]) for a, b in zip(reihe, reihe[1:]) if b[1] > a[1] + 0.005]
    if steigt:
        a, b = steigt[0]
        return "warning", (f"Mischung {lage_name}: {liste}. Mit mehr fehlenden Angaben sinkt die Auslastung hier nicht durchweg: bei „{b}“ ist sie höher als bei „{a}“ (kleine Unterschiede liegen im Rauschen der 8 Zufalls-Seeds). "
                           "Eine Ursache ist nicht untersucht; die App sagt deshalb nicht „mehr Angaben, mehr Auslastung“.")
    return "info", f"Mischung {lage_name}: {liste}. In dieser Mischung sinkt die Auslastung mit mehr fehlenden Angaben; in anderen Mischungen ist das nicht durchweg so (Mischung wechseln)."


def kernfrage_1(k: int, anteil: int, g: float, q: float) -> str:
    return (f"Wer streng der Reihe nach startet, lässt Server leer, sobald der Älteste nicht passt. Für k = {k} und große Aufträge mit {anteil} % der Server-Zeit "
            f"verkraftet das höchstens {prozent(g)} Last (exponentielle Laufzeiten, Ansicht 5); ein Anteil von {prozent(q, 2)} der Aufträge genügt dafür.")


def kernfrage_2(lage: dict | None, n_seeds: int, n_ankuenfte: int) -> str:
    """Wartezeit der großen Aufträge unter Lücken füllen gegen der Reihe nach in einer vorgerechneten Lage."""
    if lage is None:
        return "Für diese Einstellung ist nichts vorgerechnet; Ansicht 2 rechnet live."
    z = {r["regel"]: r for r in lage["zeilen"] if r["angabe"] == "exakt"}
    fc, ff = z["fcfs"], z["ff"]
    return (f"Vorgerechnete Lage k = {lage['k']}, große Aufträge {zahl(100 * lage['anteil_platzzeit'], 0)} % der Server-Zeit, Last {zahl(100 * lage['last'], 1)} % "
            f"(Mittel über {n_seeds} Zufalls-Seeds, {tausend(n_ankuenfte)} Ankünfte je Lauf)." +
            f" Lücken füllen: kleine Aufträge warten {zahl(ff['warte_mittel'][0]['mittel'], 2)}, große {zahl(ff['warte_mittel'][1]['mittel'], 1)}; "
            f"der Reihe nach: kleine {zahl(fc['warte_mittel'][0]['mittel'], 2)}, große {zahl(fc['warte_mittel'][1]['mittel'], 1)}.")


def kernfrage_3(zaehlungen: dict, last: int) -> str:
    """zaehlungen: {Name: (abgebaut, wächst, offen)} bei der vorgerechneten Last (k = 8, 1 oder 8, je halbe Server-Zeit, Rückstand 2000)."""
    liste = "; ".join(f"{n}: {zaehlung_text(z)}" for n, z in zaehlungen.items())
    return (f"Bei {last} % Last (k = 8, 1 oder 8 Server je Auftrag, je halbe Server-Zeit; Grenze des Reihe-nach-Betriebs 59,4 %), Rückstand 2000, je 10 Zufalls-Seeds: {liste}. "
            "Gemessen, nicht bewiesen.")


def kernfrage_4(werte: dict, fcfs: float) -> str:
    """werte: {Angabe: Auslastung bei Dauerrückstand} (k = 8, 1 oder 8, je halbe Server-Zeit, exponentielle Laufzeiten, Reservierung nach T = 20)."""
    liste = "; ".join(f"{n} {zahl(v, 3)}" for n, v in werte.items())
    return (f"Auslastung bei Dauerrückstand (Median über 8 Zufalls-Seeds; Reihe nach {zahl(fcfs, 3)}): {liste}. "
            "Unterscheiden die Angaben kurze von langen Aufträgen, hält die Reservierung die Server belegt; nennen alle dasselbe, liegt sie in dieser Mischung nahe am Reihe-nach-Betrieb (in anderen Mischungen oder bei festen Laufzeiten nicht).")
