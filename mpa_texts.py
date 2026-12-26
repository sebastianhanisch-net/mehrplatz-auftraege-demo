"""Feste Texte der App (ohne Messzahlen: jede Zahl, die ein Befund ist, kommt aus der Rechnung oder den vorgerechneten Daten und steht in mpa_evaluation / mpa_ansichten)."""

TITEL = "Große Aufträge neben kleinen: füllen, sperren oder reservieren?"

EINLEITUNG = """
**Der älteste Auftrag braucht alle acht Server. Sieben sind frei. Darf ein kleiner Auftrag, der nach ihm kam, einen davon nehmen?**

Ein erfundener Online-Dienst rechnet neben vielen kleinen Aufträgen, die je **einen** Server brauchen, **große Aufträge, die mehrere Server zugleich** brauchen
(etwa ein nächtliches Neuberechnen auf allen Servern). Die Demo vergleicht **der Reihe nach starten, Lücken füllen, eine harte Sperre, eine Reservierung** und eine
Räumregel (in Anlehnung an Quickswap) in einer Modellrechnung mit erzeugten Aufträgen: **Anwendungsbeispiel, keine Beratung**, alle Daten erfunden.

Weiter unten stehen die **Kernfragen** und die Expander **🔧 Wie wir das erreichen – vollständiger Methodenvergleich**, **📐 Mathematische Formulierung** und **🚧 Was das Modell nicht enthält**.
"""

ANSICHT_HINWEISE = {
    "1 Die Idee im Bild": "Vier Aufträge auf vier Servern, von Hand nachvollziehbar. Die Seitenleiste wählt die Regeln, die Schwelle T und die Zeitangaben dieser Aufträge.",
    "2 Wer wartet?": "Stetiger Betrieb aus dem leeren System, ein Zufalls-Seed. Die Seitenleiste wählt Server k, Anteil der großen Aufträge, Last, Regeln und deren Einstellungen.",
    "3 Nach dem Stau": "2000 Aufträge warten, die Ankünfte laufen weiter. Feste Lage aus der Seitenleiste (Mischung), dazu Last, Regeln und Zeitangaben.",
    "4 Zeitangaben": "Auslastung bei Dauerrückstand je Art der angegebenen Höchstlaufzeit (vorgerechnet über 8 Zufalls-Seeds). Mischung, Streuung der Laufzeit und Art der Angabe wählt die Seitenleiste.",
    "5 Wo ist die Grenze?": "Die höchste Last, die der Reihe nach verkraftet: exakt gerechnet (exponentielle Laufzeiten). Server k und Anteil der großen Aufträge wählt die Seitenleiste.",
}

SIDEBAR_GRUPPEN = {
    "auftraege": "Gilt für die Ansichten 2 und 5 (Server, Anteil), Ansichten 2 und 3 (Last).",
    "lage": "Gilt für die Ansichten 3 und 4: feste Lagen, die vorgerechnet sind.",
    "regeln": "Gilt für die Ansichten 1 bis 3.",
    "angaben": "Gilt für die Ansichten 2 bis 4 (Ansicht 1 hat eigene Angaben).",
}

METHODEN_TABELLE = """
| Regel | Was sie tut | Was sie wissen muss |
|---|---|---|
| Der Reihe nach (FCFS) | Passt der Älteste nicht, startet niemand. | nichts über die Laufzeit |
| Lücken füllen (First-Fit) | In Ankunftsfolge startet jeder, der gerade passt. | nichts über die Laufzeit |
| Füllen mit harter Sperre nach T | Wie Lücken füllen; wartet der Älteste länger als T und passt nicht, startet nichts, bis er läuft. | nichts über die Laufzeit |
| Füllen mit Reservierung nach T | Wie Lücken füllen; danach bekommt der Älteste den frühesten Start laut Angaben, andere starten nur, wenn sie ihn nach den Angaben nicht verzögern. | die angegebene Höchstlaufzeit jedes Auftrags |
| EASY-Backfilling | Reservierung sofort für den Ältesten (Reservierung mit T = 0). | die angegebene Höchstlaufzeit jedes Auftrags |
| Räumen nach Schwelle (in Anlehnung an Quickswap von Chen u. a.) | Nur für „1 oder alle k Server“: sind höchstens ℓ kleine Aufträge im System und wartet ein großer, wird geräumt (nichts Neues startet), dann laufen alle wartenden großen nacheinander. Hier wird nur geräumt, wenn ein großer wartet. | nichts über die Laufzeit |
| Größte zuerst (MSF) | Der größte Bedarf startet zuerst, soweit er passt (nur im Methodenvergleich). | nichts über die Laufzeit |
"""

PRAXIS_HINWEIS = """
**Praxisbezug (nur so gemeint):** Die Dokumentation von PBS Professional beschreibt für „verhungernde“ Aufträge (starving jobs), dass keine Aufträge niedrigerer Priorität
starten, bis der verhungernde laufen kann, außer es ist Backfilling eingeschaltet; die Standardschwelle ist dort 24 Stunden (Auszug der Dokumentation gelesen; ob die Funktion ab Werk eingeschaltet
ist, sagt die gelesene Seite nicht). **Die harte Sperre dieser Demo entspricht nur dem Betrieb ohne Backfilling.** Slurm startet laut Dokumentation einen Auftrag über den Backfill-Planer nur,
wenn er den erwarteten Start keines höher priorisierten verzögert, und beendet Aufträge beim Erreichen ihres Zeitlimits; beides ist hier anders (kein Abbruch). Wie sich PBS oder Slurm
unter Rückstand verhalten, ist **nicht gemessen**; die Demo behauptet nichts über ein bestimmtes Produkt.
"""

LESEHILFE = """
**Gegeben:** k gleiche Server; Aufträge kommen als Poisson-Strom; jeder braucht n Server **gleichzeitig** und hält sie während seiner ganzen Laufzeit (Mittel 1); die Last ρ ist der Anteil der
Server-Zeit, den die ankommende Arbeit verlangt. **Gesucht:** die höchste Last, die „der Reihe nach“ verkraftet, und was eine Regel, die Lücken füllt, sperrt oder reserviert, daran ändert.

| Symbol | Bedeutung |
|---|---|
| k | Zahl der gleichen Server |
| n | Bedarf eines Auftrags in Servern (1 oder k in den meisten Lagen; Größen 1, 2, 4, 8 in einer Lage) |
| a | Anteil der Server-Zeit, den große Aufträge (n = k) verlangen |
| q, p = 1 − q | Anteil großer bzw. kleiner Aufträge an der Zahl der Aufträge |
| λ | Ankunftsrate in Aufträgen je Zeiteinheit |
| ρ | Last: Anteil der Server-Zeit, den die ankommende Arbeit verlangt |
| H_l | harmonische Zahl 1 + 1/2 + … + 1/l |
| d̂ | angegebene Höchstlaufzeit eines Auftrags (die wirkliche Laufzeit ändert sie nicht) |
| T | Schwelle der harten Sperre bzw. der Reservierung (länger als T wartet der Älteste) |
| ℓ | Schwelle der Räumregel Quickswap (höchstens ℓ kleine Aufträge im System) |
"""

FORMELN = [
    ("Last bei Ankunftsrate λ, Bedarf n und Laufzeit mit Mittel 1:", r"\rho \;=\; \frac{\lambda\,\mathbb{E}[n]}{k}"),
    ("Anteil großer Aufträge an der Zahl der Aufträge, wenn sie den Anteil a der Server-Zeit verlangen (Bedarf 1 oder k):", r"q \;=\; \frac{a}{a+(1-a)\,k}"),
    ("Mittlere Dauer eines Blocks aus L kleinen Aufträgen und einem großen unter „der Reihe nach“ (P(L = l) = p^l q):", r"E \;=\; \sum_{l=0}^{k} p^{l}\,q\,H_l \;+\; p^{k+1}\Bigl(H_k+\frac{1+p/q}{k}\Bigr) \;+\; 1"),
    ("Höchste Last von „der Reihe nach“ (exponentielle Laufzeiten, Bedarf 1 oder k):", r"\rho_{\max}^{\mathrm{FCFS}} \;=\; \frac{p+q\,k}{q\,E\,k}"),
    ("Brauchen alle Aufträge gleich viele Server s:", r"\rho_{\max}^{\mathrm{FCFS}} \;=\; \frac{\lfloor k/s\rfloor\,s}{k}"),
    ("Wachstum des Rückstands über der Grenze, falls „der Reihe nach“ bei Rückstand genau mit der Grenze arbeitet (Aufträge je Zeiteinheit):", r"\frac{d}{dt}\,R \;=\; \bigl(\rho-\rho_{\max}^{\mathrm{FCFS}}\bigr)\,\frac{k}{\mathbb{E}[n]}"),
    ("Reservierung: früheste Startzeit des Ältesten h laut Angaben (e_i = Ende laut Angabe, nicht vor jetzt) und überzählige Server:",
     r"t^{*}=\min\Bigl\{e_i:\ \text{frei}+\sum_{j:\,e_j\le e_i} n_j \ge n_h\Bigr\},\qquad \text{extra}=\text{frei}(t^{*})-n_h"),
    ("Ein anderer Auftrag j darf nachrücken, wenn er h nach den Angaben nicht verzögert:", r"t+\hat d_j\;\le\;t^{*}\quad\text{oder}\quad n_j\;\le\;\text{extra}"),
]
FORMEL_SATZ = (
    "Die Formeln beschreiben die Grenze von „der Reihe nach“ und die Nachrückbedingung vollständig für dieses Modell; die Zustandskette hinter der Grenze (Anzahl laufender Aufträge je Klasse "
    "und Klasse des Ältesten bei vollem Warteraum) steht nur in Worten da und ist in `mpa_grenze.py` umgesetzt. Die Regeln selbst (First-Fit, harte Sperre, Quickswap) sind Ablaufvorschriften, keine Formeln."
)

NICHT_ENTHALTEN = """
* **Keine echten Mitschnitte:** alle Aufträge sind erzeugt (Poisson-Ankünfte, Laufzeiten exponentiell, soweit nicht anders genannt); keine Cluster-Traces.
* **Kein Abbruch am Limit:** ein Auftrag, der länger läuft als angegeben, läuft weiter (so wird zu niedrige Angabe hier gezeigt). Reale Systeme beenden ihn oft.
* **Keine Prioritäten, Fairness-Konten, mehreren Warteschlangen, keine Netz-Topologie, keine ganzen Rechner als Einheit** (Slurm merkt ganze Rechner vor, das Modell nicht).
* **Kein Unterbrechen, Umziehen oder Verkleinern** von Aufträgen; unterbrechende Verfahren aus der Literatur sind nicht umgesetzt.
* **Keine Stabilitätsaussage über die Reservierung:** „gemessen“ heißt hier Läufe aus einem Rückstand, kein Beweis.
* **Kein Optimum:** die Regeln werden nicht gegen eine beste Strategie verglichen.
* Wer nicht passt, **blockiert**; in `restaurant-tischmix-demo` verlässt dagegen bei Geduld 0 jede nicht passende Gruppe das System, und es gibt dort keine Stabilitätsfrage.
"""
