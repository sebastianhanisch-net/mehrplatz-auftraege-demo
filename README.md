# Große Aufträge neben kleinen: füllen, sperren oder reservieren? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-mehrplatz-auftraege-demo.streamlit.app/)**

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`). Ein **erfundener Online-Dienst** mit eigenen Servern rechnet neben vielen kleinen Aufträgen, die je **einen** Server brauchen, **große Aufträge, die mehrere Server gleichzeitig** brauchen. Die Demo vergleicht in einer **Modellrechnung mit erzeugten Aufträgen** fünf Startregeln: der Reihe nach starten, Lücken füllen (First-Fit), eine harte Sperre, eine Reservierung (EASY-Backfilling ist die Reservierung mit Schwelle 0) und eine Räumregel (in Anlehnung an Quickswap). **Anwendungsbeispiel, keine Beratung:** alle Daten sind erfunden, es gibt keine Mitschnitte echter Rechenzentren, und die Demo behauptet keine eigene Rechenzentrumserfahrung.

Verwandte Demos: [`restaurant-tischmix-demo`](https://github.com/sebastian-hanisch/restaurant-tischmix-demo) (Gruppen an festen Tischen; wer nicht passt, verlässt das System oder wartet mit Geduld, hier dagegen blockiert er die Warteschlange) und [`volles-netz-demo`](https://github.com/sebastian-hanisch/volles-netz-demo) (gleiche Art Befund, anderes Modell: unter 100 % Last läuft das System trotzdem voll).

## Warum dieses Problem

Der älteste Auftrag braucht alle acht Server. Sieben sind frei. Darf ein kleiner Auftrag, der nach ihm kam, einen davon nehmen? Wer streng der Reihe nach startet, lässt Server leer; wer Lücken füllt, kann große Aufträge sehr lange warten lassen (k = 16, große Aufträge 20 % der Server-Zeit, Last 48,1 %: Wartezeit der großen Aufträge im Mittel 106,4 gegen 4,3 Zeiteinheiten). Die Demo zeigt, **wie hoch die Last höchstens sein darf, damit „der Reihe nach“ noch Schritt hält** (exakt gerechnet), was ein Schutz für große Aufträge daran ändert und was die vom Auftraggeber **angegebene Höchstlaufzeit** wert ist.

Fünf Ansichten: (1) vier Aufträge auf vier Servern im Belegungsbild, (2) Wartezeit je Größenklasse im stetigen Betrieb, (3) „Nach dem Stau“: 2000 Aufträge warten, die Ankünfte laufen weiter, (4) Auslastung bei Dauerrückstand je Art der angegebenen Höchstlaufzeit, (5) die exakte Grenze von „der Reihe nach“ über Server und Anteil großer Aufträge.

## Modell

* k gleiche Server; ein Auftrag braucht n von ihnen gleichzeitig und hält sie über seine ganze Laufzeit (kein Unterbrechen, kein Umziehen, keine Netz-Topologie). In der Literatur heißt das Modell *multiserver-job queue*, der Sonderfall „1 oder k“ *one-or-all*.
* Aufträge kommen als Poisson-Strom, Laufzeiten sind exponentiell mit Mittel 1, soweit nicht anders genannt (Ansicht 4 wählt auch gleichverteilt von 0,5 bis 1,5, fest und hyperexponentiell mit Quadrat des Variationskoeffizienten 4).
* **Last** = Anteil der Server-Zeit, den die ankommende Arbeit verlangt. **Wartezeit** = Start minus Ankunft, **Verweilzeit** = Wartezeit plus Laufzeit. „Länger als T“ ist streng.
* **Angegebene Höchstlaufzeit** = die vom Auftraggeber genannte Obergrenze der Laufzeit; nur Reservierung und EASY nutzen sie. **Kein Abbruch am Limit:** ein Auftrag, der länger läuft als angegeben, läuft weiter.
* **Auslastung bei Dauerrückstand** = Anteil belegter Server-Zeit in der zweiten Hälfte eines Laufs mit 95 % Last und 3000 Aufträgen Anfangsrückstand (40 000 Ankünfte). Für „der Reihe nach“ trifft sie bei exponentiellen Laufzeiten die exakte Grenze bis auf Messrauschen (etwa ±1 Prozentpunkt); für die anderen Regeln ist sie ein Messwert dieses Aufbaus, keine bewiesene Kapazität.
* **Rückstandsprobe:** zur Zeit 0 warten 2000 Aufträge. „Abgebaut“ = höchstens 100 Aufträge im System, „wächst“ = mehr als 4000, „offen“ = keins von beidem, bis alle Ankünfte aufgebraucht sind (aufgebrauchte Ankünfte zählen nie als abgebaut).
* **Grenze von „der Reihe nach“** für „1 oder k“ (q = Anteil großer Aufträge an der Zahl der Aufträge, p = 1 − q, H_l = 1 + 1/2 + … + 1/l): E = Σ_{l=0..k} p^l·q·H_l + p^(k+1)·(H_k + (1 + p/q)/k) + 1 und Grenze = (p + q·k) / (q·E·k). Für beliebige Mischungen rechnet eine gesättigte Zustandskette (Anzahl laufender Aufträge je Klasse und Klasse des Ältesten bei vollem Warteraum) dieselbe Zahl. Formeln und Lesehilfe stehen im 📐-Expander der App.

## Methodik

| Regel | Was sie tut | Was sie wissen muss |
|---|---|---|
| Der Reihe nach (FCFS) | Passt der Älteste nicht, startet niemand. | nichts über die Laufzeit |
| Lücken füllen (First-Fit) | In Ankunftsfolge startet jeder, der gerade passt. | nichts über die Laufzeit |
| Füllen mit harter Sperre nach T | Wie Lücken füllen; wartet der Älteste länger als T und passt nicht, startet nichts, bis er läuft. | nichts über die Laufzeit |
| Füllen mit Reservierung nach T | Wie Lücken füllen; danach bekommt der Älteste den frühesten Start laut Angaben, andere starten nur, wenn sie ihn nach den Angaben nicht verzögern. | angegebene Höchstlaufzeit |
| EASY-Backfilling | Reservierung sofort für den Ältesten (Schwelle T = 0). | angegebene Höchstlaufzeit |
| Räumen nach Schwelle (in Anlehnung an Quickswap von Chen u. a.) | Nur für „1 oder k“: sind höchstens ℓ kleine Aufträge im System und wartet ein großer, wird geräumt, dann laufen die wartenden großen nacheinander. Hier wird nur geräumt, wenn ein großer wartet. | nichts über die Laufzeit |
| Größte zuerst (MSF) | Der größte Bedarf startet zuerst, soweit er passt (nur im Methodenvergleich). | nichts über die Laufzeit |

**Praxisbezug (nur so gemeint):** Die Dokumentation von PBS Professional beschreibt für „verhungernde“ Aufträge, dass keine Aufträge niedrigerer Priorität starten, bis der verhungernde laufen kann, außer es ist Backfilling eingeschaltet (Standardschwelle 24 Stunden; ob die Funktion ab Werk eingeschaltet ist, sagt die gelesene Seite nicht). **Die harte Sperre dieser Demo entspricht nur dem Betrieb ohne Backfilling.** Slurm startet laut Dokumentation einen Auftrag über den Backfill-Planer nur, wenn er den erwarteten Start keines höher priorisierten verzögert, und beendet Aufträge beim Erreichen ihres Zeitlimits; beides ist hier anders (kein Abbruch am Limit, keine Prioritäten). Wie sich PBS oder Slurm unter Rückstand verhalten, ist **nicht gemessen**; die Demo behauptet nichts über ein bestimmtes Produkt.

**Quellen** (Lesestufe in Klammern): Grosof und Harchol-Balter, „ServerFilling: A better approach to packing multiserver jobs“, ApPLIED 2023 (ganz gelesen): FCFS verschwendet Server, First-Fit-Backfilling kann große Aufträge stark verzögern, EASY reserviert nur für den Ersten, unter welchen Lasten EASY- und Conservative-Backfilling den höchstmöglichen Durchsatz erreichen, ist laut Text nicht verstanden. Chen u. a., „Improving Nonpreemptive Multiserver Job Scheduling with Quickswap“, arXiv 2509.01893 (Einleitung, Abschnitt 4.2 und Satz 1 in Abschnitt 5.1): dort die Regel *Most Servers First with Quickswap* mit Schwelle ℓ für „1 oder k“ und der Satz, dass sie bei jeder Schwelle von 0 bis k − 1 jede Last stabil hält, die überhaupt eine Regel stabil halten kann (Poisson-Ankünfte, exponentielle Laufzeiten). Die Räumregel der Demo ist daran angelehnt, nicht nachgebaut: Sie räumt nur, wenn ein großer Auftrag wartet; für diese Abwandlung ist damit nichts bewiesen. Grosof, Harchol-Balter und Scheller-Wolf, „Stability for Two-class Multiserver-job Systems“, arXiv 2010.00631 (Einleitung): Stabilitätsgrenze für zwei Klassen mit exponentiellen Laufzeiten unter „der Reihe nach“ in geschlossener Form. Tsafrir, Etsion und Feitelson, „Modeling User Runtime Estimates“, JSSPP 2005 (Zusammenfassung, Abschnitt 2 und Anfang von Abschnitt 5): in den vier dort untersuchten Protokollen häufen sich die Angaben auf wenige Werte (etwa 20 Werte decken rund 90 % der Aufträge), und der höchste erlaubte Wert gehört zu den häufigen. Dokumentation von Slurm (`sched_config`, `slurm.conf`, Priorität) und PBS Professional 2021.1 (Auszüge). Eine Stabilitätsrechnung für EASY- oder conservative backfilling habe ich nicht gefunden; **die Demo erhebt keinen Neuheitsanspruch.**

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen stammen aus `data/mpa_frozen.json` (erzeugt von `tools/mpa_make_frozen.py`, Abschnittsname in der letzten Spalte) oder aus den genannten Tests. Alles gilt für Modellrechnungen mit erzeugten Aufträgen, Poisson-Ankünfte, ein Auftrag hält seine Server ohne Unterbrechung, kein Abbruch am Limit, exponentielle Laufzeiten, soweit nicht anders genannt. „Gemessen“ heißt nicht „bewiesen“.

| Nr. | Befund | Beleg |
|---|---|---|
| B1 | **Die höchste Last von „der Reihe nach“ ist exakt berechenbar.** k = 8 Server, 1 oder 8 Server je Auftrag, große Aufträge je die Hälfte der Server-Zeit: 59,37 %. Formel und Zustandskette geben dieselbe Zahl (Unterschied unter 1e-9, getestet für 30 Paare aus k und q). Gemessen bei Dauerrückstand: 58,9 % (Median über 8 Zufalls-Seeds, 40 000 Ankünfte). | `test_oracle_grenze.py`, `test_handwerte.py`, Abschnitt `kapazitaet` |
| B2 | **Der Rückstand wächst ungefähr mit der berechneten Rate.** Bei 65, 70, 80 und 90 % Last (k = 8, halb/halb) bis 4000 im System gemessen nach 7398, 4043, 2009 und 1373 Zeiteinheiten (Median über 10 Zufalls-Seeds), die Formel 2000 / ((Last − Grenze)·k / mittlerer Bedarf) gibt 7901, 4183, 2155 und 1451: die Messung liegt 3,4 bis 6,8 % darunter, also etwas schneller als berechnet; die Einzelläufe streuen um etwa ±15 %, die Ursache der Abweichung ist nicht untersucht. | `test_oracle_grenze.py`, `test_claims.py`, Abschnitt `rueckstand` |
| B3 | **Die harte Sperre fällt bei großem Rückstand auf „der Reihe nach“ zurück.** k = 8, halb/halb, T = 20 und T = 200: bei 55 % Last baut sich der Rückstand in 10 von 10 Läufen ab, bei 65, 70, 80 und 90 % wächst er in 10 von 10, genau wie bei „der Reihe nach“; Auslastung bei Dauerrückstand 58,9 % mit und ohne Sperre. Zum Vergleich Lücken füllen in derselben Lage: Auslastung 98,8 %, der Rückstand baut sich bei allen fünf Lasten in 10 von 10 Läufen ab. **Ausnahme:** k = 16, große Aufträge 20 % der Server-Zeit: T = 20 wächst ab 70 % in 10 von 10, T = 200 baut bei 70, 80 und 90 % in 7, 9 und 10 von 10 Läufen ab. | Abschnitte `rueckstand`, `kapazitaet`; `test_claims.py` |
| B4 | **Aus dem leeren System zeigt sich das Wachsen oft erst spät.** k = 8, halb/halb, Schwelle 2000 im System: T = 20 bei 65 % Last überschreitet sie in 12 von 20 Läufen bis 50 000 Ankünfte und in 20 von 20 bis 400 000; T = 30 bei 70 %: 5 und 16 von 20; Lücken füllen bei 65 %: 0 und 0 von 20. | Abschnitt `kipp` |
| B5 | **Eine Reservierung mit nur zu hohen Angaben hält die Server belegt.** k = 8, halb/halb, Reservierung nach T = 20: mit exakten Angaben, bis zehnfach, bis hundertfach und groben Stufen baut sich der Rückstand bei 55, 65, 70, 80 und 90 % Last in 10 von 10 Läufen ab (20 von 20 Zellen); Auslastung bei Dauerrückstand 99,8 %, 99,6 %, 98,8 % und 96,5 %. Dasselbe Bild (alle 20 Zellen 10 von 10) in k = 16 mit 20 % und in den Größen 1, 2, 4, 8 auf 8 Servern. | Abschnitte `rueckstand`, `kapazitaet` |
| B6 | **Nennen alle dieselbe sehr große Höchstlaufzeit, bleibt die Reservierung nahe an „der Reihe nach“.** k = 8, halb/halb: Auslastung bei Dauerrückstand 62,3 % gegen 58,9 %; der Rückstand wächst ab 65 % in 10 von 10 Läufen. In k = 16 mit 20 % wächst er ab 70 %, in den Größen 1, 2, 4, 8 ab 80 %. **Gegenfall:** Größen 3 und 5 auf 8 Servern (Grenze 80,0 %): mit gleichen Angaben 99,9 %. | Abschnitte `rueckstand`, `raster` |
| B7 | **Fehlen die brauchbaren Angaben bei einem Teil der Aufträge, sinkt die Auslastung.** k = 8, halb/halb, Auslastung bei Dauerrückstand, übrige Angaben bis zehnfach zu hoch: 20 / 50 / 80 % ohne Angabe 84,8 / 68,5 / 61,6 %. In k = 16 mit 20 %: 79,0 / 65,6 / 60,8 %, dort liegt „80 % ohne“ unter „alle gleich“ (68,4 %): **mehr fehlende Angaben sind nicht durchweg schlechter**; eine Ursache ist nicht untersucht. Rückstandsprobe (k = 8, halb/halb): bei 50 % ohne Angabe wächst der Rückstand ab 70 % Last, bei 80 % ohne Angabe ab 65 %, jeweils in 10 von 10 Läufen. | Abschnitte `kapazitaet`, `rueckstand` |
| B8 | **Eine Reservierung mit lückenhaften Angaben kann weniger leisten als „der Reihe nach“.** Raster aus 27 Lagen (k = 4, 8, 16, 32 mit Anteilen großer Aufträge 10 bis 80 % der Server-Zeit sowie drei weitere Mischungen), 8 Zufalls-Seeds je Auslastung, 10 je Probe, gezählt bei der frei gewählten Schwelle von 2 Prozentpunkten (knappe Lagen kippen bei einer anderen Schwelle auf die andere Seite): bei 50 % ohne brauchbare Angabe liegt die Auslastung bei Dauerrückstand in 4 von 27 Lagen im Median mehr als 2 Prozentpunkte unter der exakten Grenze von „der Reihe nach“ (und kein Lauf darüber), bei 80 % in 9 von 27, bei 95 % in 4 von 27, bei 20 % und bei „alle gleich“ in 0 von 27. In der Rückstandsprobe 5 Prozentpunkte unter der Grenze wächst der Rückstand bei 50 % ohne Angabe in 5 von 27 Lagen in 10 von 10 Läufen, den „der Reihe nach“ in 10 von 10 abbaut, bei 80 % ebenfalls in 5 von 27; schon bei 20 % ohne Angabe wächst er in 2 von 27 Lagen (k = 32 mit 10 und 20 %), obwohl die Auslastung dort nicht als schlechter zählt. Betroffen sind Lagen mit k = 16 und k = 32 und Anteilen großer Aufträge bis 35 % (bei 80 % ohne Angabe für k = 32 auch 50 %), bei 80 % ohne Angabe außerdem k = 8 mit 10 und 20 %; bei k = 4 keine. Eine Ursache ist nicht untersucht. | Abschnitt `raster`, `test_claims.py` |
| B9 | **In „1 oder k“ ändern mehr Reservierungen nichts.** In „1 oder k“ sind die Startzeiten bei 1, 4 und 16 Reservierungen Auftrag für Auftrag gleich (Eigenschaftstest auf 600 Aufträgen mit k = 8; Begründung, kein Beweis: der erste große Auftrag sperrt schon alles, was weitere sperren könnten). Rückstandsprobe mit 4 und 16 Reservierungen (Angaben bis zehnfach): in allen 3 Mischungen und 5 Lasten 10 von 10 abgebaut. Die Auslastung mit mehreren Reservierungen ist nicht gemessen; in Mischungen mit mehr als zwei Größen können mehr Reservierungen die Startzeiten ändern, das ist hier nicht weiter untersucht. | `test_eigenschaften_regeln.py`, Abschnitt `rueckstand` |
| B10 | **Wie weit die Reservierung mit gleichen Angaben vom Reihe-nach-Betrieb entfernt liegt, hängt an der Streuung der Laufzeiten: je größer die Streuung, desto näher.** k = 8, halb/halb, Auslastung bei Dauerrückstand, „der Reihe nach“ / Reservierung mit gleichen Angaben: feste Laufzeiten 81,5 / 100,0 %; gleichverteilt von 0,5 bis 1,5: 76,4 / 86,0 %; exponentiell 58,9 / 62,3 %; hyperexponentiell (Quadrat des Variationskoeffizienten 4): 45,3 / 46,2 %. | Abschnitt `kapazitaet` |
| B11 | **Unter der Grenze von „der Reihe nach“ ist Lücken füllen für k ≤ 16 in Ausnahmefällen im Mittel schlechter.** Mittlere Verweilzeit bei 70 % der Grenze: in 2 von 18 Rasterlagen (k = 16 mit 10 und 20 % Anteil großer Aufträge) mehr als 2 % über der von „der Reihe nach“, in 0 von 120 zufälligen Mischungen bei 60 % und in 0 von 120 bei 90 % der Grenze. Beispiel k = 16, 1 oder 16 Server, große Aufträge 20 % der Server-Zeit (1,5 % der Aufträge), Last 48,1 %: Verweilzeit 3,83 gegen 2,77 (100 000 Ankünfte, 8 Zufalls-Seeds), in langen Läufen 4,09 gegen 2,75 (1 Million Ankünfte, 3 Zufalls-Seeds); Wartezeit der großen Aufträge 106,4 gegen 4,3. Raster und Zufallsmischungen reichen nur bis k = 16. Eine kleine Zusatzprobe der unabhängigen Prüfung außerhalb der vorgerechneten Messreihe (1 oder k, 70 % der Grenze, 2 Zufalls-Seeds mit je 100 000 Ankünften, k = 24, 32 und 48 mit 10, 20 und 35 % Anteil großer Aufträge) fand Lücken füllen in 9 von 9 Lagen schlechter; für k ≥ 24 ist es danach eher die Regel als die Ausnahme, gemessen ist es hier nicht. | Abschnitte `ausnahme`, `normallast`, `lang` |
| B12 | **EASY mit nur zu hohen Angaben (bis zehnfach) ist in 5 von 6 Lagen im Mittel besser als Lücken füllen, in einer knapp schlechter** (k = 4, halb/halb, Last 64,2 %: 2,73 gegen 2,70). Mit gleichen Angaben für alle ist EASY in 4 von 6 Lagen schlechter als Lücken füllen. Quickswap (ohne Zeitangaben, ℓ auf anderen Zufalls-Seeds abgestimmt) liegt in 5 von 6 Lagen unter der abgestimmten harten Sperre, nicht bei k = 4. | Abschnitt `normallast`, `test_claims.py` |
| B13 | **Überwiegend zu niedrige Angaben (lognormal, σ = 1, rund 69 % zu niedrig, kein Abbruch):** Auslastung bei Dauerrückstand 88,4 %; der Rückstand baut sich bei 55 bis 80 % in 10 von 10 Läufen ab, bei 90 % wächst er in 9 von 10 Läufen (einmal offen). | Abschnitte `kapazitaet`, `rueckstand` |

**Tabelle der Lage k = 16, große Aufträge 20 % der Server-Zeit, Last 61,9 %** (mittlere Verweilzeit; Wartezeit der großen Aufträge; 100 000 Ankünfte, 8 Zufalls-Seeds, Schwellen auf anderen Zufalls-Seeds abgestimmt; `normallast`): Der Reihe nach 9,24; 11,1. Lücken füllen 19,51; 430,3. Größte zuerst 19,74; 364,3. Harte Sperre (T = 16) 2,49; 14,5. Quickswap (ℓ = 8) 2,32; 3,6. EASY mit exakten Angaben 1,55; 4,3, mit Angaben bis zehnfach 2,13; 12,7, mit gleichen Angaben 9,26; 11,3. Keine Regel ist in allen Spalten und ohne Voraussetzung vorn: EASY braucht Angaben, Quickswap ist nur für „1 oder k“ definiert, und die Zahlen gelten für diese Lage.

## Befunde und Korrekturen gegenüber der ersten Rechnung

Die Messreihen vor dem Bau waren Erwartungen; jede Zahl oben ist im Bau neu gemessen. Abweichungen:

* **B8 (lückenhafte Angaben) war nur in einer Lage gesehen** und ist jetzt über ein Raster gezählt: bestätigt, aber auf k ≥ 16 (und mit 80 % ohne Angabe k = 8 mit 10 und 20 %) begrenzt; bei k = 4 tritt es nicht auf.
* **B3, T = 200 in k = 16 mit 20 %:** der Rückstand baut sich dort bei 70 bis 90 % meist ab; die Aussage „die harte Sperre fällt auf ‚der Reihe nach‘ zurück“ gilt für k = 8, halb/halb, und nicht für diese Mischung.
* **B4:** T = 20 bei 65 % kippt in 12 von 20 Läufen bis 50 000 Ankünfte (erste Rechnung: 6 von 20); bis 400 000 in 20 von 20 wie erwartet. Die Zahl bis 50 000 hängt am Zufall, nur das Muster „spät und dann in allen Läufen“ ist stabil.
* **B2:** die gemessenen Zeiten liegen 3,4 bis 6,8 % unter der Formel (erwartet: innerhalb 12 %).
* **B13:** bei 90 % wächst der Rückstand in 9 von 10 Läufen, einer bleibt offen (erwartet: 10 von 10).
* **Tabelle der Lage 61,9 %:** „der Reihe nach“ 9,24 (Standardfehler 0,99) statt 8,27; harte Sperre mit abgestimmtem T = 16 statt 32: 2,49 und Wartezeit der großen 14,5 statt 23,8; EASY mit gleichen Angaben 9,26 statt 8,27 (folgt „der Reihe nach“); die übrigen Werte weichen um höchstens 5 % ab. Der Wert von Lücken füllen in der Lage mit Last 48,1 % liegt in langen Läufen bei 4,09 (1 Million Ankünfte) gegen 3,83 bei 100 000 Ankünften; der Unterschied liegt innerhalb von etwa zwei Standardfehlern, ein Einfluss der Lauflänge ist plausibel, aber nicht gesichert.
* **Nicht aufgenommen, weil im Bau nicht gemessen:** der Vergleich von EASY mit verrauschten Angaben gegen Lücken füllen bei 80 % Last (σ = 1 und σ = 2) und die Auslastung mit mehreren Reservierungen bei den Größen 1, 2, 4, 8. In Ansicht 2 lässt sich der erste Vergleich selbst einstellen; die Demo macht dazu keine Aussage.

## Ehrliche Grenzen

* **Modellrechnung mit erzeugten Aufträgen**, keine echten Mitschnitte, keine Prioritäten, Fairness-Konten, mehreren Warteschlangen, Topologie oder ganzen Rechner als Einheit (Slurm merkt ganze Rechner vor, das Modell nicht).
* **Kein Abbruch am Limit:** zu niedrige Angaben zeigen nur den Fall, dass der Auftrag weiterläuft. Reale Systeme beenden ihn oft.
* **Keine Stabilitätsaussage über die Reservierung:** „gemessen“ heißt Läufe aus einem Rückstand (10 Zufalls-Seeds je Zelle), kein Beweis. Eine Stabilitätsrechnung für EASY habe ich nicht gefunden; die Frage gilt laut Literatur als offen.
* **Die Auslastung bei Dauerrückstand ist kein Stabilitätsmaß:** sie kann über der Grenze von „der Reihe nach“ liegen, obwohl der Rückstand bei einer Last 5 Prozentpunkte darunter wächst (k = 32, große Aufträge 10 und 20 % der Server-Zeit, 20 % ohne Angabe: Auslastung 82,5 und 74,1 % gegen die Grenze 76,9 und 63,0 %; Nachrechnung der unabhängigen Prüfung).
* **Andere Laufzeitverteilungen** sind nur bei der Auslastung bei Dauerrückstand (Ansicht 4) gemessen, nicht im stetigen Betrieb oder in der Rückstandsprobe.
* **Der Rückstand wird bei k bis 32 live gerechnet**, die exakte Grenze reicht bis k = 64; Aussagen über größere Cluster macht die Demo nicht.
* **Ursachen sind nicht untersucht** (warum lückenhafte Angaben bei k ≥ 16 schaden, warum die Auslastung nicht monoton mit dem Anteil fehlender Angaben sinkt).
* Einzelläufe der App sind **ein Zufalls-Seed**; die vorgerechneten Zahlen stehen über mehrere Zufalls-Seeds und sind als solche gekennzeichnet.

## Verifikation

Zahl der Tests: siehe Abschnitt Tests.

- **Orakel Ablauf** (`tests/test_oracle_ablauf.py`): die schnelle Simulation (Minimum-Baum, Warteschlange je Klasse) gegen eine schlichte Zweitfassung aus den Definitionen (`tests/reference_sim.py`): identische Startzeiten auf Zufallsinstanzen für jede Regel und jede Art der Angabe, auch bei Last über 100 %. Im Bau zusätzlich 3120 Prüfungen mit großen Warteschlangen, 0 Abweichungen.
- **Orakel Grenze** (`tests/test_oracle_grenze.py`): Formel gegen Zustandskette gegen unabhängige Simulation des gesättigten Systems gegen gemessene Auslastung bei Dauerrückstand gegen die Wachstumsrate des Rückstands.
- **Orakel Kennzahlen** (`tests/test_oracle_definitionen.py`): Auslastung als Zeitintegral gegen erledigte Server-Zeit, Little-Beziehung, Wartezeit und Verweilzeit aus den Startzeiten.
- **Literaturwerte** (`tests/test_literatur_grenze.py`): 75 % bei 3 von 4 und 3 von 8 Servern; um 0,6 in der Lage der Veröffentlichung (hier 59,5 %).
- **Handwerte** (`tests/test_handwerte.py`): vier Aufträge auf vier Servern (Startzeiten, Verweilzeiten, zu niedrige und gleiche Angaben, Schwellen), Grenze bei 2 Servern 6/7, Wachstumsrate.
- **Eigenschaften** (`tests/test_eigenschaften_regeln.py`): nie mehr als k Server belegt, der Reihe nach startet in Ankunftsfolge, First-Fit lässt keinen Passenden zurück, EASY = Reservierung mit Schwelle 0 = eine Reservierung, gleiche Angaben unabhängig von ihrer Höhe, der Älteste startet bei exakten Angaben nicht nach seinem Reservierungstermin.
- **Randfälle, Zweige** (`tests/test_randfaelle.py`): ein Server, keine oder nur große Aufträge, alle gleich groß, Last nahe 0, Schwellen am Rand, aufgebrauchte Ankünfte zählen als „offen“, Laufzeit am Regler-Maximum unter 2 Sekunden.
- **Zahlen und Texte** (`tests/test_claims.py`, `tests/test_frozen.py`, `tests/test_verdicts.py`): jede Zahl der Befundtabelle gegen die vorgerechneten Daten, Verdikt-Texte an von Hand gesetzten Werten.
- **Oberfläche** (`tests/test_app.py`, `tests/test_layout.py`, `tests/test_footer.py`, `tests/test_presets.py`): jede Ansicht, jedes Preset, jeder Regler an seinen Grenzen, jede Regel einzeln, jede Auswahloption, Permalink; Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben.
- **Plattform:** Zufall über ganzzahligen SplitMix64 (`mpa_rng.py`); Tests, die Zufallsläufe vergleichen, prüfen Bänder, weil `numpy.log` an der letzten Binärstelle plattformabhängig ist. `python tools/mpa_make_frozen.py --check` rechnet einzelne Zellen jedes Abschnitts neu.

## Tests

395 Tests, seriell in rund 2 Minuten (den größten Teil davon brauchen die Bedienungsläufe der App mit AppTest). Sie umfassen die Orakel-Tests, die Handrechnung, die Eigenschaftstests der Regeln, den Abgleich mit den veröffentlichten Werten aus der Literatur, die Prüfung jedes Satzes der Befundtabelle gegen die vorgerechneten Daten, Randfälle, Voreinstellungen, Kopf-, Fuß- und Layoutprüfungen sowie die Bedienung der App über alle Ansichten, Optionen und Reglergrenzen.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App: Kopf, Ansichten, Kernfragen, Expander |
| `mpa_sim.py` | Kern: Ereignissimulation aller Regeln (Minimum-Baum für „ältester Wartender mit Angabe ≤ x“) |
| `mpa_grenze.py` | Grenze von „der Reihe nach“: Formel für „1 oder k“, gesättigte Zustandskette, Packbarkeit, Wachstumsrate |
| `mpa_inputs.py` | Ankünfte, Bedarf, Laufzeiten und Angaben aus Zufalls-Seeds |
| `mpa_rng.py` | Zufall: ganzzahliger SplitMix64 (Vorlage der Portfolio-Werkzeuge, ergänzt um vektorisierte Ströme) |
| `mpa_evaluation.py` | Kennzahlen, Lagen, Rückstandsprobe, Verdikte, Kernfragen |
| `mpa_ansichten.py` | die fünf Ansichten (Darstellung, Zwischenspeicher) |
| `mpa_frozen.py` | Zugriff auf die vorgerechneten Messreihen |
| `mpa_constants.py` | Regler-Grenzen, Namen, Farben, Presets |
| `mpa_texts.py` | feste Texte, Lesehilfe, Formeln |
| `mpa_presets.py` | Permalink, Presets (Schnellstart), Zufalls-Seed-Button |
| `mpa_layout.py` | Fester Kopf (Stylesheet) |
| `mpa_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `modul_frisch.py` | Hilfsmodul: frischer Import der Rechenmodule beim Neustart (Kopie aus `taktik-muster-demo`) |
| `data/mpa_frozen.json` | vorgerechnete Messreihen (Raster, Ausnahme, Normallast, lange Läufe, Rückstand, Kapazität, Kippen) |
| `tools/mpa_make_frozen.py` | erzeugt `data/mpa_frozen.json` abschnittsweise, `--check` rechnet Stichproben neu |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `tests/` | Orakel, Handwerte, Literaturwerte, Eigenschaften, Randfälle, Zahlen, Verdikte, Oberfläche |

## Bewusst nicht umgesetzt

Unterbrechende Verfahren (ServerFilling, MaxWeight mit Unterbrechen); conservative backfilling für alle Wartenden; Prioritäten, Fairness-Konten, mehrere Warteschlangen; Abbruch am Limit; Netz-Topologie und ganze Rechner; Kosten oder Energie; Nachbildung eines bestimmten Produkts; ein Optimum-Vergleich der Regeln. Mehrere Reservierungen kommen nur als eine Zeile im Methodenvergleich vor (B9), der Kern kann sie rechnen. Eine eigene Erklärseite gibt es noch nicht.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy, SciPy und pandas.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zum Thema: [IT-Systeme und Rechenzentren](https://sebastianhanisch.net/it-systeme-rechenzentren-optimierung.html).
