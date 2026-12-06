"""Zugriff auf die vorgerechneten Messreihen (data/mpa_frozen.json, erzeugt von tools/mpa_make_frozen.py).

Alles hier ist „vorgerechnet“: teure Läufe über viele Zufalls-Seeds, die live nicht in unter zwei Sekunden gehen. Jede Zahl, die ein Text der App aus diesen Daten
nennt, kommt über diese Funktionen; die Zufalls-Seeds und die Lauflängen stehen in der Datei selbst."""

import json
import os
from functools import lru_cache
from pathlib import Path

DATEI = Path(os.environ.get("MPA_FROZEN_DATEI") or Path(__file__).resolve().parent / "data" / "mpa_frozen.json")  # die Umgebungsvariable dient nur der Entwicklung mit einer kleinen Datei
ABSCHNITTE = ("raster", "ausnahme", "normallast", "lang", "rueckstand", "kapazitaet", "kipp")


@lru_cache(maxsize=1)
def daten() -> dict:
    return json.loads(DATEI.read_text(encoding="utf-8"))


def vollstaendig() -> bool:
    d = daten()
    return all(a in d for a in ABSCHNITTE)


# ---- Rückstandsprobe (Ansicht 3) ------------------------------------------------------------------------------------------------------------------
def rueckstand_lage(lage: str) -> dict:
    return daten()["rueckstand"]["lagen"][lage]


def rueckstand_zaehlung(lage: str, regel: str, angabe: str, last_prozent: int):
    """(abgebaut, wächst, offen) von 10 Läufen; None, wenn die Kombination nicht vorgerechnet ist."""
    for z in rueckstand_lage(lage)["tabelle"]:
        if z["regel"] == regel and z["angabe"] == angabe:
            v = z["lasten"].get(str(last_prozent))
            return None if v is None else (v["abgebaut"], v["wächst"], v["offen"])
    return None


def rueckstand_zeit_median(lage: str, regel: str, angabe: str, last_prozent: int):
    for z in rueckstand_lage(lage)["tabelle"]:
        if z["regel"] == regel and z["angabe"] == angabe:
            return z["lasten"][str(last_prozent)]["zeit_median"]
    return None


# ---- Auslastung bei Dauerrückstand (Ansicht 4) -----------------------------------------------------------------------------------------------------
def kapazitaet_lage(lage: str) -> dict:
    return daten()["kapazitaet"]["lagen"][lage]


def kapazitaet_zeilen(lage: str, laufzeit: str) -> list:
    return kapazitaet_lage(lage)["laufzeiten"][laufzeit]


def kapazitaet_wert(lage: str, laufzeit: str, regel: str, angabe: str):
    for z in kapazitaet_zeilen(lage, laufzeit):
        if z["regel"] == regel and z["angabe"] == angabe:
            return z["auslastung"]["median"]
    return None


# ---- stetiger Betrieb (Ansicht 2) ------------------------------------------------------------------------------------------------------------------
def normallast_lage(k: int, anteil_prozent: int, last_prozent: float):
    """Die vorgerechnete Lage mit genau diesen Reglerwerten (Anteil in ganzen Prozent, Last in Prozent mit einer Stelle) oder None."""
    for lg in daten()["normallast"]["lagen"]:
        if lg["k"] == k and round(lg["anteil_platzzeit"] * 100) == anteil_prozent and abs(lg["last"] * 100 - last_prozent) < 0.05:
            return lg
    return None


def normallast_zeile(lage: dict, regel_name: str):
    """Zeile der Lage zu einem App-Regelnamen (fcfs, ff, msf, age, res, easy, msfq); bei Angaben die Zeile mit den exakten Angaben, bei easy zusätzlich faktor10/gleich über `normallast_easy`."""
    for z in lage["zeilen"]:
        if z["regel"].split(":")[0] == regel_name and z["angabe"] == "exakt":
            return z
    return None


def normallast_easy(lage: dict, angabe: str):
    for z in lage["zeilen"]:
        if z["regel"] == "easy" and z["angabe"] == angabe:
            return z
    return None


def lang() -> dict:
    return daten()["lang"]


# ---- Befunde über viele Zellen ----------------------------------------------------------------------------------------------------------------------
def raster_zaehlung() -> dict:
    """Zählung über alle Zellen des Rasters (Reservierung mit lückenhaften Angaben gegen „der Reihe nach“)."""
    r = daten()["raster"]
    zellen = r["zellen"]
    nprobe = len(r["seeds_probe"])
    ergebnis = {"zellen": len(zellen), "ohne": {}, "seeds_probe": nprobe}
    for p in r["ohne_prozent"]:
        sch = [n for n, z in zellen.items() if z["ohne"][str(p)]["schlechter"]]
        probe = [n for n, z in zellen.items()
                 if z["fcfs_probe"]["abgebaut"] == nprobe and z["ohne"][str(p)]["probe"]["wächst"] == nprobe]
        ergebnis["ohne"][p] = {"schlechter": len(sch), "namen": sch, "probe_wie_f7": len(probe), "namen_probe": probe}
    return ergebnis


def ausnahme() -> dict:
    return daten()["ausnahme"]


def kipp() -> dict:
    return daten()["kipp"]
