# Schul-Profil `viko`

Das Profil `viko` enthält die Besonderheiten der **Viktoriaschule Darmstadt**.

## Aktivierung

Das Profil wird direkt beim Integrationseintrag des Kindes ausgewählt:

**Einstellungen → Geräte & Dienste → Schulportal Hessen → Konfigurieren → Schul-Profil → Viktoriaschule Darmstadt**

Intern wird gespeichert:

```text
school_profile: viko
```

Die Auswahl gilt nur für dieses Kind.

## Profilpaket

```text
custom_components/sph/school_profiles/viko/
├── __init__.py
├── profile.py
└── frontend/
    └── lovelace.js
```

Das Profil wird durch die allgemeine School-Profile-Discovery automatisch gefunden. Der Core enthält keine Viko-spezifische Registrierung.

## Datenebene

Das Profil wird serverseitig auf die veröffentlichten SPH-Daten angewandt. Unterstützt werden:

- Auflösung von Lehrerkürzeln über `sensor.viko_kollegium`
- Langformen der an der Schule verwendeten Fachkürzel
- Entfernen des Schuljahresmarkers `Sj` aus Kursnamen
- Kennzeichnung der Klassenarbeiten und Lernkontrollen im Schulkalender als Kalenderart `Arbeiten`
- dieselbe Lehrer- und Fachauflösung in Stundenplan, Vertretungsplan, Kalendern und Mein Unterricht

Die vorhandene Sensorstruktur bleibt erhalten.

## Fachkürzel

| SPH-Wert | Anzeige mit Viko-Profil |
|---|---|
| `Deu`, `Engl`, `Franz`, `Math` | Deutsch, Englisch, Französisch, Mathematik |
| `L2`, `Latein 2` | Latein |
| `Phys`, `PhysÜ` | Physik, Physik-Übung |
| `Chem`, `ChemieÜ` | Chemie, Chemie-Übung |
| `Gesch`, `Geo`, `Bio`, `Ku`, `PoWi` | Geschichte, Geographie, Biologie, Kunst, Politik und Wirtschaft |
| `evReli`, `kReli` | Evangelische Religion, Katholische Religion |
| `Kl 7-10`, `KL 6`, `KLS` | Klassenlehrerstunde |
| `S-OC`, `Musik Streichorch` | Orchester |
| `CHR6`, `CHR7` | Chor |
| `Daz` | DaZ |

Nicht aufgeführte Kürzel bleiben unverändert.

## Klassenarbeiten

Die Schule trägt Klassenarbeiten und Lernkontrollen ohne Kalenderart in den Schulkalender ein, betitelt als `<Kurs> Arbeit` bzw. `<Kurs> Lernkontrolle` (z. B. `Mathematik 08b Arbeit`). Das Profil setzt für solche Termine die Kalenderart `Arbeiten`, damit die Stundenplankarten sie an der betroffenen Stunde markieren. Termine mit vorhandener Art bleiben unverändert.

## Empfohlene Kalenderarten

Der Schulkalender enthält zusätzlich Wochentermine `A-Woche`/`B-Woche` (Art `Schulwochen`). Die Schulwoche erzeugt der Stundenplan-Kalender bereits selbst; mit der Integrationsoption **Kalenderarten** `-Schulwochen` erscheint sie nur einmal.

## `sensor.viko_kollegium`

Die Schule veröffentlicht keine Kürzelliste. Für die Auflösung von Lehrerkürzeln verwendet ausschließlich dieses Profil:

```text
sensor.viko_kollegium
```

Erwartetes Attribut:

```text
lehrer
```

Beispiel als Template-Sensor:

```yaml
template:
  - sensor:
      - name: Viko Kollegium
        unique_id: viko_kollegium
        state: "ok"
        attributes:
          lehrer: >
            {{ {
              "ABCD": "Anna Beispiel",
              "EFGH": "Erik Muster"
            } }}
```

Die vollständigen Namen der Lehrkräfte eigener Kurse zeigt das Schulportal in **Mein Unterricht** an der Lehrkraft-Schaltfläche an; weitere Namen stehen in der Kollegiumsliste auf der Schulwebsite.

Der Sensor ist **keine allgemeine Abhängigkeit von SPH-HA** und wird von keinem anderen Schul-Profil vorausgesetzt. Fehlt die Entity oder ein Kürzel, bleibt der vorhandene SPH-Wert unverändert. Ändert sich der Sensor, veröffentlicht SPH-HA die betroffenen Profil-Ausgaben erneut.

## Stundenplanquelle

Das Viko-Profil wählt keinen eigenen Stundenplan aus. Die Integrationseinstellung **Stundenplan-Ausgabe** bleibt maßgeblich.

Die Schule veröffentlicht im SPH nur den Gesamtplan der Klasse; der persönliche Plan ist leer. Den persönlichen Plan leitet in diesem Fall der Core aus den Kursen in **Mein Unterricht** ab (siehe README, Abschnitt Stundenplan). Das gilt für alle Schulen gleich und ist nicht Teil des Profils.

## Lovelace

Die Karten erkennen `school_profile: viko` automatisch über die zugehörigen Sensoren. `frontend/lovelace.js` verweist für die Lehrerauflösung in den Karten auf dieselbe Entity.

## Entwickler

Die vollständige API und Anleitung für eigene Schul-Profile befindet sich unter:

[Schul-Profile entwickeln](../../SCHOOL_PROFILES_DEVELOPMENT.md)
