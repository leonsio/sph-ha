# Schul-Profil `sgf`

Das Profil **Stadtgymnasium Frankfurt** löst Lehrerkürzel und schulspezifische Fachkürzel auf.

## Aktivierung

**Einstellungen → Geräte & Dienste → Schulportal Hessen → Konfigurieren → Schul-Profil → Stadtgymnasium Frankfurt**

Die Auswahl gilt pro Kind. Das Profil wird automatisch erkannt; eine zusätzliche Entity ist nicht erforderlich.

## Lehrerauflösung

Beim ersten Start eines Integrationseintrags mit diesem Profil ruft SPH-HA das [Kollegium der Schule](https://stadtgymnasium-frankfurt.de/kollegium/) über HTTPS ab. Aus den Namensfeldern werden die Lehrerkürzel und vollständigen Namen extrahiert. Lehrernamen sind nicht im Profil hinterlegt. Die Liste wird für alle Kinder dieser Schule im Arbeitsspeicher gemeinsam gehalten und beim nächsten Home-Assistant-Neustart erneut abgerufen.

Die Auflösung erfolgt wie bei KFG und Viko über die gemeinsame Profil-API in Stundenplan, Vertretungsplan, Kalender, Mein Unterricht und Lerngruppen. Groß-/Kleinschreibung wird ignoriert, mehrere Kürzel werden einzeln aufgelöst. Nicht bekannte Kürzel bleiben unverändert.

Der Abruf läuft außerhalb des Event-Loops und verwendet keine Schulportal-Anmeldedaten. Falls die Website nicht erreichbar ist oder keine Namensfelder enthält, läuft die Integration mit den ursprünglichen Kürzeln weiter. Bei der nächsten Einrichtung bzw. beim Neuladen eines Eintrags wird ein fehlgeschlagener Abruf erneut versucht. Ein erfolgreicher Abruf erfolgt nur einmal pro Home-Assistant-Laufzeit.

### Optional: eigenes Kollegium

Mit `sensor.sgf_kollegium` und dem Attribut `lehrer` können Zuordnungen ergänzt oder aktualisiert werden. Gültige Einträge haben Vorrang gegenüber den von der Website geladenen Namen.

Beispiel für einen Template-Sensor (fiktiver Name):

```yaml
template:
  - sensor:
      - name: SGF Kollegium
        unique_id: sgf_kollegium
        state: "ok"
        attributes:
          lehrer: >
            {{ {"ABC": "Anna Beispiel"} }}
```

Änderungen an dieser Entity lösen eine erneute Veröffentlichung der profilierten SPH-Daten aus.

## Fachkürzel

| SPH-Kürzel | Anzeige |
|---|---|
| `KL` | Klassenlehrer |
| `SPA` | Spanisch |
| `SPO` | Sport |
| `ETHI` | Ethik |
| `POWI` | Politik und Wirtschaft |
| `DAZ` | Deutsch als Zweitsprache |
| `GEO` | Geographie |
| `LRS` | Lese-Rechtschreibe-Schwäche |

Die Fachkürzel werden unabhängig von Groß- und Kleinschreibung aufgelöst. Nicht aufgeführte Kürzel, Stundenplanquelle und sonstige schulische Regeln bleiben unverändert.

## Entwickler

[Schul-Profile entwickeln](../../SCHOOL_PROFILES_DEVELOPMENT.md)
