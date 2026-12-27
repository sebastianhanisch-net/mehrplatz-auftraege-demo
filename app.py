"""Große Aufträge neben kleinen: füllen, sperren oder reservieren? - interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Modellrechnung mit erzeugten Aufträgen (Anwendungsbeispiel, keine Beratung). Aufbau: Kopf, Einleitung, fünf Ansichten, Kernfragen, drei Expander.

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import mpa_ansichten as A
import mpa_constants as C
import mpa_evaluation as E
import mpa_frozen as Z
import mpa_grenze as G
import mpa_texts as T
from mpa_layout import dunkles_design, kopf_css
from mpa_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

st.set_page_config(page_title="Mehrplatz-Aufträge – Sebastian Hanisch", layout="wide")

# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in mpa_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧱 " + T.TITEL)
st.markdown(T.EINLEITUNG)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/grosse-neben-kleinen-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Auf gemeinsamen Servern laufen viele kleine Aufträge neben großen, die mehrere Server gleichzeitig brauchen. Passt der große Auftrag an der Spitze der Warteschlange nicht, kann man streng der Reihe nach warten, die freien Server mit kleinen Aufträgen füllen, nach langem Warten alles anhalten, dem großen einen Starttermin reservieren oder die kleinen auslaufen lassen. Streng der Reihe nach verschenkt Server. Lücken zu füllen kann den großen Auftrag lange warten lassen. Eine Reservierung braucht Angaben, wie lange jeder Auftrag höchstens läuft, und leistet in den Messungen meist mehr, wenn diese Angaben kurze von langen Aufträgen unterscheiden. Die Demo rechnet mit erfundenen Aufträgen, wie lange wer wartet und ob sich ein Stau wieder abbaut.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/grosse-neben-kleinen-erklaert.html)
        """
    )
# erklaerseite:einfach:end
st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()


def _t_text(x: float) -> str:
    return f"{x:g}".replace(".", ",")


with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Aufträge**")
    st.caption(T.SIDEBAR_GRUPPEN["auftraege"])
    k = st.slider("Server k", *bounds("k_slider"), key="k_slider", help="Wie viele gleiche Server es gibt (Ansichten 2 und 5; Ansicht 1 hat vier Server).")
    anteil = st.slider("Große Aufträge: Anteil an der Server-Zeit (%)", *bounds("anteil_slider"), key="anteil_slider",
                       help="Große Aufträge brauchen alle k Server zugleich, kleine einen. Hier steht, welchen Anteil der Server-Zeit die großen verlangen.")
    last = st.slider("Last (% der Server-Zeit)", *bounds("last_slider"), key="last_slider", step=0.1, format="%.1f",
                     help="Anteil der Server-Zeit, den die ankommende Arbeit verlangt (Ansichten 2, 3 und 5).")
    st.markdown("**Mischung für die Ansichten 3 und 4**")
    st.caption(T.SIDEBAR_GRUPPEN["lage"])
    lage = st.selectbox("Mischung", list(C.LAGE_NAMEN), key="misch_select", format_func=C.LAGE_NAMEN.get)
    st.markdown("**Regeln**")
    st.caption(T.SIDEBAR_GRUPPEN["regeln"])
    regeln = st.multiselect("Regeln", list(C.REGELN), key="regeln", format_func=C.REGELN.get, max_selections=4,
                            help="Bis zu vier Regeln nebeneinander (Ansicht 3 zeigt die ersten drei).")
    t = st.selectbox("Schwelle T (harte Sperre, Reservierung)", list(C.T_WERTE), key="t_select", format_func=_t_text,
                     help="Wartet der Älteste länger als T, greift die Sperre bzw. die Reservierung. T = 0 ist EASY-Backfilling.")
    ell = st.selectbox("Schwelle ℓ (Quickswap)", list(C.ELL_WERTE), key="ell_select", help="Geräumt wird, wenn höchstens ℓ kleine Aufträge im System sind und ein großer wartet.")
    st.markdown("**Angabe der Höchstlaufzeit**")
    st.caption(T.SIDEBAR_GRUPPEN["angaben"])
    angabe = st.selectbox("Angabe der Höchstlaufzeit", list(C.ANGABE_NAMEN), key="angabe_art", format_func=C.ANGABE_NAMEN.get,
                          help="Was die Auftraggeber als Höchstlaufzeit nennen. Nur Reservierung und EASY nutzen sie; kein Auftrag wird am Limit abgebrochen.")
    bsp = st.selectbox("Angabe von D in Ansicht 1", list(C.BSP_ANGABEN), key="bsp_angabe", format_func=C.BSP_ANGABEN.get)
    streuung = st.selectbox("Streuung der Laufzeit (Ansicht 4)", list(C.STREUUNG_NAMEN), key="streuung_select", format_func=C.STREUUNG_NAMEN.get,
                            help="Mittel immer 1. Die vorgerechneten Werte der Ansicht 4 gibt es für jede dieser Verteilungen.")
    seed = st.number_input("Zufalls-Seed", *bounds("seed_input"), key="seed_input", step=1, help="Gilt für die Ansichten 2 und 3 (ein Lauf).")
    st.button("🎲 Neuer Zufalls-Seed", width="stretch", on_click=randomize_seed)

sync_query_params({
    "k_slider": int(k), "anteil_slider": int(anteil), "last_slider": float(last), "regeln": list(regeln), "t_select": float(t), "ell_select": ell, "angabe_art": angabe,
    "bsp_angabe": bsp, "misch_select": lage, "streuung_select": streuung, "seed_input": int(seed),
})
s = E.Einstellungen(int(k), int(anteil), float(last), tuple(regeln), float(t), ell, angabe, bsp, lage, streuung, int(seed))

# --- Ansichten ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ansichten")
ansicht = st.radio("Ansicht", C.ANSICHTEN, key="ansicht", horizontal=True, label_visibility="collapsed")
st.caption(T.ANSICHT_HINWEISE[ansicht])
{C.ANSICHTEN[0]: A.render_ansicht1, C.ANSICHTEN[1]: A.render_ansicht2, C.ANSICHTEN[2]: A.render_ansicht3, C.ANSICHTEN[3]: A.render_ansicht4,
 C.ANSICHTEN[4]: A.render_ansicht5}[ansicht](s)

# --- Kernfragen -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfragen")


def _kernfragen():
    g_lage = E.lage_eins_oder_k(s.k, s.anteil / 100.0)
    st.markdown("**1. Warum bleiben Server leer, obwohl Aufträge warten?**")
    st.info(E.kernfrage_1(s.k, s.anteil, g_lage.grenze(), g_lage.probs[1]))
    st.markdown("**2. Wer bezahlt, wenn Lücken gefüllt werden?**")
    fl = Z.normallast_lage(16, 20, 61.9)
    nl = Z.daten()["normallast"]
    st.info(E.kernfrage_2(fl, len(nl["seeds_bewertung"]), nl["n"]))
    st.markdown("**3. Welcher Schutz für große Aufträge kostet keine Auslastung?**")
    ks = {"Der Reihe nach": ("fcfs", "exakt"), "Harte Sperre (T = 20)": ("age:20", "exakt"), "Lücken füllen": ("ff", "exakt"), "Reservierung, Angaben exakt": ("res:20", "exakt"),
          "Reservierung, Angaben bis zehnfach zu hoch": ("res:20", "faktor10"), "Reservierung, alle nennen dasselbe": ("res:20", "gleich"), "Quickswap (ℓ = k − 1)": ("msfq:7", "exakt")}
    zz = {n: Z.rueckstand_zaehlung("k8_halb", r, a, 80) for n, (r, a) in ks.items()}
    st.info(E.kernfrage_3(zz, 80))
    st.markdown("**4. Was ist die angegebene Höchstlaufzeit wert?**")
    kap = {"exakt": ("res:20", "exakt"), "bis zehnfach zu hoch": ("res:20", "faktor10"), "50 % ohne": ("res:20", "ohne50"), "alle gleich": ("res:20", "gleich")}
    werte = {n: Z.kapazitaet_wert("k8_halb", "exponentiell", r, a) for n, (r, a) in kap.items()}
    st.info(E.kernfrage_4(werte, Z.kapazitaet_wert("k8_halb", "exponentiell", "fcfs", "exakt")))


try:
    _kernfragen()
except (OSError, KeyError, TypeError):
    st.warning("Die vorgerechneten Werte für die Kernfragen fehlen.")

st.markdown("---")

# --- Methodenvergleich ----------------------------------------------------------------------------------------------------------------------

with st.expander("🔧 Wie wir das erreichen – vollständiger Methodenvergleich"):
    tab_regeln, tab_exakt = st.tabs(["Die Regeln", "🧮 Exakt (Grenze des Reihe-nach-Betriebs)"])
    with tab_regeln:
        st.markdown(T.METHODEN_TABELLE)
        st.markdown(T.PRAXIS_HINWEIS)
        st.markdown("Mehrere Reservierungen (nicht nur für den Ältesten) sind in „1 oder alle Server“ ohne Wirkung auf die Startzeiten (gemessen, kein Beweis); die Räumregel braucht keine Angaben, "
                    "gilt aber nur für „1 oder alle“. Slurm prüft laut Dokumentation standardmäßig bis zu 100 Aufträge je Durchgang (default_queue_depth, einstellbar); das ist hier nicht nachgebildet.")
    with tab_exakt:
        lg = E.lage_eins_oder_k(s.k, s.anteil / 100.0)
        wk, nz = A._grenze_kette(s.k, s.anteil)
        st.markdown(f"Für k = {s.k} und große Aufträge mit {s.anteil} % der Server-Zeit: Formel **{E.prozent(lg.grenze(), 2)}**, Zustandskette **{E.prozent(wk, 2)}** ({nz} Zustände), "
                    "beide für exponentielle Laufzeiten. Die Kette zählt laufende Aufträge je Klasse und die Klasse des Ältesten bei vollem Warteraum; sie braucht die Formel nicht.")
        st.markdown(f"Prüfwerte: brauchen alle Aufträge 3 von 8 Servern, ist die Grenze {E.prozent(G.fcfs_grenze_alle_gleich(8, 3), 0)}; zwei Drittel der Aufträge brauchen 1 Server, ein Drittel 8 von 8: "
                    f"{E.prozent(G.fcfs_grenze_1k(8, 1 / 3), 1)} (die Literatur nennt für diese Lage Instabilität „um 0,6“); k = 8, 1 oder 8 Server je zur halben Server-Zeit: "
                    f"{E.prozent(E.lage_eins_oder_k(8, 0.5).grenze(), 2)}.")

# --- Mathematische Formulierung ------------------------------------------------------------------------------------------------------------

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/grosse-neben-kleinen-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind $k$ gleiche Server und Aufträge, die $n$ davon gleichzeitig brauchen und mit der Last $\rho$ ankommen. Gesucht ist die höchste Last, die der Reihe-nach-Betrieb verkraftet, und was eine Regel, die Lücken füllt, sperrt oder reserviert, daran ändert.

| Symbol | Bedeutung |
|---|---|
| $k$ | Zahl der gleichen Server |
| $n$ | Bedarf eines Auftrags in Servern |
| $a$ | Anteil der Server-Zeit, den große Aufträge ($n = k$) verlangen |
| $q$, $p = 1 - q$ | Anteil großer und kleiner Aufträge an der Zahl der Aufträge |
| $\lambda$ | Ankunftsrate in Aufträgen je Zeiteinheit |
| $\rho$ | Last: Anteil der Server-Zeit, den die ankommende Arbeit verlangt |
| $H_l$ | harmonische Zahl $1 + 1/2 + \dots + 1/l$ |
| $\hat d$ | angegebene Höchstlaufzeit eines Auftrags |
| $T$ | Wartezeit, ab der die harte Sperre oder die Reservierung greift |
| $\ell$ | Schwelle der Räumregel nach dem Vorbild Quickswap |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/grosse-neben-kleinen-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(T.LESEHILFE)
    for text, formel in T.FORMELN:
        st.markdown(text)
        st.latex(formel)
    st.markdown(T.FORMEL_SATZ)

with st.expander("🚧 Was das Modell nicht enthält"):
    st.markdown(T.NICHT_ENTHALTEN)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zum Thema: [IT-Systeme und Rechenzentren](https://sebastianhanisch.net/it-systeme-rechenzentren-optimierung.html)."
)
