"""Rechnet die vorgerechneten Messreihen der App und schreibt sie nach data/mpa_frozen.json.

Aufruf (Python des Test-venv, aus dem Ordner der Demo; ein Prozess, jeder Abschnitt einzeln, damit lange Läufe im Hintergrund laufen können):
  python tools/mpa_make_frozen.py --section raster|ausnahme|normallast|lang|rueckstand|kapazitaet|kipp   [--out data/mpa_frozen.json]
  python tools/mpa_make_frozen.py --check        # rechnet je Abschnitt wenige Zellen neu und vergleicht mit der JSON-Datei (Stand der Plattform, keine Bitgleichheit verlangt)
Die Ausgabe wird abschnittsweise in die Datei eingefügt (die übrigen Abschnitte bleiben). Jede Zahl in README und App, die ein Befund ist, steht hier."""

import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import mpa_evaluation as E  # noqa: E402
import mpa_inputs as I  # noqa: E402

DATEI = ROOT / "data" / "mpa_frozen.json"

# ---- Raster zum Befund „Reservierung mit lückenhaften Angaben kann schlechter sein als der Reihe nach“ ---------------------------------
RASTER_SEEDS = tuple(range(200, 208))
RASTER_K = (4, 8, 16, 32)
RASTER_ANTEIL = (0.10, 0.20, 0.35, 0.50, 0.65, 0.80)
RASTER_OHNE = (20, 50, 80, 95)
RASTER_PROBE_SEEDS = tuple(range(300, 310))
RASTER_ABSTAND = 0.05  # Last der Rückstandsprobe = FCFS-Grenze minus 5 Prozentpunkte
RASTER_SCHWELLE = 0.02  # „schlechter“: Median der Auslastung der Reservierung mehr als 2 Prozentpunkte unter der FCFS-Grenze und alle Läufe darunter

# ---- stetiger Betrieb ----------------------------------------------------------------------------------------------------------------------------
NORMAL_LAGEN = [(16, 0.2, 0.481), (16, 0.2, 0.619), (8, 0.2, 0.68), (8, 0.5, 0.534), (4, 0.5, 0.642), (16, 0.5, 0.451)]
SCHWELLEN_T = (2, 4, 8, 16, 32, 64)
TUNE_SEEDS, EVAL_SEEDS = (1, 2, 3), tuple(range(101, 109))
NORMAL_N, NORMAL_WARM, NORMAL_BIS = 100_000, 10_000, 80_000
LANG_SEEDS = (101, 102, 103)
LANG_N, LANG_WARM, LANG_BIS = 1_000_000, 100_000, 900_000

# ---- Ausnahme: Lücken füllen ist im Mittel schlechter als der Reihe nach --------------------------------------------------------------------
AUSN_K, AUSN_ANTEIL, AUSN_FAKTOR = (4, 8, 16), (0.10, 0.20, 0.35, 0.50, 0.65, 0.80), 0.7
AUSN_SEEDS = (401, 402)
AUSN_ZUFALL, AUSN_ZUFALL_FAKTOREN, AUSN_ZUFALL_SEEDS = 120, (0.6, 0.9), (501, 502)
AUSN_SCHWELLE = 1.02  # „schlechter“: mittlere Verweilzeit von First-Fit mehr als 2 % über der von „der Reihe nach“
AUSN_LANG, AUSN_KURZ = (100_000, 10_000, 80_000), (40_000, 4_000, 36_000)  # (Ankünfte, nicht gezählt, gezählt bis) im Raster bzw. bei den Zufallsmischungen

# ---- Rückstand ----------------------------------------------------------------------------------------------------------------------------------
RUECK_SEEDS = tuple(range(10))
RUECK_LASTEN = (0.55, 0.65, 0.70, 0.80, 0.90)
RUECK_ZEILEN = [
    ("fcfs", "exakt"), ("age:20", "exakt"), ("age:200", "exakt"), ("ff", "exakt"), ("msf", "exakt"), ("msfq:K-1", "exakt"), ("msfq:0", "exakt"),
    ("easy", "exakt"), ("res:20", "exakt"), ("res:20", "faktor10"), ("res:20", "faktor100"), ("res:20", "stufen"), ("res:20", "sigma1"),
    ("res:20", "gleich"), ("res:20", "ohne50"), ("res:20", "ohne80"), ("resk:4", "faktor10"), ("resk:16", "faktor10"),
]

# ---- Auslastung bei Dauerrückstand ---------------------------------------------------------------------------------------------------------------
KAP_SEEDS = tuple(range(40, 48))
KAP_ZEILEN = [("fcfs", "exakt"), ("age:20", "exakt"), ("ff", "exakt")] + [("res:20", a) for a in I.ANGABE_ARTEN]
KAP_LAUFZEITEN = I.LAUFZEIT_ARTEN

# ---- Kippen aus dem leeren System ---------------------------------------------------------------------------------------------------------------
KIPP_SEEDS = tuple(range(20))
KIPP_FAELLE = [("age:20", 0.65), ("age:30", 0.70), ("ff", 0.65)]
KIPP_BIS, KIPP_SCHWELLE = (50_000, 400_000), 2000


if os.environ.get("MPA_SCHNELL"):  # nur zum Entwickeln der App mit einer kleinen Datei (--out data/mpa_frozen_schnell.json): Zahlen daraus sind keine Messwerte
    RASTER_K, RASTER_ANTEIL, RASTER_OHNE, RASTER_SEEDS, RASTER_PROBE_SEEDS = (4, 8), (0.2, 0.5), (50,), (200, 201), (300, 301)
    NORMAL_LAGEN, SCHWELLEN_T, TUNE_SEEDS, EVAL_SEEDS, NORMAL_N, NORMAL_WARM, NORMAL_BIS = NORMAL_LAGEN[:2], (4, 16), (1,), (101, 102), 4000, 400, 3600
    LANG_SEEDS, LANG_N, LANG_WARM, LANG_BIS = (101, 102), 8000, 800, 7200
    RUECK_SEEDS, RUECK_LASTEN = (0, 1), (0.55, 0.65, 0.70, 0.80, 0.90)
    KAP_SEEDS, KIPP_SEEDS, KIPP_BIS = (40, 41), (0, 1), (500, 4000)
    AUSN_K, AUSN_ANTEIL, AUSN_ZUFALL, AUSN_SEEDS, AUSN_ZUFALL_SEEDS = (4,), (0.2, 0.5), 4, (401,), (501,)
    AUSN_LANG, AUSN_KURZ = (4000, 400, 3600), (2000, 200, 1800)


def r(x, n=6):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), n)


def stat(werte):
    w = np.asarray(werte, float)
    return {"mittel": r(w.mean()), "se": r(w.std(ddof=1) / len(w) ** 0.5) if len(w) > 1 else None, "min": r(w.min()), "max": r(w.max())}


def msfq_ell(k, regel):
    return regel.replace("K-1", str(k - 1))


# ---------------------------------------------------------------------------------------------------------------------------------------
def sec_raster():
    mischungen = {}
    for k in RASTER_K:
        for a in RASTER_ANTEIL:
            mischungen[f"k{k}_a{int(round(a * 100))}"] = E.lage_eins_oder_k(k, a)
    mischungen["k8_1248"] = E.LAGEN["k8_1248"]
    mischungen["k8_35"] = E.Lage("k = 8, Größen 3 und 5", 8, (3, 5), (0.5, 0.5))
    mischungen["k16_1_4_16"] = E.Lage("k = 16, Größen 1, 4, 16", 16, (1, 4, 16), (1 / 3, 1 / 3, 1 / 3))
    zellen = {}
    for name, lage in mischungen.items():
        g = lage.grenze()
        fc = [E.auslastung_dauerrueckstand(lage, "fcfs", "exakt", s) for s in RASTER_SEEDS]
        zelle = {"lage": lage.name, "k": lage.k, "needs": list(lage.needs), "probs": [r(p, 8) for p in lage.probs], "grenze": r(g, 6),
                 "fcfs_auslastung": stat(fc), "ohne": {}}
        probe_last = g - RASTER_ABSTAND
        fp = [E.rueckstandsprobe(lage, "fcfs", "exakt", probe_last, s)["status"] for s in RASTER_PROBE_SEEDS]
        zelle["probe_last"] = r(probe_last, 4)
        zelle["fcfs_probe"] = {z: fp.count(z) for z in ("abgebaut", "wächst", "offen")}
        for p in RASTER_OHNE + (100,):
            art = f"ohne{p}"
            u = [E.auslastung_dauerrueckstand(lage, "res:20", art, s) for s in RASTER_SEEDS]
            pr = [E.rueckstandsprobe(lage, "res:20", art, probe_last, s)["status"] for s in RASTER_PROBE_SEEDS]
            zelle["ohne"][str(p)] = {"auslastung": stat(u), "probe": {z: pr.count(z) for z in ("abgebaut", "wächst", "offen")},
                                     "schlechter": bool(np.median(u) < g - RASTER_SCHWELLE and max(u) < g)}
        zellen[name] = zelle
        print(f"raster {name}: G={g:.4f} fcfs={np.mean(fc):.4f} " + " ".join(f"{p}:{zelle['ohne'][str(p)]['auslastung']['mittel']:.3f}" for p in RASTER_OHNE + (100,)), flush=True)
    return {"beschreibung": "Auslastung bei Dauerrückstand (Last 95 %, Rückstand 3000, 40 000 Ankünfte, zweite Hälfte) und Rückstandsprobe bei FCFS-Grenze minus 5 Prozentpunkte",
            "seeds_auslastung": list(RASTER_SEEDS), "seeds_probe": list(RASTER_PROBE_SEEDS), "schwelle": RASTER_SCHWELLE, "abstand": RASTER_ABSTAND,
            "ohne_prozent": list(RASTER_OHNE) + [100], "zellen": zellen}


# ---------------------------------------------------------------------------------------------------------------------------------------
def _normal_serie(lage, regel, angabe, last, seeds, n, warm, bis):
    ds = [E.normallauf(lage, regel, angabe, last, s, n=n, warm=warm, bis=bis) for s in seeds]
    return {
        "verweil": stat([d["verweil"] for d in ds]),
        "warte_mittel": [stat([d["warte_mittel"][c] for d in ds]) for c in range(len(lage.needs))],
        "warte_p95": [r(np.mean([d["warte_p95"][c] for d in ds])) for c in range(len(lage.needs))],
        "offen": int(sum(d["offen"] for d in ds)),
    }, ds


def sec_normallast():
    lagen = []
    for k, anteil, last in NORMAL_LAGEN:
        lage = E.lage_eins_oder_k(k, anteil)
        ells = sorted({0, 1, k // 2, k - 1})
        abgest = {}
        for fam, art, werte in (("age", "exakt", SCHWELLEN_T), ("res", "exakt", SCHWELLEN_T), ("res", "faktor10", SCHWELLEN_T), ("msfq", "exakt", ells)):
            score = {}
            for w in werte:
                regel = f"{fam}:{w}"
                score[w] = np.mean([E.normallauf(lage, regel, art, last, s, n=NORMAL_N, warm=NORMAL_WARM, bis=NORMAL_BIS)["verweil"] for s in TUNE_SEEDS])
            abgest[f"{fam}|{art}"] = min(score, key=score.get)
        faelle = [("fcfs", "exakt"), ("ff", "exakt"), ("msf", "exakt"), (f"age:{abgest['age|exakt']}", "exakt"), (f"msfq:{abgest['msfq|exakt']}", "exakt"),
                  ("easy", "exakt"), ("easy", "faktor10"), ("easy", "gleich"), (f"res:{abgest['res|exakt']}", "exakt"), (f"res:{abgest['res|faktor10']}", "faktor10")]
        zeilen, je_seed = [], {}
        for regel, art in faelle:
            erg, ds = _normal_serie(lage, regel, art, last, EVAL_SEEDS, NORMAL_N, NORMAL_WARM, NORMAL_BIS)
            zeilen.append({"regel": regel, "angabe": art, **erg})
            je_seed[(regel, art)] = [d["verweil"] for d in ds]
        for z in zeilen:  # Unterschied der Verweilzeit zu First-Fit je Zufalls-Seed (gleiche Aufträge), Mittel und Standardfehler
            diff = np.array(je_seed[(z["regel"], z["angabe"])]) - np.array(je_seed[("ff", "exakt")])
            z["gegen_ff"] = {"mittel": r(diff.mean()), "se": r(diff.std(ddof=1) / len(diff) ** 0.5)}
        lagen.append({"k": k, "anteil_platzzeit": anteil, "last": last, "anteil_auftraege": r(lage.probs[1], 6), "grenze": r(lage.grenze(), 6),
                      "abgestimmt": {kk: int(v) for kk, v in abgest.items()}, "zeilen": zeilen})
        print(f"normallast k={k} a={anteil} last={last}: " + ", ".join(f"{z['regel']}/{z['angabe']}={z['verweil']['mittel']:.2f}" for z in zeilen), flush=True)
    return {"beschreibung": "stetiger Betrieb aus dem leeren System, 100 000 Ankünfte, gezählt Index 10 000 bis 80 000; Einstellwerte auf Zufalls-Seeds 1 bis 3 gewählt, bewertet auf 101 bis 108",
            "seeds_abstimmung": list(TUNE_SEEDS), "seeds_bewertung": list(EVAL_SEEDS), "n": NORMAL_N, "lagen": lagen}


def sec_lang():
    k, anteil, last = NORMAL_LAGEN[0]
    lage = E.lage_eins_oder_k(k, anteil)
    out = []
    for regel, art in [("fcfs", "exakt"), ("ff", "exakt"), ("easy", "exakt"), ("msfq:8", "exakt")]:
        erg, ds = _normal_serie(lage, regel, art, last, LANG_SEEDS, LANG_N, LANG_WARM, LANG_BIS)
        out.append({"regel": regel, "angabe": art, **erg, "verweil_je_seed": [r(d["verweil"]) for d in ds]})
        print(f"lang {regel}: {erg['verweil']['mittel']:.3f} {erg['warte_mittel'][1]['mittel']:.1f}", flush=True)
    return {"beschreibung": "lange Läufe der Lage „Füllen schadet“: 1 000 000 Ankünfte, gezählt Index 100 000 bis 900 000", "seeds": list(LANG_SEEDS), "k": k,
            "anteil_platzzeit": anteil, "last": last, "n": LANG_N, "zeilen": out}


# ---------------------------------------------------------------------------------------------------------------------------------------
def sec_rueckstand():
    lagen = {}
    for lname, lage in E.LAGEN.items():
        g = lage.grenze()
        tabelle = []
        for regel, art in RUECK_ZEILEN:
            if regel.startswith("msfq") and not lage.eins_oder_k:
                continue
            regel_k = msfq_ell(lage.k, regel)
            zeile = {"regel": regel_k, "angabe": art, "lasten": {}}
            for last in RUECK_LASTEN:
                res = [E.rueckstandsprobe(lage, regel_k, art, last, s) for s in RUECK_SEEDS]
                z = [x["status"] for x in res]
                zeile["lasten"][f"{int(round(last * 100))}"] = {
                    "abgebaut": z.count("abgebaut"), "wächst": z.count("wächst"), "offen": z.count("offen"),
                    "zeit_median": r(np.median([x["zeit"] for x in res]), 1), "ankuenfte_median": int(np.median([x["ankuenfte"] for x in res]))}
            tabelle.append(zeile)
            print(f"rueckstand {lname} {regel_k} {art}: " + " ".join(f"{lw}:{v['abgebaut']}/{v['wächst']}/{v['offen']}" for lw, v in zeile["lasten"].items()), flush=True)
        lagen[lname] = {"name": lage.name, "k": lage.k, "grenze": r(g, 6), "tabelle": tabelle}
    return {"beschreibung": "Rückstandsprobe: 2000 Aufträge warten, Ankünfte laufen weiter; abgebaut = höchstens 100 im System, wächst = mehr als 4000, offen = keins von beidem",
            "seeds": list(RUECK_SEEDS), "lasten": [int(round(x * 100)) for x in RUECK_LASTEN], "lagen": lagen}


def sec_kapazitaet():
    out = {}
    for lname, lage in E.LAGEN.items():
        g = lage.grenze()
        arten = {}
        for lz in KAP_LAUFZEITEN:
            zeilen = []
            for regel, art in KAP_ZEILEN:
                u = [E.auslastung_dauerrueckstand(lage, regel, art, s, laufzeit_art=lz) for s in KAP_SEEDS]
                zeilen.append({"regel": regel, "angabe": art, "auslastung": {"median": r(np.median(u)), "min": r(min(u)), "max": r(max(u))}})
            arten[lz] = zeilen
            print(f"kapazitaet {lname} {lz}: " + " ".join(f"{z['regel']}/{z['angabe']}={z['auslastung']['median']:.3f}" for z in zeilen), flush=True)
        out[lname] = {"name": lage.name, "k": lage.k, "grenze_exponentiell": r(g, 6), "laufzeiten": arten}
    return {"beschreibung": "Auslastung bei Dauerrückstand: Last 95 %, Rückstand 3000, 40 000 Ankünfte, gezählt in der zweiten Hälfte; Median über 8 Zufalls-Seeds",
            "seeds": list(KAP_SEEDS), "lagen": out}


def sec_kipp():
    lage = E.LAGEN["k8_halb"]
    faelle = []
    for regel, last in KIPP_FAELLE:
        ia = []
        for s in KIPP_SEEDS:
            arr, cls, dur = I.ziehe(s, KIPP_BIS[1], lage.k, lage.needs, lage.probs, last)
            import mpa_sim as S

            lauf = S.simuliere(lage.k, lage.needs, regel, arr, cls, dur, dur, kipp=KIPP_SCHWELLE, ende_index=KIPP_BIS[1])
            ia.append(lauf.ia if lauf.status == "kippt" else None)
        zahlen = {str(b): sum(1 for x in ia if x is not None and x <= b) for b in KIPP_BIS}
        faelle.append({"regel": regel, "last": last, "gekippt_bis": zahlen, "zahl_laeufe": len(KIPP_SEEDS)})
        print(f"kipp {regel} {last}: {zahlen}", flush=True)
    return {"beschreibung": "aus dem leeren System: wie viele von 20 Läufen haben mehr als 2000 Aufträge im System, bis 50 000 bzw. 400 000 Ankünfte (k = 8, 1 oder 8, je halbe Server-Zeit)",
            "seeds": list(KIPP_SEEDS), "schwelle": KIPP_SCHWELLE, "faelle": faelle}


def zufallsmischung(i):
    """Die i-te zufällige Mischung: k in 4..16, 2 bis 4 Größen (die kleinste ist 1), zufällige Anteile an den Aufträgen. Zufall: Strom 60 des Zufalls-Seeds i."""
    import mpa_rng as R

    u = R.gleichverteilte(i, 60, 16)
    k = 4 + int(u[0] * 13)
    nk = 2 + int(u[1] * 3)
    groessen = [1]
    for j in range(nk - 1):
        g = 2 + int(u[2 + j] * (k - 1))
        while g in groessen:
            g = g + 1 if g < k else 2
        groessen.append(g)
    groessen = sorted(groessen)
    w = [0.1 + u[8 + j] for j in range(nk)]
    probs = [x / sum(w) for x in w]
    return E.Lage(f"Zufallsmischung {i}", k, tuple(groessen), tuple(probs))


def _ff_gegen_fcfs(lage, last, seeds, n, warm, bis):
    f = [E.normallauf(lage, "fcfs", "exakt", last, s, n=n, warm=warm, bis=bis)["verweil"] for s in seeds]
    g = [E.normallauf(lage, "ff", "exakt", last, s, n=n, warm=warm, bis=bis)["verweil"] for s in seeds]
    return float(np.mean(f)), float(np.mean(g))


def sec_ausnahme():
    raster = []
    for k in AUSN_K:
        for a in AUSN_ANTEIL:
            lage = E.lage_eins_oder_k(k, a)
            g = lage.grenze()
            last = AUSN_FAKTOR * g
            f, ff = _ff_gegen_fcfs(lage, last, AUSN_SEEDS, *AUSN_LANG)
            raster.append({"k": k, "anteil_platzzeit": a, "last": r(last, 4), "grenze": r(g, 4), "verweil_fcfs": r(f), "verweil_ff": r(ff), "verhaeltnis": r(ff / f),
                           "schlechter": bool(ff > AUSN_SCHWELLE * f)})
            print(f"ausnahme k={k} a={a}: fcfs {f:.3f} ff {ff:.3f} {'SCHLECHTER' if ff > AUSN_SCHWELLE * f else ''}", flush=True)
    zufall = {}
    for faktor in AUSN_ZUFALL_FAKTOREN:
        zaehler, rows = 0, []
        for i in range(AUSN_ZUFALL):
            lage = zufallsmischung(i)
            g = lage.grenze()
            f, ff = _ff_gegen_fcfs(lage, faktor * g, AUSN_ZUFALL_SEEDS, *AUSN_KURZ)
            schlechter = bool(ff > AUSN_SCHWELLE * f)
            zaehler += schlechter
            rows.append({"i": i, "k": lage.k, "needs": list(lage.needs), "verhaeltnis": r(ff / f), "schlechter": schlechter})
        zufall[str(faktor)] = {"schlechter": int(zaehler), "von": AUSN_ZUFALL, "verhaeltnis_max": r(max(x["verhaeltnis"] for x in rows)), "mischungen": rows}
        print(f"ausnahme zufall {faktor}: {zaehler} von {AUSN_ZUFALL}, größtes Verhältnis {max(x['verhaeltnis'] for x in rows):.3f}", flush=True)
    return {"beschreibung": "First-Fit gegen „der Reihe nach“, mittlere Verweilzeit unter der FCFS-Grenze; schlechter = mehr als 2 % darüber",
            "faktor_raster": AUSN_FAKTOR, "seeds_raster": list(AUSN_SEEDS), "raster": raster, "schlechter_raster": int(sum(x["schlechter"] for x in raster)),
            "zufall_seeds": list(AUSN_ZUFALL_SEEDS), "zufall": zufall}


SEKTIONEN = {"raster": sec_raster, "ausnahme": sec_ausnahme, "normallast": sec_normallast, "lang": sec_lang, "rueckstand": sec_rueckstand, "kapazitaet": sec_kapazitaet, "kipp": sec_kipp}


def lade(pfad=DATEI):
    return json.loads(Path(pfad).read_text(encoding="utf-8")) if Path(pfad).exists() else {}


def schreibe(daten, pfad=DATEI):
    Path(pfad).parent.mkdir(parents=True, exist_ok=True)
    Path(pfad).write_text(json.dumps(daten, ensure_ascii=False, indent=1, sort_keys=False) + "\n", encoding="utf-8")


def pruefe():
    """Wenige Zellen je Abschnitt neu rechnen und mit der Datei vergleichen (gleiche Plattform: gleiche Werte bis auf Rundung auf 6 Stellen)."""
    d = lade()
    fehler = 0

    def vergleiche(name, alt, neu, tol=1e-6):
        nonlocal fehler
        ok = abs(alt - neu) <= tol
        print(("ok     " if ok else "ABWEICHUNG ") + f"{name}: Datei {alt}, neu {neu}")
        fehler += 0 if ok else 1

    lage = E.LAGEN["k8_halb"]
    zeile = next(z for z in d["kapazitaet"]["lagen"]["k8_halb"]["laufzeiten"]["exponentiell"] if z["regel"] == "fcfs")
    u = [E.auslastung_dauerrueckstand(lage, "fcfs", "exakt", s) for s in KAP_SEEDS]
    vergleiche("kapazitaet k8_halb fcfs exakt (Median)", zeile["auslastung"]["median"], r(np.median(u)))
    zeile = next(z for z in d["rueckstand"]["lagen"]["k8_halb"]["tabelle"] if z["regel"] == "ff" and z["angabe"] == "exakt")
    z = [E.rueckstandsprobe(lage, "ff", "exakt", 0.65, s)["status"] for s in RUECK_SEEDS]
    vergleiche("rueckstand k8_halb ff 65 % (abgebaut)", zeile["lasten"]["65"]["abgebaut"], z.count("abgebaut"), 0)
    l0 = E.lage_eins_oder_k(16, 0.2)
    zeile = next(z for z in d["normallast"]["lagen"][0]["zeilen"] if z["regel"] == "ff")
    v = [E.normallauf(l0, "ff", "exakt", 0.481, s, n=NORMAL_N, warm=NORMAL_WARM, bis=NORMAL_BIS)["verweil"] for s in EVAL_SEEDS]
    vergleiche("normallast Lage 1 ff (Mittel der Verweilzeit)", zeile["verweil"]["mittel"], r(np.mean(v)))
    zelle = d["raster"]["zellen"]["k8_a50"]
    vergleiche("raster k8_a50 Grenze", zelle["grenze"], r(E.lage_eins_oder_k(8, 0.5).grenze()))
    print(f"GESAMT: {4 + 1} Prüfungen, {fehler} Fehler")
    return 1 if fehler else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--section", choices=list(SEKTIONEN))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", default=str(DATEI))
    a = ap.parse_args()
    if a.check:
        sys.exit(pruefe())
    if not a.section:
        ap.error("--section oder --check angeben")
    t0 = time.time()
    daten = lade(a.out)
    daten[a.section] = SEKTIONEN[a.section]()
    daten["meta"] = {"hinweis": "Vorgerechnet von tools/mpa_make_frozen.py; Zufall: SplitMix64-Ströme (mpa_rng), Zufalls-Seeds je Abschnitt in der Datei"}
    schreibe(daten, a.out)
    print(f"Abschnitt {a.section} fertig in {time.time() - t0:.0f} s -> {a.out}")


if __name__ == "__main__":
    main()
