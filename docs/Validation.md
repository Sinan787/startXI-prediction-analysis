# Validierung des Status-Extraktors und der Startelf-Vorhersage

Der Regel-Extraktor erkennt **3 von 183 bestätigten Ausfällen (1,64 % Recall)**. Auf 79 vergleichbaren Partien erzielt die Startelf-Vorhersage mit automatisch erkannten Ausfällen dieselben **631 Treffer** wie die Aufstellungshistorie allein. Mit den im Transkript geprüften Ausfällen erzielt dieselbe Rangregel **644 Treffer**, also **13 mehr oder +0,165 richtig vorhergesagte Starter pro Partie**.

## Referenz und Stichprobe

Die Stichprobe umfasst 100 Pressekonferenzen von Borussia Dortmund (33), Bayern München (34) und dem VfB Stuttgart (33). Ich habe alle 3.033 Belege aus beiden Bögen im jeweiligen Originaltranskript überprüft und daraus 404 identifizierbare Statusvorschläge für das nächste Spiel des eigenen Vereins gebildet. Die Einheit ist `(Konferenz-ID, Spieler-ID, Status)`. Wiederholte Aussagen zählen einmal. Mehrere verschiedene Status für denselben Spieler bleiben erhalten, etwa ein aktueller Trainingswiedereinstieg bei weiterhin offenem Einsatz. [Golddataset.xlsx](../Golddataset/Golddataset.xlsx)

In die Referenz kommen nur Aussagen des Trainers mit eindeutiger Spielerzuordnung und Spielbezug `ja`. `mention`, Reporterfragen und Aussagen über andere Partien liefern keine positiven Statuslabels. Von 229 Statusvorschlägen aus beiden Bögen habe ich alle nach Belegsichtung übernommen. Unter den 175 einseitigen Vorschlägen stützt der Transkriptkontext 135, 31 habe ich verworfen und 9 bleiben offen. Zwei weitere Statusvorschläge hatten keine zuordenbare Spieler-ID. Die 364 übernommenen Fälle ergeben 186 `out`, 70 `doubtful`, 93 `return` und 15 `start_promise` auf allen 100 PKs. Die prüfbedürftigen Entscheidungen wurden separat festgeschrieben, bevor ich die Systemausgabe für diese Auswertung erzeugt und die tatsächlichen Startelfen zum Vergleich geladen habe. Der Entscheidungsteil unten dokumentiert alle Abweichungen von der einfachen Übernahme eines Vorschlags.

Vier PKs haben ausschließlich Einträge in Bogen A. Der Hauptvergleich verwendet die übrigen 96 PKs. Bei `16/3839055` und `27/4373299` fehlt eine dokumentierte Aufstellung vor der PK. Der Extraktor enthält sich in diesen Fällen. Damit bleiben **94 verarbeitete PKs** im Hauptvergleich. Die Sensitivitätsanalysen rechnen die vier einseitigen PKs beziehungsweise die beiden Enthaltungen hinzu.

Die Referenz ist eine Transkriptprüfung der beiden vorhandenen Bögen. Eine vollständige unabhängige menschliche Doppelannotation liegt für diese Stichprobe nicht vor. Die ursprüngliche Vergleichsdatei wies 35 von 1.375 Zeilen in Bogen B als menschlich geprüft aus. Cohens κ beschreibt die ursprüngliche Übereinstimmung der Bögen. In dieser Validierung messen Precision, Recall und F1 den Extraktor gegen die nachgeprüften Statuslabels.

## Extraktion

Ich habe den vorhandenen Regel-Extraktor auf den unveränderten Volltexten ausgeführt. Der Kandidatenpool baut wie im Projekt auf bis zu zehn früher dokumentierten Startelfen auf. Der Spieltag jedes historischen Eintrags liegt strikt vor dem PK-Datum. Die Regelversion blieb fest. Der historische Archivstand stimmt mit dem protokollierten Hash überein. Im aktuellen Extraktor unterscheiden sich gegenüber dem Archiv nur Beschreibung und Modulname. Auf allen 65 in diesem Vergleich erneut verarbeiteten PKs aus dem gespeicherten Verbesserungsversuch stimmen die rekonstruierten Meldungen einschließlich Belegen und Positionen mit dem gespeicherten Lauf überein. [Extraktor](../src/availability.py) · [Laufprotokoll](../runs/improvements/protocol.json) · [Historischer Quellstand](provenance/historical_sources.zip)

| Status | Referenzfälle | Meldungen | Treffer | Fehlalarme | Übersehen | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `out` | 183 | 3 | 3 | 0 | 180 | 100,00 % | 1,64 % | 3,23 % |
| `doubtful` | 67 | 0 | 0 | 0 | 67 | — | 0,00 % | 0,00 % |
| `return` | 91 | 1 | 0 | 1 | 91 | 0,00 % | 0,00 % | 0,00 % |
| `start_promise` | 15 | 0 | 0 | 0 | 15 | — | 0,00 % | 0,00 % |
| **Gesamt (Micro)** | **356** | **4** | **3** | **1** | **353** | **75,00 %** | **0,84 %** | **1,67 %** |

Precision ist der Anteil richtiger Meldungen. Bei null Meldungen bleibt sie undefiniert. Recall ist der Anteil gefundener Referenzfälle. F1 kombiniert beide über `2 × Treffer / (Referenzfälle + Meldungen)`. Die 100 % Precision für `out` beruhen auf drei Meldungen und erlauben kaum eine Aussage über die Fehlalarmrate auf neuen Daten.

**Wo die 183 Ausfälle verloren gehen**

| Stufe | Anzahl |
|---|---:|
| Spieler liegt außerhalb des historischen Kandidatenpools | 87 |
| Spieler liegt im Pool, aber der Namensabgleich findet ihn im Transkript nicht | 56 |
| Spieler liegt im Pool und der Name wird gefunden, aber die Ausfallregel liefert keinen Treffer | 37 |
| Ausfall richtig erkannt | 3 |

Auch unter den 96 Ausfällen mit Spieler im Kandidatenpool erkennt die Regel nur drei (**3,13 % Recall**). Die Kandidatenabdeckung erklärt somit einen Teil der verpassten Fälle. Auch nach erfolgreichem Namensabgleich bleiben 37 Ausfälle unerkannt. Der einzelne Fehlalarm zeigt ein anderes Zuordnungsproblem. Bei `27/4634443` meldete die Regel `return` für Nicolas Jackson. Im Beleg geht es bei Jackson um eine Sperre. Zurück im Training sind Jamal Musiala und Alphonso Davies. Alle vier Systembelege sind wörtlich im Transkript vorhanden.

| Verein | Verarbeitete PKs | Ausfälle laut Referenz | Erkannte Ausfälle | Recall für `out` |
|---|---:|---:|---:|---:|
| Borussia Dortmund | 30 | 43 | 1 | 2,33 % |
| FC Bayern München | 31 | 27 | 0 | 0,00 % |
| VfB Stuttgart | 33 | 113 | 2 | 1,77 % |

Unter Einbezug der vier einseitig annotierten PKs steigt die Zahl verarbeiteter Konferenzen auf 98. Es bleiben drei Treffer bei 183 Ausfällen und vier Meldungen bei 358 Referenzfällen insgesamt. Werden die zwei PKs ohne Historie im 96er-Bestand als Enthaltungen mitgezählt, sinkt der Ausfall-Recall auf **3 von 186 (1,61 %)**. In den fünf PKs, die der frühere 24er-Annotationsplan der Prüfung zuordnete, erkannte die Regel keinen der insgesamt zehn Referenzfälle, darunter fünf Ausfälle. Der Teilbestand ist klein und seine Spiele wurden schon in anderen Vorhersageanalysen verwendet. [Frühere Stichprobe](../runs/main/annotation_sample.csv) · [Forschungsplan](RESEARCH_PLAN.md)

## Effekt auf die Startelf

Für **79 Partien aus 77 Spielen** liegen für dieselben Vereine und Partien sowohl eine dokumentierte Startelf als auch gespeicherte chronologische B-Ränge vor. Von den 94 PKs des Hauptvergleichs haben 14 frühe Dortmunder Partien keinen gespeicherten B-Rang. Für die gemeinsame Final-PK `27/2026-05-22` fehlt die tatsächliche Startelf. Die Vorhersagemodelle wurden für diese Auswertung nicht neu trainiert. Für jede Partie habe ich dieselben B-Scores und Kandidaten verwendet. Die vorhandene Rangregel zieht bei `out` zwei Punkte vom B-Score ab und wählt danach elf Spieler. Einmal erhält sie die Ausfälle des Extraktors, einmal die im Transkript geprüften Ausfälle. Die tatsächliche Startelf wird ausschließlich zum Zählen der Treffer verwendet. [Rangregel](../src/improvements.py#L33) · [B-Ränge Entwicklung](../runs/main/dev_predictions.csv) · [B-Ränge Finalblock](../runs/main/final_predictions.csv) · [Tatsächliche Aufstellungen](../data/raw/pk_startelf_datensatz.csv)

| Variante | Richtige Starter gesamt | Mittel pro Partie | Delta zur Historie | 95%-Bootstrap-Intervall für Delta | Partien besser / gleich / schlechter |
|---|---:|---:|---:|---:|---:|
| B · Nur Aufstellungshistorie | 631 | 7,987 | — | — | — |
| B · Automatisch erkannte Ausfälle | 631 | 7,987 | 0,000 | 0,000 bis 0,000 | 0 / 79 / 0 |
| B · Geprüfte Ausfälle | 644 | 8,152 | +0,165 | +0,078 bis +0,260 | 12 / 67 / 0 |

Das Intervall beruht auf 5.000 gepaarten Ziehungen ganzer Spiele mit Zurücklegen und Seed 61. Bei mehreren Perspektiven eines Spiels bleiben beide zusammen. Das Nullintervall für die automatische Variante entsteht, weil keine der 79 beobachteten Partien ihre Trefferzahl ändert. Es beschreibt nur diese Stichprobe. Die geprüften Ausfälle führen zu 25 geänderten Startelfen. 12 verbessern sich, 13 behalten ihre Trefferzahl. Die Ergebnisse reichen weder im Mittel noch im oberen Intervallende an die im Projekt vorab genannte Schwelle von **+0,5 richtigen Startern pro Partie** heran. [Ursprüngliches Relevanzkriterium](RESEARCH_PLAN.md#L7)

| Verein | Partien | Treffer nur Historie | Treffer mit geprüftem `out` | Zusätzliche Treffer pro Partie |
|---|---:|---:|---:|---:|
| Borussia Dortmund | 16 | 113 | 115 | +0,125 |
| FC Bayern München | 30 | 232 | 237 | +0,167 |
| VfB Stuttgart | 33 | 286 | 292 | +0,182 |

Im späteren Bayern-Block 2025/26 liegen 16 vergleichbare Partien vor. Dort liefern Historie und automatische Ausfälle jeweils 117 richtige Starter, die geprüften Ausfälle 120. Der Block wurde bereits im ursprünglichen Projekt ausgewertet. Das Resultat ist ein historischer Vergleich und kein neuer prospektiver Test. Vereine und Zeiträume überlappen nur teilweise.

Der automatische Treffer bei Undav gegen Bochum (`79/4373474`) änderte die vorhergesagte Elf. Fabian Rieder rückte nach, beide Spieler fehlten in der tatsächlichen Startelf. Die Trefferzahl blieb 9 von 11. Die geprüften Ausfälle hatten bei anderen Partien einen messbaren Effekt. Die historische Rangfolge von Bayern gegen Leipzig (`27/4634282`) enthielt zwei bestätigte Ausfälle. Mit den geprüften Ausfällen steigt die Zahl richtiger Starter dort von acht auf zehn. [Beispiel aus dem früheren Lauf](../runs/improvements/games.csv#L102)

## Was die Validierung zeigt

In den geprüften PKs enthält der Text verwertbare Ausfallinformationen. Die aktuelle Regel nutzt sie selten. Die Auswertung trennt drei Ursachen für verpasste Ausfälle. Ein Spieler kann im historischen Pool fehlen, der Name kann beim Abgleich fehlen oder eine erkannte Nennung kann ohne passende Statusmeldung bleiben. Die nachgeprüfte Variante misst den Nutzen besserer Ausfallerkennung **für diese feste Rangregel auf diesen Daten**. Für eine allgemeine Aussage über zukünftige Spiele braucht es einen vorab eingefrorenen Extraktor und aktuelle, bisher ungenutzte PKs mit vollständig geprüfter Referenz.

## Prüfungen und Reproduzierbarkeit

- Nach Fertigstellung des Berichts liefen alle sieben Projekttests und alle sechs zusätzlichen Kontrollen zu Referenz, Kennzahlen, historischen Vergleichswerten, Startelfen und Dateiintegrität erfolgreich durch. Eine erneute Berechnung ergab dieselben Werte, Intervalle und Einzelresultate für alle 79 Partien.
- Die Excel-Datei wurde ausschließlich gelesen. Alle 100 Volltexte stimmen bytegenau mit den zugeordneten Textfeldern der Rohdatei überein. Alle 3.033 eigenen und Vergleichsbelege wurden als wörtliche Textausschnitte gefunden.
- Alle Kandidaten kommen aus Partien vor dem jeweiligen PK-Datum. Jede berechnete Startelf enthält elf unterschiedliche Spieler aus demselben Kandidatenpool. Die nachgerechnete Aufstellungshistorie stimmt mit den gespeicherten B-Rängen überein. In allen 63 Partien des Startelfvergleichs, die auch im früheren Verbesserungsversuch enthalten sind, stimmen zudem die Trefferzahlen der automatischen Variante mit dem gespeicherten Lauf überein.
- Für die Referenz werden aus den Spalten N und O die vier Statuslabels mit `Nächstes Spiel ja`, `eigen` und `trainer` übernommen und je `(Konferenz-ID, Spieler-ID, Status)` zusammengeführt. Die folgende Tabelle enthält alle verworfenen oder offen gebliebenen Vorschläge. Offen gebliebene Kandidaten sind für die zugehörigen Tripel aus der Bewertung entfernt. Die vier einseitigen PKs sind `16/3913667`, `16/4243692`, `27/4547634` und `27/4715137`.

| Eingabe | SHA-256 |
|---|---|
| `Golddataset/Golddataset.xlsx` | `389b058b00e5bd00dfdc1de69ffda0d0b28f5185b14ea6e15c055aa8d4a344e8` |
| `src/availability.py` | `d12b67f091b59d09872017ab004b23e0e7da198633e2017c7899d51a9d56a313` |
| `data/raw/pk_startelf_datensatz.csv` | `e861d69de86d44956722cf6a7e9b6aba0fd629150448e8080885704b5eeb0158` |

<details>
<summary>Entscheidungen für verworfene oder offene Statusvorschläge</summary>

| Konferenz-ID | Spieler | Statusvorschlag | Entscheidung | Begründung |
|---|---|---|---|---|
| `16/3913699` | Mats Hummels | `doubtful` | Verworfen | Trainer erwartet die Verfügbarkeit; der Beleg beschreibt vor allem den Verlauf seit dem letzten Spiel. |
| `16/3839231` | Thomas Meunier | `out` | Offen | „Tom“ kann aus dem gesprochenen Wortlaut nicht sicher einer der beiden Identitäten zugeordnet werden. |
| `16/3839231` | Tom Rothe | `out` | Offen | „Tom“ kann aus dem gesprochenen Wortlaut nicht sicher einer der beiden Identitäten zugeordnet werden. |
| `16/3839254` | Soumaïla Coulibaly | `return` | Verworfen | Schon seit Wochen bei der U23. Kein aktueller Wiedereinstieg für dieses Spiel. |
| `16/4194152` | Mats Hummels | `doubtful` | Verworfen | Positiver Befund und Routinecheck. Kein ausdrücklich offener Einsatz. |
| `16/4194152` | Thomas Meunier | `return` | Verworfen | Schon seit Wochen wieder im Mannschaftstraining. Kein aktueller neuer Wiedereinstieg. |
| `16/4096100` | Mateu Morey | `return` | Verworfen | Vergangene Kadernominierungen. Kein neuer Wiedereinstieg für diese Partie. |
| `27/4445064` | Sacha Boey | `out` | Verworfen | Passage handelt von Alex Pavlović. Sacha Boey wird darin nicht eindeutig genannt. |
| `27/4634282` | Alphonso Davies | `return` | Verworfen | Gute Trainingswoche ohne konkrete Rückkehraussage. |
| `27/4634443` | Aleksandar Pavlovic | `return` | Offen | Im Transkript steht „Pavard“. Gemeinte Spieleridentität bleibt offen. |
| `27/2026-05-22` | Jonas Urbig | `start_promise` | Offen | Frage nennt „Jonas Omlin“, der Trainer spricht nur von „Jonas“. Widersprüchliche Identität im Transkript. |
| `79/4095998` | Laurin Ulrich | `out` | Verworfen | Erste Ballübungen mit der Mannschaft belegen hier den Wiedereinstieg; der Trainer bestätigt keinen Ausfall. |
| `79/4096047` | Josha Vagnoman | `out` | Verworfen | Nur wahrscheinlich zu früh. Der Einsatz bleibt offen. |
| `79/4096047` | Serhou Guirassy | `doubtful` | Verworfen | Die anschließende Aussage zum mehrwöchigen Ausfall klärt die vorherige widersprüchliche Passage. |
| `79/4096047` | Serhou Guirassy | `return` | Verworfen | Die isolierte Teiltrainingsaussage widerspricht dem konkreten Verletzungsbericht. Der Rückkehrbezug ist nicht belastbar. |
| `79/4194150` | Dan-Axel Zagadou | `return` | Verworfen | Schon im vorherigen Spiel dabei; es folgt eine Bestätigung der Verfügbarkeit. |
| `79/4194150` | Josha Vagnoman | `out` | Verworfen | Wiedereinstieg angekündigt. Kein bestätigter Ausfall. |
| `79/4096055` | Dan-Axel Zagadou | `return` | Verworfen | Der Trainer bestätigt die Verfügbarkeit. Die Aussage beschreibt keinen neuen Wiedereinstieg. |
| `79/4096091` | Luca Raimund | `out` | Verworfen | Teiltraining mit Maske. Kein eindeutiger Ausfall aus dieser Passage ableitbar. |
| `79/4096169` | Anthony Rouault | `doubtful` | Verworfen | Der Trainer erklärt die Maskenpflicht für den Fall eines Einsatzes. Die Antwort macht keine neue Aussage zur Einsatzchance. |
| `79/4096217` | Pascal Stenzel | `doubtful` | Verworfen | Training mit Schiene klappt, Trainer rechnet mit Verfügbarkeit. Kein offener Beschluss. |
| `79/4096246` | Nikolas Nartey | `out` | Offen | Kurzzeitiger Aufenthalt in der Heimat. Ausfall für dieses Spiel bleibt unbestätigt. |
| `79/4373402` | Luca Jaquez | `out` | Offen | „Luca“ im fehlerhaften Transkript ergibt keine eindeutige Spieleridentität. |
| `79/4373402` | Nick Woltemade | `doubtful` | Verworfen | Beschrieben werden ein vergangener Ausfall und das aktuelle Teiltraining. Der Trainer nennt keinen offenen Einsatz. |
| `79/4373437` | Justin Diehl | `doubtful` | Verworfen | Der Rückkehrzeitraum bezieht sich allgemein auf die Länderspielpause und nicht konkret auf Leverkusen. |
| `79/4373437` | Leonidas Stergiou | `doubtful` | Verworfen | Der Rückkehrzeitraum bezieht sich allgemein auf die Länderspielpause und nicht konkret auf Leverkusen. |
| `79/4373455` | Jeff Chabot | `return` | Verworfen | Vorsicht und Belastungssteuerung nach bereits erfolgtem Einsatz. Kein aktueller Wiedereinstieg belegt. |
| `79/4373474` | Anrie Chase | `out` | Verworfen | Trainer rechnet eher nicht mit ihm. Kein endgültig bestätigter Ausfall. |
| `79/4373529` | Ameen Al-Dakhil | `doubtful` | Verworfen | Trainer legt den Einsatz in der U21 für dieses Wochenende fest und erläutert den Verzicht auf Profiminuten. |
| `79/4373582` | Ramon Hendriks | `doubtful` | Verworfen | In derselben PK bestätigt der Trainer später den Einsatz ausdrücklich. |
| `79/4373591` | Ramon Hendriks | `doubtful` | Verworfen | Taktische Auswahl. Der Trainer nennt keine Unsicherheit über die Einsatzfähigkeit. |
| `79/4373743` | Jeff Chabot | `return` | Verworfen | Verfügbarkeit nach dosiertem Training bestätigt. Keine Rückkehr aus einer Ausfallphase genannt. |
| `79/4373743` | Luca Jaquez | `return` | Verworfen | Verfügbarkeit nach dosiertem Training bestätigt. Keine Rückkehr aus einer Ausfallphase genannt. |
| `79/4373764` | Ameen Al-Dakhil | `return` | Verworfen | Wiedereinstieg war bereits im früheren Spiel. Der Trainer bewertet jetzt die Belastbarkeit. |
| `79/4373870` | Dan-Axel Zagadou | `out` | Verworfen | Trainer schließt einen Einsatz in dieser Saison ausdrücklich nicht aus. Er bestätigt für Augsburg keinen definitiven Ausfall. |
| `79/4373870` | Justin Diehl | `out` | Offen | U21-Einsatz am Freitag ist klar. Ausschluss für das Sonntagsspiel bleibt offen. |
| `79/4373870` | Luca Raimund | `out` | Offen | Erstes Individualtraining wird bestätigt. Der Einsatz im nächsten Spiel bleibt offen. |
| `79/4373870` | Nikolas Nartey | `out` | Offen | U21-Einsatz am Freitag ist klar. Ausschluss für das Sonntagsspiel bleibt offen. |
| `79/4373887` | Anrie Chase | `out` | Verworfen | Antwort auf eine ausdrückliche Frage zum U21-Spiel. Anderes Spiel. |
| `79/4373887` | Enzo Millot | `return` | Verworfen | Rückblick auf die Rückkehr im vergangenen Spiel. Thema ist jetzt der Sommer. |

</details>
