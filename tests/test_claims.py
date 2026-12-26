"""Claims-Test: jede Zahl der Befundtabelle in der README gegen die vorgerechneten Daten (`data/mpa_frozen.json`) oder die exakte Rechnung.

Die Zahlen werden hier aus den Daten neu gebildet und im Text der jeweiligen Zeile gesucht (Dezimalkomma, wie in der README). Weicht eine Zahl ab, ist entweder die README
veraltet oder die Messung neu: dann zuerst klären, welche Seite stimmt (`tools/mpa_make_frozen.py --check`), danach den Text nachziehen."""

import re
from pathlib import Path

import pytest

import mpa_evaluation as E
import mpa_frozen as Z

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def zeile(nr):
    m = re.search(rf"^\| {nr} \|.*$", README, flags=re.M)
    assert m, f"Zeile {nr} fehlt in der README"
    return m.group(0)


def f(x, nd=1):
    return f"{x:.{nd}f}".replace(".", ",")


def pc(x, nd=1):
    return f(100 * x, nd)


def enthaelt(nr, *teile):
    text = zeile(nr)
    fehlt = [t for t in teile if t not in text]
    assert not fehlt, f"{nr}: nicht in der README-Zeile: {fehlt}"


@pytest.fixture(scope="module")
def d():
    return Z.daten()


def _rueck(d, lage, regel, angabe):
    return next(z for z in d["rueckstand"]["lagen"][lage]["tabelle"] if z["regel"] == regel and z["angabe"] == angabe)["lasten"]


def _zaehl(lasten, last):
    v = lasten[str(last)]
    return v["abgebaut"], v["wächst"], v["offen"]


def _kap(d, lage, laufzeit, regel, angabe):
    return next(z for z in d["kapazitaet"]["lagen"][lage]["laufzeiten"][laufzeit] if z["regel"] == regel and z["angabe"] == angabe)["auslastung"]["median"]


def test_b1_grenze_und_messung(d):
    g = E.LAGEN["k8_halb"].grenze()
    enthaelt("B1", pc(g, 2), pc(_kap(d, "k8_halb", "exponentiell", "fcfs", "exakt")), "8 Zufalls-Seeds", "40 000 Ankünfte")
    assert len(d["kapazitaet"]["seeds"]) == 8


def test_b2_wachstum(d):
    lage = E.LAGEN["k8_halb"]
    g = lage.grenze()
    lasten = _rueck(d, "k8_halb", "fcfs", "exakt")
    messung, formel, abw = [], [], []
    for last in (65, 70, 80, 90):
        rate = (last / 100 - g) * lage.k / lage.mittlerer_bedarf
        erw = 2000 / rate
        m = lasten[str(last)]["zeit_median"]
        messung.append(f"{m:.0f}")
        formel.append(f"{erw:.0f}")
        abw.append(100 * (1 - m / erw))
    enthaelt("B2", ", ".join(messung[:3]) + " und " + messung[3], ", ".join(formel[:3]) + " und " + formel[3], f"{f(min(abw))} bis {f(max(abw))} %")
    assert len(d["rueckstand"]["seeds"]) == 10


def test_b3_sperre_faellt_zurueck(d):
    for regel in ("fcfs", "age:20", "age:200"):
        lasten = _rueck(d, "k8_halb", regel, "exakt")
        assert _zaehl(lasten, 55) == (10, 0, 0)
        for last in (65, 70, 80, 90):
            assert _zaehl(lasten, last) == (0, 10, 0), (regel, last)
    enthaelt("B3", pc(_kap(d, "k8_halb", "exponentiell", "age:20", "exakt")))
    assert _kap(d, "k8_halb", "exponentiell", "age:20", "exakt") == _kap(d, "k8_halb", "exponentiell", "fcfs", "exakt")
    a20 = _rueck(d, "k16_20", "age:20", "exakt")
    assert _zaehl(a20, 65) == (10, 0, 0) and all(_zaehl(a20, x) == (0, 10, 0) for x in (70, 80, 90))
    a200 = _rueck(d, "k16_20", "age:200", "exakt")
    assert [_zaehl(a200, x)[0] for x in (70, 80, 90)] == [7, 9, 10]
    enthaelt("B3", "7, 9 und 10 von 10")


def test_b4_kippen_aus_dem_leeren_system(d):
    k = {(x["regel"], x["last"]): x for x in d["kipp"]["faelle"]}
    a20, a30, ff = k[("age:20", 0.65)], k[("age:30", 0.7)], k[("ff", 0.65)]
    assert d["kipp"]["schwelle"] == 2000 and a20["zahl_laeufe"] == 20
    enthaelt("B4", f"in {a20['gekippt_bis']['50000']} von 20 Läufen bis 50 000", f"in {a20['gekippt_bis']['400000']} von 20 bis 400 000",
             f"{a30['gekippt_bis']['50000']} und {a30['gekippt_bis']['400000']} von 20", f"{ff['gekippt_bis']['50000']} und {ff['gekippt_bis']['400000']} von 20")


def test_b3_b7_vergleichswerte_in_der_readme(d):
    lasten = _rueck(d, "k8_halb", "ff", "exakt")
    assert all(_zaehl(lasten, x) == (10, 0, 0) for x in (55, 65, 70, 80, 90))
    enthaelt("B3", f"Auslastung {pc(_kap(d, 'k8_halb', 'exponentiell', 'ff', 'exakt'))} %", "bei allen fünf Lasten in 10 von 10")
    ab = {}
    for angabe in ("ohne50", "ohne80"):
        lasten = _rueck(d, "k8_halb", "res:20", angabe)
        ab[angabe] = next(x for x in (55, 65, 70, 80, 90) if _zaehl(lasten, x)[1] == 10)
        assert all(_zaehl(lasten, x)[1] == 10 for x in (55, 65, 70, 80, 90) if x >= ab[angabe])
    enthaelt("B7", f"bei 50 % ohne Angabe wächst der Rückstand ab {ab['ohne50']} % Last", f"bei 80 % ohne Angabe ab {ab['ohne80']} %")


def test_b5_reservierung_mit_zu_hohen_angaben(d):
    for lage in ("k8_halb", "k16_20", "k8_1248"):
        for angabe in ("exakt", "faktor10", "faktor100", "stufen"):
            lasten = _rueck(d, lage, "res:20", angabe)
            assert all(_zaehl(lasten, x) == (10, 0, 0) for x in (55, 65, 70, 80, 90)), (lage, angabe)
    u = [_kap(d, "k8_halb", "exponentiell", "res:20", a) for a in ("exakt", "faktor10", "faktor100", "stufen")]
    enthaelt("B5", f"{pc(u[0])} %, {pc(u[1])} %, {pc(u[2])} % und {pc(u[3])} %")


def test_b6_gleiche_angaben(d):
    enthaelt("B6", f"{pc(_kap(d, 'k8_halb', 'exponentiell', 'res:20', 'gleich'))} % gegen {pc(_kap(d, 'k8_halb', 'exponentiell', 'fcfs', 'exakt'))} %")
    erste = {}
    for lage in ("k8_halb", "k16_20", "k8_1248"):
        lasten = _rueck(d, lage, "res:20", "gleich")
        erste[lage] = next(x for x in (55, 65, 70, 80, 90) if _zaehl(lasten, x)[1] == 10)
        assert all(_zaehl(lasten, x)[1] == 10 for x in (55, 65, 70, 80, 90) if x >= erste[lage])
    assert erste == {"k8_halb": 65, "k16_20": 70, "k8_1248": 80}
    z = d["raster"]["zellen"]["k8_35"]
    assert z["grenze"] == pytest.approx(0.8) and z["ohne"]["100"]["auslastung"]["mittel"] == pytest.approx(0.999, abs=5e-4)
    enthaelt("B6", "99,9 %", "Grenze 80,0 %")


def test_b7_fehlende_angaben(d):
    a = [_kap(d, "k8_halb", "exponentiell", "res:20", x) for x in ("ohne20", "ohne50", "ohne80")]
    b = [_kap(d, "k16_20", "exponentiell", "res:20", x) for x in ("ohne20", "ohne50", "ohne80")]
    g16 = _kap(d, "k16_20", "exponentiell", "res:20", "gleich")
    enthaelt("B7", " / ".join(pc(x) for x in a) + " %", " / ".join(pc(x) for x in b) + " %", f"({pc(g16)} %)")
    assert b[2] < g16


def test_b8_raster(d):
    z = Z.raster_zaehlung()
    r = d["raster"]
    assert z["zellen"] == 27 and len(r["seeds_auslastung"]) == 8 and len(r["seeds_probe"]) == 10
    o = z["ohne"]
    enthaelt("B8", "27 Lagen", f"bei 50 % ohne brauchbare Angabe liegt die Auslastung bei Dauerrückstand in {o[50]['schlechter']} von 27", f"bei 80 % in {o[80]['schlechter']} von 27",
             f"bei 95 % in {o[95]['schlechter']} von 27", f"bei 20 % und bei „alle gleich“ in {o[20]['schlechter']} von 27")
    assert o[20]["schlechter"] == o[100]["schlechter"] == 0
    enthaelt("B8", f"bei 50 % ohne Angabe in {o[50]['probe_wie_f7']} von 27 Lagen", f"bei 80 % ebenfalls in {o[80]['probe_wie_f7']} von 27")
    assert o[50]["probe_wie_f7"] == o[80]["probe_wie_f7"]
    # wer betroffen ist
    def k_von(n):
        return int(re.match(r"k(\d+)_", n).group(1))

    betroffen = {n for p in (50, 80) for n in o[p]["namen"] + o[p]["namen_probe"]}
    assert not [n for n in betroffen if k_von(n) == 4]
    assert all(k_von(n) in (16, 32) for n in o[50]["namen"] + o[50]["namen_probe"])
    def anteile(n):
        return int(n.split("_a")[1])

    assert all(anteile(n) <= 35 for p in (50,) for n in o[p]["namen"] + o[p]["namen_probe"])
    k8 = [n for n in o[80]["namen"] if k_von(n) == 8]
    assert sorted(k8) == ["k8_a10", "k8_a20"]
    assert [n for n in o[80]["namen"] + o[80]["namen_probe"] if k_von(n) == 32 and anteile(n) == 50] == ["k32_a50"]
    assert [n for n in o[80]["namen"] + o[80]["namen_probe"] if k_von(n) == 16 and anteile(n) > 35] == []
    assert [n for n in o[80]["namen"] + o[80]["namen_probe"] if k_von(n) == 32 and anteile(n) > 50] == []


def test_b9_mehrere_reservierungen(d):
    for lage in ("k8_halb", "k16_20", "k8_1248"):
        for regel in ("resk:4", "resk:16"):
            lasten = _rueck(d, lage, regel, "faktor10")
            assert all(_zaehl(lasten, x) == (10, 0, 0) for x in (55, 65, 70, 80, 90)), (lage, regel)


def test_b10_streuung(d):
    teile = []
    for lz in ("fest", "gleichverteilt", "exponentiell", "hyperexponentiell"):
        teile.append(f"{pc(_kap(d, 'k8_halb', lz, 'fcfs', 'exakt'))} / {pc(_kap(d, 'k8_halb', lz, 'res:20', 'gleich'))} %")
    enthaelt("B10", *teile)


def test_b11_ausnahme(d):
    a = d["ausnahme"]
    assert a["faktor_raster"] == 0.7 and len(a["raster"]) == 18 and a["schlechter_raster"] == 2
    assert sorted((x["k"], x["anteil_platzzeit"]) for x in a["raster"] if x["schlechter"]) == [(16, 0.1), (16, 0.2)]
    assert [(f, v["schlechter"], v["von"]) for f, v in a["zufall"].items()] == [("0.6", 0, 120), ("0.9", 0, 120)]
    enthaelt("B11", "in 2 von 18 Rasterlagen", "in 0 von 120 zufälligen Mischungen bei 60 %", "in 0 von 120 bei 90 % der Grenze")
    lg = Z.normallast_lage(16, 20, 48.1)
    z = {(r["regel"], r["angabe"]): r for r in lg["zeilen"]}
    assert lg["anteil_auftraege"] == pytest.approx(0.0154, abs=5e-5)
    lang = {(r["regel"], r["angabe"]): r for r in d["lang"]["zeilen"]}
    enthaelt("B11", f"Verweilzeit {f(z[('ff', 'exakt')]['verweil']['mittel'], 2)} gegen {f(z[('fcfs', 'exakt')]['verweil']['mittel'], 2)}",
             f"in langen Läufen {f(lang[('ff', 'exakt')]['verweil']['mittel'], 2)} gegen {f(lang[('fcfs', 'exakt')]['verweil']['mittel'], 2)}",
             f"Wartezeit der großen Aufträge {f(lang[('ff', 'exakt')]['warte_mittel'][1]['mittel'])} gegen {f(lang[('fcfs', 'exakt')]['warte_mittel'][1]['mittel'])}")
    assert len(d["normallast"]["seeds_bewertung"]) == 8 and d["normallast"]["n"] == 100_000 and len(d["lang"]["seeds"]) == 3 and "1 000 000" in d["lang"]["beschreibung"]


def test_b12_easy_gegen_first_fit_und_quickswap(d):
    besser10, schlechter_gleich, qs_unter_sperre, nicht_besser = 0, 0, 0, []
    for lg in d["normallast"]["lagen"]:
        z = {(r["regel"].split(":")[0], r["angabe"]): r["verweil"]["mittel"] for r in lg["zeilen"]}
        if z[("easy", "faktor10")] < z[("ff", "exakt")]:
            besser10 += 1
        else:
            nicht_besser.append(lg)
        schlechter_gleich += z[("easy", "gleich")] > z[("ff", "exakt")]
        qs_unter_sperre += z[("msfq", "exakt")] < z[("age", "exakt")]
    assert (besser10, schlechter_gleich, qs_unter_sperre) == (5, 4, 5)
    lg = nicht_besser[0]
    assert (lg["k"], lg["anteil_platzzeit"], lg["last"]) == (4, 0.5, 0.642)
    z = {(r["regel"].split(":")[0], r["angabe"]): r["verweil"]["mittel"] for r in lg["zeilen"]}
    enthaelt("B12", "in 5 von 6 Lagen", f"{f(z[('easy', 'faktor10')], 2)} gegen {f(z[('ff', 'exakt')], 2)}", "in 4 von 6 Lagen schlechter", "in 5 von 6 Lagen unter der abgestimmten harten Sperre")


def test_b13_verrauschte_angaben(d):
    enthaelt("B13", pc(_kap(d, "k8_halb", "exponentiell", "res:20", "sigma1")))
    lasten = _rueck(d, "k8_halb", "res:20", "sigma1")
    assert all(_zaehl(lasten, x) == (10, 0, 0) for x in (55, 65, 70, 80)) and _zaehl(lasten, 90) == (0, 9, 1)
    enthaelt("B13", "in 9 von 10 Läufen", "einmal offen")


def test_tabelle_der_lage_619(d):
    lg = Z.normallast_lage(16, 20, 61.9)
    z = {(r["regel"].split(":")[0], r["angabe"]): r for r in lg["zeilen"]}
    teile = []
    for key, name in ((("fcfs", "exakt"), "Der Reihe nach"), (("ff", "exakt"), "Lücken füllen"), (("msf", "exakt"), "Größte zuerst"), (("age", "exakt"), "Harte Sperre (T = 16)"),
                      (("msfq", "exakt"), "Quickswap (ℓ = 8)")):
        r = z[key]
        teile.append(f"{name} {f(r['verweil']['mittel'], 2)}; {f(r['warte_mittel'][1]['mittel'])}")
    for key, name in ((("easy", "exakt"), "mit exakten Angaben"), (("easy", "faktor10"), "mit Angaben bis zehnfach"), (("easy", "gleich"), "mit gleichen Angaben")):
        r = z[key]
        teile.append(f"{name} {f(r['verweil']['mittel'], 2)}" + (f"; {f(r['warte_mittel'][1]['mittel'])}" if key[1] != "gleich" else ""))
    for t in teile:
        assert t in README, t
    assert lg["abgestimmt"]["age|exakt"] == 16 and lg["abgestimmt"]["msfq|exakt"] == 8
    assert f"(Standardfehler {f(z[('fcfs', 'exakt')]['verweil']['se'], 2)})" in README


def test_jede_zahl_der_erwartungsabweichungen_stimmt(d):
    lg = Z.normallast_lage(16, 20, 61.9)
    z = {(r["regel"].split(":")[0], r["angabe"]): r for r in lg["zeilen"]}
    assert f"2,49 und Wartezeit der großen {f(z[('age', 'exakt')]['warte_mittel'][1]['mittel'])} statt 23,8" in README
    assert f"„der Reihe nach“ {f(z[('fcfs', 'exakt')]['verweil']['mittel'], 2)} (Standardfehler" in README
    assert f"EASY mit gleichen Angaben {f(z[('easy', 'gleich')]['verweil']['mittel'], 2)} statt 8,27" in README
    k = {(x["regel"], x["last"]): x for x in d["kipp"]["faelle"]}
    assert f"kippt in {k[('age:20', 0.65)]['gekippt_bis']['50000']} von 20 Läufen bis 50 000" in README


def test_die_befundtabelle_hat_alle_zeilen_b1_bis_b13():
    nummern = re.findall(r"^\| (B\d+) \|", README, flags=re.M)
    assert nummern == [f"B{i}" for i in range(1, 14)]
