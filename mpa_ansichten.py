"""Die fünf Ansichten (Reiter) der App: je eine `render_*`-Funktion. Rechnungen liegen in `mpa_evaluation` (rein), hier stehen nur Zwischenspeicher und Darstellung."""

import pandas as pd
import streamlit as st

import mpa_constants as C
import mpa_evaluation as E
import mpa_frozen as Z
import mpa_grenze as G
import mpa_visualization as V
from mpa_evaluation import Einstellungen, ell_wert, prozent, regel_anzeige, regel_text, zahl


# ---------------------------------------------------------------------------------------------------------------------------------------
# Zwischenspeicher (alle Eingaben stehen im Aufruf)
# ---------------------------------------------------------------------------------------------------------------------------------------


@st.cache_data(show_spinner=False)
def _beispiel(regel: str, bsp: str) -> dict:
    return E.beispiel_lauf(regel, bsp, C.BEISPIEL, C.BEISPIEL_K)


@st.cache_data(show_spinner=False)
def _normal(k: int, anteil: int, last_prozent: float, regel: str, angabe: str, seed: int) -> dict:
    lage = E.lage_eins_oder_k(k, anteil / 100.0)
    return E.normallauf(lage, regel, angabe, last_prozent / 100.0, seed, n=C.LIVE_N, warm=C.LIVE_WARM, bis=C.LIVE_N - C.LIVE_N // 10)


@st.cache_data(show_spinner=False)
def _stau(lage: str, regel: str, angabe: str, last_prozent: float, seed: int) -> dict:
    return E.rueckstandsprobe(E.LAGEN[lage], regel, angabe, last_prozent / 100.0, seed, verlauf_punkte=240)


@st.cache_data(show_spinner=False)
def _grenze_kurven(anteile: tuple, k_max: int) -> list:
    out = []
    for a in anteile:
        ks = list(range(2, k_max + 1))
        ws = [E.lage_eins_oder_k(k, a / 100.0).grenze() for k in ks]
        out.append((f"große {a} % der Server-Zeit", ks, ws))
    return out


@st.cache_data(show_spinner=False)
def _grenze_kette(k: int, anteil: int) -> tuple:
    lage = E.lage_eins_oder_k(k, anteil / 100.0)
    w, zustaende = G.fcfs_grenze_kette(k, lage.needs, lage.probs)
    return float(w), int(zustaende)


def _wahl(s: Einstellungen, nmax: int) -> tuple[list, bool]:
    """Die gewählten Regeln in fester Reihenfolge, höchstens `nmax`; zweiter Wert: wurde gekürzt?"""
    liste = [r for r in C.REGELN if r in s.regeln]
    return liste[:nmax], len(liste) > nmax


def _name(key: str, s: Einstellungen, k: int) -> str:
    return regel_anzeige(key, s.t, s.ell, k)


def _ausnahme_daten() -> dict | None:
    try:
        a = Z.ausnahme()
    except (OSError, KeyError):
        return None
    return {"faktor": a["faktor_raster"], "raster_schlecht": a["schlechter_raster"], "raster_von": len(a["raster"]), "zufall": [(float(f), v["schlechter"], v["von"]) for f, v in a["zufall"].items()]}


def verdikt(kind_text: tuple[str, str]):
    kind, text = kind_text
    getattr(st, kind)(text)


# ---------------------------------------------------------------------------------------------------------------------------------------
# Ansicht 1: Die Idee im Bild
# ---------------------------------------------------------------------------------------------------------------------------------------


def render_ansicht1(s: Einstellungen):
    k = C.BEISPIEL_K
    st.markdown("Vier Aufträge auf vier Servern: **A** (kommt 0, 2 Server, 4 Zeiteinheiten), **B** (1, alle 4 Server, 2), **C** (2, 1 Server, 2) und **D** (2, 1 Server, 5). "
                "Jedes Rechteck ist ein Auftrag auf den Servern, die er belegt; darunter steht, wie lange er wartet.")
    regeln, gekuerzt = _wahl(s, 4)
    regeln_ok = [r for r in regeln if r != "msfq"]
    if "msfq" in regeln:
        st.caption("Die Räumregel (Quickswap) ist nur für „1 oder alle Server“ definiert; die Aufträge A bis D brauchen 2, 4 und 1 Server, deshalb fehlt sie hier.")
    if not regeln_ok:
        st.info("Wähle in der Seitenleiste mindestens eine Regel (außer der Räumregel).")
        return
    if "res" in regeln_ok or "easy" in regeln_ok:
        st.caption(f"Angabe der Höchstlaufzeit von D: **{C.BSP_ANGABEN[s.bsp]}**. Ein Auftrag, der länger läuft als angegeben, läuft weiter (kein Abbruch am Limit).")
    zeilen = []
    cols = st.columns(2)
    for i, key in enumerate(regeln_ok):
        name = _name(key, s, k)
        starts = _beispiel(regel_text(key, T=s.t), s.bsp)
        rows = E.belegung_zeilen(k, C.BEISPIEL, starts)
        t_max = max(r[3] for r in rows) + 0.5
        with cols[i % 2]:
            st.plotly_chart(V.build_belegung(k, rows, C.BEISPIEL, starts, name, t_max), width="stretch", key=f"bsp_{key}")
            verdikt(E.verdict_ablauf(name, key in ("res", "easy"), starts, s.bsp))
        verw = {n: starts[n] - C.BEISPIEL[n][0] + C.BEISPIEL[n][2] for n in C.BEISPIEL}
        zeilen.append({"Regel": name, **{f"Start {n}": zahl(starts[n], 0 if starts[n] == int(starts[n]) else 1) for n in "ABCD"},
                       "Verweilzeit B": zahl(verw["B"], 0), "Summe der Verweilzeiten": zahl(sum(verw.values()), 0),
                       "ungenutzte Server-Zeit bis B startet": zahl(E.leere_serverzeit_bis(k, C.BEISPIEL, starts, "B"), 0)})
    st.dataframe(pd.DataFrame(zeilen), hide_index=True, width="stretch")
    st.caption("Verweilzeit = Wartezeit plus Laufzeit. Ungenutzte Server-Zeit = Server mal Zeit bis B startet, minus die Server-Zeit, die Aufträge in dieser Zeit belegen.")


# ---------------------------------------------------------------------------------------------------------------------------------------
# Ansicht 2: Wer wartet?
# ---------------------------------------------------------------------------------------------------------------------------------------


def frozen_name(regel: str, angabe: str) -> str:
    teile = regel.split(":")
    basis = {"fcfs": "Der Reihe nach", "ff": "Lücken füllen", "msf": "Größte zuerst (MSF)", "easy": "EASY-Backfilling", "age": "Harte Sperre", "res": "Reservierung",
             "msfq": "Quickswap"}[teile[0]]
    zusatz = {"age": "T", "res": "T", "msfq": "ℓ"}.get(teile[0])
    if zusatz:
        basis += f" ({zusatz} = {teile[1]}, abgestimmt)"
    if teile[0] in ("easy", "res"):
        basis += f", Angabe {C.ANGABE_KURZ[angabe]}"
    return basis


def render_ansicht2(s: Einstellungen):
    k = s.k
    lage = E.lage_eins_oder_k(k, s.anteil / 100.0)
    g = lage.grenze()
    c1, c2, c3 = st.columns(3)
    c1.metric("Server k", k)
    c2.metric("Last (Anteil der Server-Zeit)", prozent(s.last / 100.0))
    c3.metric("Grenze des Reihe-nach-Betriebs", prozent(g), help="Höchste Last, die „der Reihe nach“ verkraftet (exponentielle Laufzeiten, Ansicht 5).")
    if s.last / 100.0 >= g:
        st.warning(f"Die Last liegt über der Grenze des Reihe-nach-Betriebs ({prozent(g)}): dort wächst die Warteschlange in jedem längeren Lauf, die gezeigten Mittelwerte hängen an der Lauflänge.")
    regeln, gekuerzt = _wahl(s, C.MAX_REGELN_ANSICHT2)
    if not regeln:
        st.info("Wähle in der Seitenleiste mindestens eine Regel.")
        return
    daten = []
    with st.spinner("Rechne die Läufe (40 000 Ankünfte je Regel) ..."):
        for key in regeln:
            r = _normal(k, s.anteil, s.last, regel_aus_app(key, s, k), s.angabe, s.seed)
            daten.append({"name": _name(key, s, k), "key": key, "verweil": r["verweil"], "klein": r["warte_mittel"][0], "gross": r["warte_mittel"][1],
                          "p95_klein": r["warte_p95"][0], "p95_gross": r["warte_p95"][1], "offen": r["offen"], "n": r["anzahl"]})
    st.plotly_chart(V.build_warten(daten), width="stretch", key="warten")
    tab = pd.DataFrame([{"Regel": d["name"], "Verweilzeit (Mittel)": zahl(d["verweil"], 2), "Wartezeit kleine (Mittel)": zahl(d["klein"], 2), "Wartezeit große (Mittel)": zahl(d["gross"], 2),
                         "Wartezeit kleine (95 %)": zahl(d["p95_klein"], 1), "Wartezeit große (95 %)": zahl(d["p95_gross"], 1)} for d in daten])
    st.dataframe(tab, hide_index=True, width="stretch")
    gez = ", ".join(f"{E.tausend(n)} {nm}" for n, nm in zip(daten[0]["n"], ("kleine", "große")))
    st.caption(f"Ein Zufalls-Seed ({s.seed}); gezählt werden die Aufträge Nr. 4 000 bis 36 000 ({gez}). "
               + ("Angabe der Höchstlaufzeit für Regeln mit Reservierung: " + C.ANGABE_NAMEN[s.angabe] + ". " if any(d["key"] in ("res", "easy") for d in daten) else "")
               + "Verweilzeit = Wartezeit plus Laufzeit; erzeugte Aufträge, Laufzeiten exponentiell mit Mittel 1.")
    if gekuerzt:
        st.caption(f"Es werden höchstens {C.MAX_REGELN_ANSICHT2} Regeln gerechnet.")
    verdikt(E.verdict_wartezeit(daten, _ausnahme_daten()))
    # vorgerechnete Lage mit denselben Reglerwerten
    try:
        fl = Z.normallast_lage(k, s.anteil, s.last)
        if fl is not None:
            with st.expander("📌 Vorgerechnet für genau diese Einstellung (viele Läufe)"):
                nseeds = len(Z.daten()["normallast"]["seeds_bewertung"])
                nn = Z.daten()["normallast"]["n"]
                st.markdown(f"Mittel über {nseeds} Zufalls-Seeds, {E.tausend(nn)} Ankünfte je Lauf; ± ist der Standardfehler des Mittels. Die Schwellen T und ℓ sind auf anderen Zufalls-Seeds abgestimmt.")
                rows = [{"Regel": frozen_name(z["regel"], z["angabe"]), "Verweilzeit": f"{zahl(z['verweil']['mittel'], 2)} ± {zahl(z['verweil']['se'], 2)}",
                         "Wartezeit kleine": zahl(z["warte_mittel"][0]["mittel"], 2), "Wartezeit große": zahl(z["warte_mittel"][1]["mittel"], 2)} for z in fl["zeilen"]]
                st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        lg = Z.lang()
        if (k, s.anteil) == (lg["k"], round(lg["anteil_platzzeit"] * 100)) and abs(s.last / 100.0 - lg["last"]) < 5e-4:
            with st.expander("🐢 Lange Läufe dieser Lage"):
                st.markdown(f"{E.tausend(lg['n'])} Ankünfte sind kurz: Lücken füllen schwingt langsam ein. Lange Läufe ({lg['beschreibung'].split(':')[1].strip()}; Zufalls-Seeds {', '.join(map(str, lg['seeds']))}):")
                rows = [{"Regel": frozen_name(z["regel"], z["angabe"]), "Verweilzeit": f"{zahl(z['verweil']['mittel'], 2)} ± {zahl(z['verweil']['se'], 2)}",
                         "Wartezeit kleine": zahl(z["warte_mittel"][0]["mittel"], 2), "Wartezeit große": zahl(z["warte_mittel"][1]["mittel"], 2)} for z in lg["zeilen"]]
                st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    except (OSError, KeyError):
        pass


def regel_aus_app(key: str, s: Einstellungen, k: int) -> str:
    return regel_text(key, T=s.t, ell=ell_wert(s.ell, k))


# ---------------------------------------------------------------------------------------------------------------------------------------
# Ansicht 3: Nach dem Stau
# ---------------------------------------------------------------------------------------------------------------------------------------


def render_ansicht3(s: Einstellungen):
    lage = E.LAGEN[s.lage]
    g = lage.grenze()
    c1, c2, c3 = st.columns(3)
    c1.metric("Mischung", C.LAGE_NAMEN[s.lage].split(":")[0])
    c2.metric("Last", prozent(s.last / 100.0))
    c3.metric("Grenze des Reihe-nach-Betriebs", prozent(g))
    regeln, gekuerzt = _wahl(s, C.MAX_REGELN_ANSICHT3)
    if not lage.eins_oder_k and "msfq" in regeln:
        st.caption("Die Räumregel (Quickswap) ist nur für „1 oder alle Server“ definiert und fehlt in dieser Mischung.")
        regeln = [r for r in regeln if r != "msfq"]
    if not regeln:
        st.info("Wähle in der Seitenleiste mindestens eine Regel.")
        return
    if gekuerzt:
        st.caption(f"Es werden höchstens {C.MAX_REGELN_ANSICHT3} Regeln gerechnet.")
    serien, zeilen, vorgerechnet = [], [], []
    nahe = E.naechste_last(s.last)
    with st.spinner("Rechne die Läufe aus dem Rückstand ..."):
        for key in regeln:
            name = _name(key, s, lage.k)
            r = _stau(s.lage, regel_aus_app(key, s, lage.k), s.angabe, s.last, s.seed)
            serien.append((name, key, r["verlauf"]))
            ergebnis = {"abgebaut": f"abgebaut nach Zeit {zahl(r['zeit'], 0)} ({E.tausend(r['ankuenfte'])} Ankünfte)", "wächst": f"wächst (mehr als 4 000 im System nach Zeit {zahl(r['zeit'], 0)})",
                        "offen": "weder noch bis zum Ende der Ankünfte"}[r["status"]]
            fk = E.frozen_regel_key(key, s.t, s.ell, lage.k, s.angabe)
            z = Z.rueckstand_zaehlung(s.lage, fk[0], fk[1], nahe) if (fk and nahe is not None) else None
            zeilen.append({"Regel": name, "dieser Lauf (ein Zufalls-Seed)": ergebnis, "vorgerechnet, 10 Zufalls-Seeds": E.zaehlung_text(z) if z else "nicht vorgerechnet"})
            vorgerechnet.append((name, z))
    st.plotly_chart(V.build_verlauf(serien, E.KIPP, E.LEER), width="stretch", key="verlauf")
    st.dataframe(pd.DataFrame(zeilen), hide_index=True, width="stretch")
    st.caption(f"Zur Zeit 0 warten {E.tausend(E.VORLAUF)} Aufträge, die Ankünfte laufen weiter (Zufalls-Seed {s.seed}). Abgebaut: höchstens {E.LEER} Aufträge im System; wächst: mehr als {E.tausend(E.KIPP)}. "
               + ("Angabe der Höchstlaufzeit für Reservierungen: " + C.ANGABE_NAMEN[s.angabe] + ". " if any(k in ("res", "easy") for k in regeln) else "")
               + "Ohne Abbruch am Limit.")
    if nahe is not None:
        verdikt(E.verdict_stau(s.last / 100.0, g, vorgerechnet, nahe))
    else:
        st.info("Vorgerechnet sind die Lasten 55, 65, 70, 80 und 90 % (je 10 Zufalls-Seeds); für diese Last zeigt die Tabelle nur den einen Lauf.")
    try:
        with st.expander("⏳ Aus dem leeren System dauert das Kippen"):
            kp = Z.kipp()
            st.markdown("Ohne Anfangsrückstand zeigt sich das Wachsen oft erst spät (k = 8, 1 oder 8 Server, je halbe Server-Zeit; Schwelle: mehr als "
                        f"{E.tausend(kp['schwelle'])} Aufträge im System; je {len(kp['seeds'])} Zufalls-Seeds):")
            bis = sorted(kp["faelle"][0]["gekippt_bis"], key=int)
            rows = [{"Regel": frozen_name(f["regel"], "exakt"), "Last": prozent(f["last"], 0), **{f"bis {E.tausend(int(b))} Ankünfte": f"{f['gekippt_bis'][b]} von {f['zahl_laeufe']}" for b in bis}} for f in kp["faelle"]]
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    except (OSError, KeyError):
        pass


# ---------------------------------------------------------------------------------------------------------------------------------------
# Ansicht 4: Zeitangaben
# ---------------------------------------------------------------------------------------------------------------------------------------


def render_ansicht4(s: Einstellungen):
    lage = E.LAGEN[s.lage]
    try:
        zeilen = Z.kapazitaet_zeilen(s.lage, s.streuung)
    except (OSError, KeyError):
        st.info("Die vorgerechneten Werte fehlen.")
        return
    wert = {(z["regel"], z["angabe"]): z["auslastung"]["median"] for z in zeilen}
    fcfs = wert[("fcfs", "exakt")]
    grenze = lage.grenze() if s.streuung == "exponentiell" else None
    namen = ["Der Reihe nach", "Harte Sperre (T = 20)", "Lücken füllen"] + [f"Reservierung: {C.ANGABE_KURZ[a]}" for a in Z_ANGABEN]
    werte = [wert[("fcfs", "exakt")], wert[("age:20", "exakt")], wert[("ff", "exakt")]] + [wert[("res:20", a)] for a in Z_ANGABEN]
    gew = f"Reservierung: {C.ANGABE_KURZ[s.angabe]}"
    st.plotly_chart(V.build_angaben(namen, werte, gew, fcfs, grenze), width="stretch", key="angaben")
    u = wert[("res:20", s.angabe)]
    verdikt(E.verdict_angaben(C.ANGABE_KURZ[s.angabe], u, fcfs, grenze, C.STREUUNG_NAMEN[s.streuung].split(" (")[0]))
    st.caption(f"Mischung: {C.LAGE_NAMEN[s.lage]}. Last 95 %, 3 000 Aufträge Anfangsrückstand, 40 000 Ankünfte, gezählt in der zweiten Hälfte; Median über {len(Z.daten()['kapazitaet']['seeds'])} Zufalls-Seeds. "
               "Für „der Reihe nach“ trifft das bei exponentiellen Laufzeiten die exakte Grenze bis auf Messrauschen (etwa ±1 Prozentpunkt); für die anderen Regeln ist es ein Messwert dieses Aufbaus, keine bewiesene Kapazität.")
    verdikt(E.verdict_monoton({a: wert[("res:20", a)] for a in ("ohne20", "ohne50", "ohne80", "gleich")}, C.LAGE_NAMEN[s.lage]))
    try:
        with st.expander("🔬 Kann eine Reservierung mit lückenhaften Angaben schlechter sein als der Reihe nach?"):
            zz = Z.raster_zaehlung()
            for p in sorted(zz["ohne"]):
                st.markdown("* " + E.raster_satz(zz, p))
            rd = Z.daten()["raster"]
            rows = []
            for z in rd["zellen"].values():
                zeile = {"Lage": z["lage"], "Grenze": prozent(z["grenze"]), "Reihe nach, Auslastung": zahl(z["fcfs_auslastung"]["mittel"], 3), "Last der Probe": prozent(z["probe_last"]),
                         "Reihe nach, Probe": E.zaehlung_text((z["fcfs_probe"]["abgebaut"], z["fcfs_probe"]["wächst"], z["fcfs_probe"]["offen"]))}
                for p in rd["ohne_prozent"]:
                    o = z["ohne"][str(p)]
                    zeile[f"{p} % ohne, Auslastung"] = zahl(o["auslastung"]["mittel"], 3) + (" (schlechter)" if o["schlechter"] else "")
                    zeile[f"{p} % ohne, Probe"] = E.zaehlung_text((o["probe"]["abgebaut"], o["probe"]["wächst"], o["probe"]["offen"]))
                rows.append(zeile)
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
            st.caption(f"Auslastung bei Dauerrückstand: Mittel über {len(rd['seeds_auslastung'])} Zufalls-Seeds; Probe: Last 5 Prozentpunkte unter der Grenze, Rückstand 2000, je {len(rd['seeds_probe'])} Zufalls-Seeds. "
                       "„Ohne“ heißt: sehr große Höchstlaufzeit, die übrigen bis zehnfach zu hoch. „Schlechter“: Median mehr als 2 Prozentpunkte unter der exakten Grenze des Reihe-nach-Betriebs, kein Lauf darüber.")
    except (OSError, KeyError):
        pass


Z_ANGABEN = ("exakt", "faktor10", "faktor100", "stufen", "sigma1", "gleich", "ohne20", "ohne50", "ohne80")


# ---------------------------------------------------------------------------------------------------------------------------------------
# Ansicht 5: Wo ist die Grenze?
# ---------------------------------------------------------------------------------------------------------------------------------------


def render_ansicht5(s: Einstellungen):
    k = s.k
    lage = E.lage_eins_oder_k(k, s.anteil / 100.0)
    g = lage.grenze()
    q = lage.probs[1]
    verdikt(E.verdict_grenze(k, s.anteil, g, q))
    kurven = _grenze_kurven((10, 20, 35, 50, 65, 80), C.K_GRENZE_MAX)
    st.plotly_chart(V.build_grenze(kurven, marker=(k, g)), width="stretch", key="grenze")
    wk, nz = _grenze_kette(k, s.anteil)
    c1, c2, c3 = st.columns(3)
    c1.metric("Grenze nach der Formel", prozent(g, 2))
    c2.metric("Grenze nach der Zustandskette", prozent(wk, 2), help=f"Gesättigte Markov-Kette mit {nz} Zuständen; sie rechnet ohne die Formel.")
    c3.metric("Unterschied", f"{abs(g - wk):.1e}".replace(".", ","), help="Formel gegen Kette: gleiche Zahl, zwei Wege.")
    if s.last / 100.0 > g:
        wachs = G.wachstum_rueckstand(s.last / 100.0, g, k, lage.needs, lage.probs)
        st.markdown(f"Bei Last {prozent(s.last / 100.0)} über der Grenze wächst der Rückstand beim Reihe-nach-Betrieb um **{zahl(wachs, 3)} Aufträge je Zeiteinheit** "
                    "(Annahme: der Reihe nach arbeitet bei Rückstand genau mit der Grenze).")
    else:
        st.caption(f"Die eingestellte Last {prozent(s.last / 100.0)} liegt unter der Grenze: der Rückstand wächst beim Reihe-nach-Betrieb nicht.")
    st.markdown("**Brauchen alle Aufträge gleich viele Server?** Dann ist die höchste Last ⌊k/s⌋·s/k (s = Server je Auftrag): mit k = 8 und s = 2 sind es 100 %, mit s = 3 nur 75 %.")
    ss = list(range(1, k + 1))
    st.plotly_chart(V.build_packbar(k, ss, [G.fcfs_grenze_alle_gleich(k, x) for x in ss]), width="stretch", key="packbar")
