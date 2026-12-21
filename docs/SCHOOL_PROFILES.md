# Schul-Profile

Schul-Profile bündeln Besonderheiten einer bestimmten Schule und werden **pro Kind** im jeweiligen Integrationseintrag ausgewählt.

## Zweck

SPH-HA bildet allgemeine Funktionen möglichst schulübergreifend im Core ab. Schul-Profile ergänzen ausschließlich schulspezifische Abweichungen, zum Beispiel:

- Lehrerkürzel in vollständige Namen auflösen
- schulspezifische Fachnamen verwenden
- besondere Vertretungscodes benennen
- Beschreibungen in Sensoren und Kalendern aufbereiten
- A/B-Wochen oder andere Darstellungsregeln in den SPH-Lovelace-Karten anpassen

Ein Profil kann sowohl serverseitige Daten als auch Darstellungsregeln beeinflussen. Dadurch stehen schulspezifisch aufbereitete Werte – soweit fachlich sinnvoll – in Sensoren, JSON-Ausgaben, Kalendern und Lovelace zur Verfügung.

## Dynamische Profile

Jede Schule besitzt einen eigenen Profilordner unter:

```text
custom_components/sph/school_profiles/<profil>/
```

Die Integration erkennt vorhandene Profilordner automatisch. Die jeweilige `profile.py` liefert Profil-ID, Anzeigename, Beschreibung, Frontend-Einstiegspunkt und die serverseitige Schul-Logik. Die Lovelace-spezifischen Dateien liegen ebenfalls im Profilordner unter `frontend/`.

Dadurch müssen neue Schulen nicht zusätzlich in einer zentralen Profilliste oder im Config-Flow eingetragen werden.

## Auswahl

Bei der Einrichtung eines Kindes gibt es den Parameter **Schul-Profil**. Die Auswahl kann später in den Optionen des jeweiligen Integrationseintrags geändert werden. Die Einträge der Auswahl werden aus den dynamisch gefundenen Profilen erzeugt.

Standard:

```text
Standard / kein Schulprofil
```

Vorhandene Profile:

| Profil | Schule |
|---|---|
| `kfg` | Kaiserin-Friedrich-Gymnasium Bad Homburg |
| `viko` | Viktoriaschule Darmstadt |
| `sgf` | Stadtgymnasium Frankfurt |

## Pro Kind

Das Profil gehört zum Config-Entry des Kindes. Mehrere Kinder in derselben Home-Assistant-Installation können daher unterschiedliche Profile verwenden.

## Stundenplan-Auswahl

Das Schul-Profil ändert **nicht**, welcher Stundenplan verwendet wird. Die Einstellung **Stundenplan-Ausgabe** bleibt maßgeblich.

Bei **„Nur eigener Plan“** werden Profilanpassungen auf `eigener_plan` angewandt. `tage` bleibt entsprechend der Konfiguration leer.

Bei **„Eigener Plan + vollständiger SPH-Stundenplan“** werden dieselben Profilanpassungen auf beide veröffentlichten Bereiche angewandt:

- `eigener_plan` – persönlicher Stundenplan des Kindes
- `tage` – vollständiger vom SPH gelieferter Stundenplan

`eigener_grundplan` wird nicht als alternative Profilquelle verwendet und nicht durch das Profil umgeschrieben.

Das ist wichtig, weil vollständige Schulpläne je nach Schule mehrere parallele Angebote enthalten können, die nicht alle für ein einzelnes Kind gelten.

## Sensoren und JSON

Die bestehende Struktur der Sensoren und JSON-Sensoren bleibt erhalten. Profile passen Werte an, ohne vorhandene Schlüssel und Verschachtelungen unnötig zu verändern.

Profilierte Payloads enthalten zusätzlich:

```yaml
school_profile: kfg
```

Die SPH-Lovelace-Karten erkennen das Profil dadurch automatisch.

## Kalender

Serverseitige Profilanpassungen werden auch in nativen Kalender-Entities berücksichtigt. Dadurch können beispielsweise aufgelöste Lehrernamen oder schulspezifische Fachnamen auch in Kalenderterminen erscheinen.

Datumsabhängige Änderungen wie eine konkrete Vertretung werden nur in Kontexten angewandt, in denen das konkrete Datum bekannt ist. Sie werden nicht dauerhaft in einen wiederverwendeten Wochenplan geschrieben.

## Lovelace

Wenn das Profil im Integrationseintrag ausgewählt ist, ist normalerweise kein zusätzlicher Kartenparameter erforderlich.

Beispiel:

```yaml
type: custom:sph-stundenplan-grid-card
entity: sensor.stundenplan_maxim_mk
```

Für Tests oder einen gezielten Karten-Override kann das Profil direkt angegeben werden:

```yaml
school-profile: kfg
```

Mit

```yaml
school-profile: false
```

kann die Profil-Darstellung einer einzelnen Karte deaktiviert werden, auch wenn der Sensor ein Profil meldet.

Das Frontend eines Profils wird dynamisch aus dessen eigenem Ordner geladen:

```text
custom_components/sph/school_profiles/<profil>/frontend/lovelace.js
```

## KFG

Das Profil `kfg` enthält die Besonderheiten des Kaiserin-Friedrich-Gymnasiums Bad Homburg. Dazu gehören insbesondere:

- KFG-spezifische Vertretungsbezeichnungen
- Auflösung von Lehrerkürzeln über das automatisch geladene Kollegium
- KFG-spezifische A/B-Wochen-Darstellung der Lovelace-Karten
- Grid-Wochenüberschrift
- Wechsel der Wochenansicht nach Ende der letzten Freitagsstunde

Das KFG-Profil lädt sein Lehrerverzeichnis automatisch von der Schulwebsite und speichert den letzten erfolgreichen Stand. Ein vorhandener `sensor.kfg_kollegium` kann als Rückfallquelle dienen, ist aber nicht erforderlich.

Weitere Details: [KFG-Profil](schools/kfg/README.md)

## Viko

Das Profil `viko` enthält die Besonderheiten der Viktoriaschule Darmstadt. Dazu gehören insbesondere:

- Auflösung von Lehrerkürzeln über die Viko-eigene Kollegiums-Entity
- Langformen der an der Schule verwendeten Fachkürzel
- Kennzeichnung der Klassenarbeiten und Lernkontrollen im Schulkalender als Kalenderart `Arbeiten`

`sensor.viko_kollegium` gehört ausschließlich zum Viko-Profil und ist keine allgemeine Voraussetzung für SPH-HA.

Weitere Details: [Viko-Profil](schools/viko/README.md)

## SGF

Das Profil `sgf` lädt die Lehrerkürzel des Stadtgymnasiums Frankfurt beim ersten Start aus der Schulwebsite und löst sie ohne zusätzliche Entity auf. Optional kann `sensor.sgf_kollegium` das Verzeichnis ergänzen oder aktualisieren.

Weitere Details: [SGF-Profil](schools/sgf/README.md)

## Eigene Profile entwickeln

Die vollständige Entwickler-API einschließlich Ordnerstruktur, Discovery, Metadaten und Frontend-Anbindung ist separat dokumentiert:

[Schul-Profile entwickeln](SCHOOL_PROFILES_DEVELOPMENT.md)
