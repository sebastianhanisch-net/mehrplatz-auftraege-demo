"""Konstanten: Regler-Grenzen, Namen der Regeln, Farben, Presets.

Rechenaufwand am Regler-Maximum (k = 32, 40 000 Ankünfte, Reservierung): rund 0,5 bis 0,8 s je Lauf (Ansicht 2 rechnet höchstens vier, Ansicht 3 höchstens drei Läufe);
die Grenze „der Reihe nach“ (Ansicht 5) löst für k bis 64 eine Kette mit höchstens einigen tausend Zuständen (unter 0,1 s)."""

# ---- Regler ---------------------------------------------------------------------------------------------------------------------------------
K_MIN, K_MAX, DEFAULT_K = 4, 32, 16
ANTEIL_MIN, ANTEIL_MAX, DEFAULT_ANTEIL = 5, 80, 20  # Prozent der Server-Zeit, die große Aufträge (alle k Server) brauchen
LAST_MIN, LAST_MAX, DEFAULT_LAST = 20.0, 95.0, 48.1  # Prozent der Server-Zeit
SEED_MAX, DEFAULT_SEED = 999999, 101
T_WERTE = (0.0, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 20.0, 32.0, 64.0, 200.0)
DEFAULT_T = 2.0
ELL_WERTE = ("0", "1", "k/2", "k − 1")
DEFAULT_ELL = "k − 1"
K_GRENZE_MAX = 64  # nur die exakte Grenze in Ansicht 5 reicht bis k = 64

# ---- Lauflängen der Live-Rechnung --------------------------------------------------------------------------------------------------------------
LIVE_N, LIVE_WARM = 40_000, 4_000  # Ansicht 2: 40 000 Ankünfte, die ersten 4 000 zählen nicht, gezählt wird bis Index 36 000
MAX_REGELN_ANSICHT2, MAX_REGELN_ANSICHT3 = 4, 3

# ---- Ansichten (Reiter) --------------------------------------------------------------------------------------------------------------------
ANSICHTEN = ("1 Die Idee im Bild", "2 Wer wartet?", "3 Nach dem Stau", "4 Zeitangaben", "5 Wo ist die Grenze?")

# ---- Regeln --------------------------------------------------------------------------------------------------------------------------------
REGELN = {
    "fcfs": "Der Reihe nach (FCFS)",
    "ff": "Lücken füllen (First-Fit)",
    "age": "Füllen mit harter Sperre nach T",
    "res": "Füllen mit Reservierung nach T",
    "easy": "EASY-Backfilling (Reservierung sofort)",
    "msfq": "Räumen nach Schwelle (Quickswap)",
    "msf": "Größte zuerst (MSF)",
}
DEFAULT_REGELN = ["fcfs", "ff", "easy"]

# ---- Zeitangaben --------------------------------------------------------------------------------------------------------------------------------
ANGABE_NAMEN = {
    "exakt": "exakt (Angabe = wirkliche Laufzeit)",
    "faktor10": "nur zu hoch, bis zehnfach",
    "faktor100": "nur zu hoch, bis hundertfach",
    "stufen": "grobe Stufen (1, 4, 16, 64, sehr groß), nur zu hoch",
    "sigma1": "verrauscht, im Mittel richtig (rund 69 % zu niedrig)",
    "gleich": "alle nennen dieselbe sehr große Höchstlaufzeit",
    "ohne20": "20 % nennen nur die sehr große Höchstlaufzeit, übrige bis zehnfach",
    "ohne50": "50 % nennen nur die sehr große Höchstlaufzeit, übrige bis zehnfach",
    "ohne80": "80 % nennen nur die sehr große Höchstlaufzeit, übrige bis zehnfach",
}
DEFAULT_ANGABE = "faktor10"
STREUUNG_NAMEN = {
    "exponentiell": "exponentiell (Streuung 1)",
    "gleichverteilt": "gleichverteilt von 0,5 bis 1,5",
    "fest": "fest (alle gleich lang)",
    "hyperexponentiell": "hyperexponentiell (Streuung 2: Quadrat des Variationskoeffizienten 4)",
}
LAGE_NAMEN = {
    "k8_halb": "k = 8: 1 oder 8 Server, große je halbe Server-Zeit",
    "k16_20": "k = 16: 1 oder 16 Server, große 20 % der Server-Zeit",
    "k8_1248": "k = 8: Größen 1, 2, 4, 8 gleich häufig",
}
DEFAULT_LAGE = "k8_halb"

# ---- Beispiel der Ansicht 1: vier Aufträge auf vier Servern (Ankunft, Server, Laufzeit) ---------------------------------------------------------
BEISPIEL = {"A": (0.0, 2, 4.0), "B": (1.0, 4, 2.0), "C": (2.0, 1, 2.0), "D": (2.0, 1, 5.0)}
BEISPIEL_K = 4
BSP_ANGABEN = {
    "exakt": "alle exakt (D nennt 5)",
    "d_niedrig": "D nennt 2 statt 5 (zu niedrig)",
    "d_hoch": "D nennt 10 (zu hoch)",
    "alle_doppelt": "alle nennen das Doppelte",
    "alle_1000": "alle nennen 1000",
}
DEFAULT_BSP = "exakt"

# ---- Farben --------------------------------------------------------------------------------------------------------------------------------------
FARBEN_AUFTRAG = {"A": "#4c78a8", "B": "#e45756", "C": "#54a24b", "D": "#f58518"}
COLOR_KLEIN = "#4c78a8"
COLOR_GROSS = "#e45756"
COLOR_LINIE = "#2F6B65"
COLOR_GRENZE = "#7f7f7f"
REGEL_FARBEN = {"fcfs": "#7f7f7f", "ff": "#e45756", "age": "#b279a2", "res": "#54a24b", "easy": "#2F6B65", "msfq": "#4c78a8", "msf": "#f58518"}

# ---- Presets (Schnellstart) ---------------------------------------------------------------------------------------------------------------------
PRESETS = {
    "Vier Aufträge": {
        "ansicht": 0, "k": DEFAULT_K, "anteil": DEFAULT_ANTEIL, "last": DEFAULT_LAST, "regeln": ["fcfs", "ff", "easy"], "t": 2.0, "ell": DEFAULT_ELL,
        "angabe": DEFAULT_ANGABE, "bsp": "exakt", "lage": DEFAULT_LAGE, "streuung": "exponentiell", "seed": DEFAULT_SEED,
    },
    "Füllen schadet (Ausnahme)": {
        "ansicht": 1, "k": 16, "anteil": 20, "last": 48.1, "regeln": ["fcfs", "ff", "easy", "msfq"], "t": 16.0, "ell": "k/2",
        "angabe": "exakt", "bsp": "exakt", "lage": DEFAULT_LAGE, "streuung": "exponentiell", "seed": DEFAULT_SEED,
    },
    "Füllen hilft": {
        "ansicht": 1, "k": 8, "anteil": 50, "last": 53.4, "regeln": ["fcfs", "ff", "easy", "msfq"], "t": 16.0, "ell": "1",
        "angabe": "exakt", "bsp": "exakt", "lage": DEFAULT_LAGE, "streuung": "exponentiell", "seed": DEFAULT_SEED,
    },
    "Nach dem Stau": {
        "ansicht": 2, "k": DEFAULT_K, "anteil": DEFAULT_ANTEIL, "last": 70.0, "regeln": ["age", "ff", "res"], "t": 20.0, "ell": DEFAULT_ELL,
        "angabe": "faktor10", "bsp": "exakt", "lage": "k8_halb", "streuung": "exponentiell", "seed": DEFAULT_SEED,
    },
    "Alle nennen dasselbe": {
        "ansicht": 3, "k": DEFAULT_K, "anteil": DEFAULT_ANTEIL, "last": 65.0, "regeln": ["fcfs", "res"], "t": 20.0, "ell": DEFAULT_ELL,
        "angabe": "gleich", "bsp": "alle_1000", "lage": "k8_halb", "streuung": "exponentiell", "seed": DEFAULT_SEED,
    },
}
PRESET_HELP = {
    "Vier Aufträge": "Vier Aufträge auf vier Servern von Hand nachvollziehen: Der Reihe nach, Lücken füllen und Reservierung liefern verschiedene Startzeiten für die Aufträge B, C und D (Startzeit des großen Auftrags B: 4, 7 und 4).",
    "Füllen schadet (Ausnahme)": "16 Server, 1 oder 16 Server je Auftrag, große Aufträge 20 % der Server-Zeit, Last 48,1 %: hier ist Lücken füllen im Mittel schlechter als der Reihe nach. Eine Ausnahme im untersuchten Bereich (k ≤ 16), für größere k nicht gemessen.",
    "Füllen hilft": "8 Server, 1 oder 8 Server je Auftrag, große Aufträge halbe Server-Zeit, Last 53,4 %: Lücken füllen ist hier viel besser als der Reihe nach.",
    "Nach dem Stau": "2000 Aufträge warten, Last 70 % über der Grenze des Reihe-nach-Betriebs (59,4 %): harte Sperre, Lücken füllen und Reservierung mit Angaben bis zehnfach zu hoch.",
    "Alle nennen dasselbe": "Alle Aufträge nennen dieselbe sehr große Höchstlaufzeit: die Reservierung kann dann kurze und lange Aufträge nicht mehr unterscheiden. In dieser Mischung (8 Server, halb/halb) liegt sie nahe am Reihe-nach-Betrieb; in anderen nicht (Größen 3 und 5 auf 8 Servern: 99,9 % gegen 80,0 % Auslastung bei Dauerrückstand).",
}

# ---- Kurznamen der Angabenarten für Diagramme -----------------------------------------------------------------------------------------------------
ANGABE_KURZ = {
    "exakt": "exakt", "faktor10": "bis 10-fach zu hoch", "faktor100": "bis 100-fach zu hoch", "stufen": "grobe Stufen", "sigma1": "verrauscht (σ = 1)",
    "gleich": "alle gleich (sehr groß)", "ohne20": "20 % ohne", "ohne50": "50 % ohne", "ohne80": "80 % ohne",
}
