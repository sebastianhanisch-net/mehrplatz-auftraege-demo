"""Schlichte Zweitfassung des Ablaufs, nur aus den Definitionen (Orakel für `mpa_sim`): keine Bäume, keine Warteschlangen je Klasse, keine Hilfsgrößen.

Nach jedem Ereignis (Ankunft oder Ende) wird alles aus der Liste der Wartenden und der Liste der Laufenden neu bestimmt. Langsam (quadratisch), gedacht für
Instanzen mit höchstens einigen hundert Aufträgen. Die Definitionen stehen in den Docstrings; sie sind hier unabhängig von mpa_sim.py aufgeschrieben.

Regeln: fcfs, ff, msf, age:T, res:T, easy, resk:K, msfq:l (wie in mpa_sim). Rückgabe: Startzeit je Auftrag."""

INF = float("inf")


def referenz(k, needs, regel, arr, cls, dur, est=None, vorlauf=0):
    name, _, par = regel.partition(":")
    if name == "easy":
        name, par = "res", "0"
    par = float(par) if par else 0.0
    est = dur if est is None else est
    n = len(arr)
    start = [None] * n
    warten = []  # Indizes in Ankunftsfolge
    laufen = []  # (wahres Ende, Ende laut Angabe, Bedarf, Index)
    t = 0.0
    ia = 0
    phase = [0]  # msfq: 0 kleine, 1 räumen, 2 große

    def bedarf(i):
        return needs[cls[i]]

    def frei():
        return k - sum(x[2] for x in laufen)

    def go(i):
        assert bedarf(i) <= frei(), "Auftrag startet ohne Platz"
        start[i] = t
        warten.remove(i)
        laufen.append((t + dur[i], t + est[i], bedarf(i), i))

    def passende():
        return [j for j in warten if bedarf(j) <= frei()]

    def schattenzeit(h):
        """Frühester Start des Auftrags h laut Angaben: Zeit, zu der nach den angegebenen Enden (nicht vor jetzt) h Server frei sind."""
        f = frei()
        if f >= bedarf(h):
            return t
        for e, c in sorted((max(e, t), c) for _, e, c, _ in laufen):
            f += c
            if f >= bedarf(h):
                return e
        raise AssertionError("h passt nie")

    def plane_res(T):
        """Reservierung für den Ältesten (nach T): ein Nachrücker j startet, wenn der früheste Start von h dadurch nicht später wird."""
        while warten:
            h = warten[0]
            if bedarf(h) <= frei():
                go(h)
                continue
            if not (t - arr[h] > T or T == 0.0):
                p = passende()
                if not p:
                    return
                go(p[0])
                continue
            for j in list(warten[1:]):
                if bedarf(j) > frei():
                    continue
                vorher = schattenzeit(h)
                # j mit seinem Ende laut Angabe zu den Laufenden hinzunehmen
                laufen.append((t + dur[j], t + est[j], bedarf(j), j))
                nachher = schattenzeit(h)
                laufen.pop()
                if nachher <= vorher:
                    go(j)
            return

    def belegung(vormerk):
        """Liste (von, bis, Bedarf) aus Laufenden (Enden laut Angabe, nicht vor jetzt) und bereits eingeplanten Reservierungen."""
        return [(t, max(e, t), c) for _, e, c, _ in laufen] + list(vormerk)

    def frei_zu(vormerk, x):
        return k - sum(c for a, b, c in belegung(vormerk) if a <= x < b)

    def frueher_start(vormerk, laenge, plaetze):
        """Frühester Start s >= t, ab dem plaetze Server über [s, s + laenge) durchgehend frei sind (laut Angaben und bisherigen Reservierungen)."""
        kandidaten = sorted({t} | {b for a, b, c in belegung(vormerk) if b > t and b != INF})
        for s in kandidaten:
            z = s + laenge
            punkte = [s] + [a for a, b, c in belegung(vormerk) if s < a < z]
            if all(frei_zu(vormerk, x) >= plaetze for x in punkte):
                return s
        raise AssertionError("kein Platz gefunden")

    def plane_resk(K):
        """Die ersten K Wartenden starten (wenn sie jetzt dürfen) oder bekommen je den frühesten Start; danach startet ein Nachrücker nur, wenn keine Reservierung später wird."""
        vormerk, zeiten, reserviert = [], [], []
        while len(reserviert) < K:
            rest = [j for j in warten if j not in reserviert]
            if not rest:
                break
            h = rest[0]
            s = frueher_start(vormerk, est[h], bedarf(h))
            if s <= t and bedarf(h) <= frei():
                go(h)
                continue
            reserviert.append(h)
            zeiten.append(s)
            vormerk.append((s, s + est[h], bedarf(h)))
        for j in list(warten):
            if j in reserviert or bedarf(j) > frei():
                continue
            neu_plan, neu = [], []
            for h in reserviert:
                # Nachrücker j als zusätzlich Laufender (jetzt bis Ende laut Angabe) einrechnen
                s = frueher_start_mit(neu_plan, est[h], bedarf(h), [(t, t + est[j], bedarf(j))])
                neu.append(s)
                neu_plan.append((s, s + est[h], bedarf(h)))
            if all(a <= b + 1e-9 for a, b in zip(neu, zeiten)):
                go(j)

    def frueher_start_mit(vormerk, laenge, plaetze, zusatz):
        vormerk2 = list(vormerk) + list(zusatz)
        return frueher_start(vormerk2, laenge, plaetze)

    def plane_msfq(ell):
        """Quickswap: kleine laufen; sind höchstens ell kleine im System und wartet ein großer, wird geräumt (nichts startet), dann laufen alle großen nacheinander."""
        while True:
            kleine = [j for j in warten if bedarf(j) == 1]
            grosse = [j for j in warten if bedarf(j) == k]
            if phase[0] == 0:
                for j in kleine:
                    if frei() >= 1:
                        go(j)
                klein_laufen = sum(1 for x in laufen if x[2] == 1)
                if grosse and (klein_laufen + len([j for j in warten if bedarf(j) == 1])) <= ell:
                    phase[0] = 1
                    continue
                return
            if phase[0] == 1:
                if not any(x[2] == 1 for x in laufen):
                    phase[0] = 2
                    continue
                return
            if frei() == k:
                if grosse:
                    go(grosse[0])
                    return
                phase[0] = 0
                continue
            return

    def plane():
        if name == "fcfs":
            while warten and bedarf(warten[0]) <= frei():
                go(warten[0])
        elif name == "ff":
            for j in list(warten):
                if bedarf(j) <= frei():
                    go(j)
        elif name == "msf":
            for j in sorted(warten, key=lambda x: (-bedarf(x), x)):
                if bedarf(j) <= frei():
                    go(j)
        elif name == "age":
            while warten:
                h = warten[0]
                if bedarf(h) <= frei():
                    go(h)
                    continue
                if t - arr[h] > par:
                    return
                p = passende()
                if not p:
                    return
                go(p[0])
        elif name == "res":
            plane_res(par)
        elif name == "resk":
            plane_resk(int(par))
        elif name == "msfq":
            plane_msfq(int(par))
        else:
            raise ValueError(regel)

    while ia < vorlauf:
        warten.append(ia)
        ia += 1
    if vorlauf:
        plane()
    while ia < n or laufen:
        ta = arr[ia] if ia < n else INF
        td = min((x[0] for x in laufen), default=INF)
        t = min(ta, td)
        while ia < n and arr[ia] <= t:
            warten.append(ia)
            ia += 1
        laufen[:] = [x for x in laufen if x[0] > t]
        plane()
    return start
