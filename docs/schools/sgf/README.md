# Schul-Profil `sgf`

Das Profil **Stadtgymnasium Frankfurt** löst die Lehrerkürzel in die vollständigen Namen auf.

## Aktivierung

**Einstellungen → Geräte & Dienste → Schulportal Hessen → Konfigurieren → Schul-Profil → Stadtgymnasium Frankfurt**

Die Auswahl gilt pro Kind. Das Profil wird automatisch erkannt; eine zusätzliche Entity ist nicht erforderlich.

## Lehrerauflösung

Die 29 veröffentlichten Zuordnungen stammen aus dem [Kollegium der Schule](https://stadtgymnasium-frankfurt.de/kollegium/) (Schuljahr 2026/27). Sie sind als Standardverzeichnis in `profile.py` hinterlegt, werden nicht live von der Website abgerufen und funktionieren damit auch offline.

Die Auflösung erfolgt wie bei KFG und Viko über die gemeinsame Profil-API in Stundenplan, Vertretungsplan, Kalender, Mein Unterricht und Lerngruppen. Groß-/Kleinschreibung wird ignoriert, mehrere Kürzel werden einzeln aufgelöst. Nicht bekannte Kürzel bleiben unverändert.

### Optional: eigenes Kollegium

Mit `sensor.sgf_kollegium` und dem Attribut `lehrer` können Zuordnungen ergänzt oder aktualisiert werden. Gültige Einträge haben Vorrang gegenüber dem hinterlegten Verzeichnis.

Beispiel für einen Template-Sensor (die Beispielzuordnung entspricht dem veröffentlichten Verzeichnis):

```yaml
template:
  - sensor:
      - name: SGF Kollegium
        unique_id: sgf_kollegium
        state: "ok"
        attributes:
          lehrer: >
            {{ {"Bön": "Kevin Bönicke"} }}
```

Änderungen an dieser Entity lösen eine erneute Veröffentlichung der profilierten SPH-Daten aus.

Das Profil verändert keine Fachkürzel, Stundenplanquelle oder schulischen Sonderregeln.

## Entwickler

[Schul-Profile entwickeln](../../SCHOOL_PROFILES_DEVELOPMENT.md)
