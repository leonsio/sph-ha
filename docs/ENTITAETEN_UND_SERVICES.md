# Entitäten, Sensoren und Services

Diese Seite beschreibt die von SPH-HA bereitgestellten Home-Assistant-Entitäten und die integrationsspezifischen Services. Die allgemeine Projektbeschreibung befindet sich in der [README](../README.md).

## Namensschema

Für jeden Integrationseintrag wird aus **Name des Kindes** und **Kürzel des Kindes** ein Suffix gebildet. Aus `Maxim` und `Mk` wird beispielsweise `maxim_mk`.

Die folgenden Namen zeigen die standardmäßig von der Integration verwendeten Entity-IDs. Home Assistant kann Entity-IDs bei Namenskonflikten abweichend vergeben; außerdem können sie vom Benutzer nachträglich umbenannt werden.

In den Beispielen steht `NAME_KUERZEL` für dieses normalisierte Suffix.

## Schul-Profile in Payloads

Das pro Kind ausgewählte Schul-Profil wird serverseitig auf die veröffentlichten Modul-Payloads angewandt. Profilierte Daten enthalten zusätzlich das Metadatum:

```yaml
school_profile: kfg
```

Ohne spezielles Profil lautet der Wert `none`.

Schul-Profile können Werte wie Lehrer-, Fach- oder Vertretungsbezeichnungen anpassen, ohne die grundlegende Sensor- und JSON-Struktur zu verändern. Die zugehörigen JSON-Sensoren verwenden dieselben transformierten Payloads wie die strukturierten Sensoren.

## Sensoren

### Stundenplan

#### `sensor.stundenplan_NAME_KUERZEL`

Strukturierter persönlicher Stundenplan.

**Zustand**

- `verfügbar`, wenn Stundenplandaten vorhanden sind
- `unbekannt`, solange noch keine verwendbaren Daten vorliegen

**Wichtige Attribute**

| Attribut | Inhalt |
|---|---|
| `kind` | Name des Kindes |
| `kind_kürzel` | Kürzel des Kindes |
| `klasse` | vom SPH erkannte Klasse |
| `school_profile` | aktives Schul-Profil, z. B. `none` oder `kfg` |
| `wochenkennung` | aktuelle A-/B-Wochenkennung |
| `wochenbeginn` | Referenzdatum der vom SPH gelieferten Woche |
| `eigener_grundplan` | persönlicher Grundstundenplan ohne Maskierung aktueller freier Tage; liefert das SPH keinen persönlichen Plan, aus den Kursen in Mein Unterricht abgeleitet; wird nicht als Profilquelle verwendet und nicht durch das Schul-Profil transformiert |
| `eigener_plan` | persönlicher Stundenplan unter Berücksichtigung erkannter freier Tage; Profilanpassungen werden hier angewandt |
| `tage` | vollständiger SPH-Stundenplan, wenn in den Optionen die vollständige Stundenplan-Ausgabe aktiviert ist; dann ebenfalls profiliert, sonst leere Tageslisten |
| `freie_tage` | erkannte schulfreie Datumswerte |
| `freie_tage_kalender` | verwendete Kalenderquelle für schulfreie Tage |

Unterrichtseinträge enthalten unter anderem Wochentag, Fach/Kürzel, aufgelösten Fachnamen, Lehrkraft, Raum, Beginn, Ende, Stundenindex, Dauer und gegebenenfalls A-/B-Kennzeichnungen. Bei Co-Teaching enthält `teacher` alle Lehrkräfte durch Komma getrennt.

#### `sensor.stundenplan_NAME_KUERZEL_json`

Enthält denselben logischen Stundenplan als kompaktes JSON für ESPHome, Displays und andere externe Verbraucher.

Attribute:

- `json` – kompletter Payload als JSON-String
- `format` – `application/json`
- `bytes` – Größe des JSON-Strings in Bytes

---

### Schulkalender

#### `sensor.schulkalender_NAME_KUERZEL`

Strukturierte Übersicht der aus dem SPH-Schulkalender übernommenen Termine.

**Zustand**

Anzahl der aktuell berücksichtigten Termine.

**Wichtige Attribute**

| Attribut | Inhalt |
|---|---|
| `kind`, `kind_kürzel`, `klasse` | Zuordnung zum Kind |
| `school_profile` | aktives Schul-Profil |
| `kalenderarten` | aktuell ausgewählte Kalenderarten |
| `termine` | Vorschau der Termine ab Beginn der laufenden Woche, begrenzt auf 50 Einträge |
| `termine_gesamt` | Gesamtzahl der berücksichtigten Termine |
| `termine_weitere` | Zahl der Termine außerhalb der Vorschau |
| `arten` | Anzahl der Termine je Kalenderart |
| `verantwortliche` | Anzahl der Termine je Verantwortlichem |

Ein Termin enthält unter anderem Start, Ende, Ganztagskennzeichnung, Titel, Art, Verantwortlichen, Ort und UID.

#### `sensor.schulkalender_NAME_KUERZEL_json`

Vollständige konfigurierte Schulkalenderdaten als kompaktes JSON. Anders als die Vorschau des normalen Sensors ist die JSON-Ausgabe nicht auf 50 Termine begrenzt.

Attribute: `json`, `format`, `bytes`.

---

### Mein Unterricht

#### `sensor.mein_unterricht_NAME_KUERZEL`

Hausaufgaben und Aufgaben aus **Mein Unterricht**, ergänzt um lokal angelegte Einträge.

**Zustand**

Anzahl der aktuell vorhandenen Aufgaben.

**Wichtige Attribute**

| Attribut | Inhalt |
|---|---|
| `school_profile` | aktives Schul-Profil |
| `aufgaben` | vollständige Aufgabenliste |
| `anzahl` | Gesamtzahl der Aufgaben |
| `unerledigt` | Zahl der offenen Aufgaben |
| `erledigt` | Zahl der erledigten Aufgaben |
| `faecher` | zusammengefasste Fachübersicht |
| `faecher_gesamt` | Anzahl unterschiedlicher Fächer |
| `faecher_offen` | Anzahl der Fächer mit offenen Aufgaben |

Kursbezeichnungen werden für die Fachübersicht normalisiert; der ursprüngliche Kurs bleibt in den jeweiligen Aufgabendaten erhalten. Aus SPH geladene Aufgaben enthalten zusätzlich `kurs_lehrer` mit den Kürzeln aller Kurslehrkräfte.

#### `sensor.mein_unterricht_NAME_KUERZEL_json`

Derselbe logische Inhalt als kompaktes JSON.

Attribute: `json`, `format`, `bytes`.

---

### Lerngruppen

#### `sensor.lerngruppen_NAME_KUERZEL`

Leistungskontrollen aus den SPH-Lerngruppen sowie lokal ergänzte Termine.

**Zustand**

Anzahl der vorhandenen Leistungskontrollen.

**Wichtige Attribute**

- `kind`
- `kind_kürzel`
- `school_profile`
- `anzahl`
- `leistungskontrollen`

Leistungskontrollen können unter anderem Datum, Art, Fach/Kurs, Dauer, Schulstunden, Lehrkraft, Quelle und – soweit aus dem Stundenplan ableitbar – konkrete Start-/Endzeiten enthalten.

#### `sensor.lerngruppen_NAME_KUERZEL_json`

Lerngruppendaten als kompaktes JSON.

Attribute: `json`, `format`, `bytes`.

---

### Vertretungsplan

#### `sensor.vertretungsplan_NAME_KUERZEL`

Strukturierter interner SPH-Vertretungsplan.

**Zustand**

Gesamtzahl der Einträge in den aktuell veröffentlichten Plantagen.

**Wichtige Attribute**

| Attribut | Inhalt |
|---|---|
| `school_profile` | aktives Schul-Profil |
| `tage` | veröffentlichte Plantage mit Einträgen und Hinweisen |
| `heute` | Einträge für heute |
| `morgen` | Einträge für morgen |
| `anzahl_heute`, `anzahl_morgen` | Anzahl der Einträge |
| `entfaelle_heute`, `entfaelle_morgen` | Zahl erkannter Entfälle |
| `hinweise` | zusammengefasste Hinweise der veröffentlichten Tage (ohne die Liste „Betroffene Lehrende“), weiterhin als Liste von Texten |
| `hinweise_details` | zusätzliche Liste mit `betreff` und `nachricht` je Hinweis, sowohl im Sensor (zusammengefasst) als auch unter `tage[]`; ohne Betreff ist `betreff` leer |
| `aktualisiert` | vom SPH gelieferter Aktualisierungsstand |
| `wird_aktualisiert` | Kennzeichnung eines laufenden Portalupdates |
| `geplante_tage` | Datumswerte der veröffentlichten Plantage |

Ein Vertretungseintrag kann unter anderem Datum, Stunde/Stundenbereich, Klasse, Fach, ursprüngliches Fach, Vertretungslehrkraft, Raum, Vertretungsart, Hinweis und Entfallkennzeichnung enthalten. Zusätzlich wird ein aufgelöster Fachname bereitgestellt. Das aktive Schul-Profil kann insbesondere Lehrer-, Fach- und `art_lang`-Werte schulspezifisch aufbereiten.

#### `sensor.vertretungsplan_NAME_KUERZEL_json`

Derselbe Vertretungsplan als kompaktes JSON.

Attribute: `json`, `format`, `bytes`.

### Nachrichten

#### `sensor.nachrichten_ungelesen_NAME_KUERZEL`

Anzahl ungelesener Unterhaltungen im Posteingang des Schulportals. Ausgeblendete Unterhaltungen werden nicht berücksichtigt.

**Attribute**

| Attribut | Inhalt |
|---|---|
| `kind`, `kind_kürzel` | Kind des Integrationseintrags |
| `nachrichten_gesamt` | Anzahl aller Unterhaltungen im Posteingang |
| `abgerufen` | Zeitpunkt des letzten erfolgreichen Abrufs |
| `portal_url` | Link zum Posteingang im Schulportal |

Betreff und Absender sind bewusst keine Attribute, damit sie nicht in der Recorder-Datenbank gespeichert werden. Für dieses Modul gibt es deshalb auch keinen JSON-Sensor; die Karte lädt die Liste über den WebSocket-Befehl `sph/nachrichten`.

Das Modul ist standardmäßig deaktiviert. Bis zum ersten Abruf nach dem Start von Home Assistant ist der Zustand `unknown`.

## Event-Entitäten

### `event.neue_nachricht_NAME_KUERZEL`

Löst den Eventtyp `neue_nachricht` aus, wenn bei einem Abruf mindestens eine Unterhaltung im Posteingang neu ungelesen ist. Das ist der Fall bei einer neuen Unterhaltung oder einer neuen Antwort in einer bereits gelesenen Unterhaltung oder einem erhöhten Zeitstempel einer ungelesenen Unterhaltung. Je Abruf wird höchstens ein Event ausgelöst; es fasst alle neuen Unterhaltungen zusammen. (Mehrere Events im selben Moment würde Home Assistant zu einer einzigen Zustandsänderung zusammenfassen.)

Beim ersten Abruf nach dem Einrichten oder Aktivieren des Moduls werden keine Events ausgelöst; bereits vorhandene ungelesene Nachrichten gelten als bekannt. Der Stand wird dauerhaft gespeichert, sodass ein Neustart keine doppelten Events erzeugt.

**Event-Attribute**

| Attribut | Inhalt |
|---|---|
| `anzahl` | Anzahl neuer Unterhaltungen in diesem Abruf |
| `absender`, `betreff`, `datum` | neueste der neuen Unterhaltungen |
| `nachrichten` | alle neuen Unterhaltungen (`absender`, `betreff`, `datum`), neueste zuerst |
| `kind`, `kind_kürzel`, `entry_id` | Kind des Integrationseintrags |
| `portal_url` | Link zum Posteingang im Schulportal |

`absender`, `betreff` und `nachrichten` werden nicht in der Recorder-Datenbank gespeichert.

### Bus-Event `sph_neue_nachricht`

Wird je neuer Unterhaltung einmal auf dem Home-Assistant-Eventbus ausgelöst, mit den Daten `datum`, `kind`, `kind_kürzel`, `entry_id` und `portal_url`. Es eignet sich für eine Benachrichtigung je Nachricht (Trigger `event`). Home Assistant speichert Bus-Events in der Recorder-Datenbank; bei Bedarf lässt sich das über `recorder: exclude: event_types` verhindern.

Beispiel-Automation:

```yaml
triggers:
  - trigger: state
    entity_id: event.neue_nachricht_maxim_mk
    not_from: unavailable
actions:
  - action: notify.mobile_app_handy
    data:
      title: >-
        Schulportal: {{ trigger.to_state.attributes.anzahl }} neue Nachricht(en)
      message: >-
        {{ trigger.to_state.attributes.absender }}: {{ trigger.to_state.attributes.betreff }}
      data:
        url: "{{ trigger.to_state.attributes.portal_url }}"
```

## Binärsensoren für Entfälle

### `binary_sensor.erste_stunde_entfaellt_heute_NAME_KUERZEL`

Prüft, ob die in den Integrationsoptionen konfigurierte **Bezugsstunde** heute vollständig als Entfall gemeldet ist.

### `binary_sensor.erste_stunde_entfaellt_morgen_NAME_KUERZEL`

Dieselbe Prüfung für morgen.

Die Bezeichnung enthält aus Kompatibilitätsgründen weiterhin `erste_stunde`, auch wenn als Bezugsstunde beispielsweise Stunde 2 oder 3 gewählt wurde.

**Zustände**

- `on` – die konfigurierte Bezugsstunde fällt aus
- `off` – ein Plan für den Tag liegt vor, aber die Bezugsstunde fällt nicht aus
- `unavailable` – für den betreffenden Tag liegt noch kein veröffentlichter Vertretungsplan vor oder das Modul ist deaktiviert

**Attribute**

- `bezugstag`
- `wochentag`
- `stunde`
- `plan_veröffentlicht`
- `betroffene_eintraege`

## Kalender-Entitäten

Welche Kalender sichtbar sind, hängt von der Option **Gemeinsamen SPH-Kalender verwenden** ab.

### Gemeinsamer Kalender

#### `calendar.sph_NAME_KUERZEL`

Wird verwendet, wenn der gemeinsame SPH-Kalender aktiviert ist. Er führt die aktivierten Quellen für Stundenplan, Schulkalender und Lerngruppen in einer Kalenderansicht zusammen.

Wenn der Schulkalender aktiv ist, können über den gemeinsamen Kalender auch lokale eigene Schulkalendertermine angelegt und wieder gelöscht werden.

### Getrennte Kalender

Wenn der gemeinsame SPH-Kalender deaktiviert ist, werden die jeweiligen Kalender getrennt bereitgestellt:

| Entity | Inhalt |
|---|---|
| `calendar.stundenplan_NAME_KUERZEL` | persönlicher Stundenplan als Kalender |
| `calendar.schulkalender_NAME_KUERZEL` | SPH-Schulkalender und lokale eigene Termine |
| `calendar.lerngruppen_NAME_KUERZEL` | Leistungskontrollen aus Lerngruppen |

Der Stundenplankalender erzeugt ein rollierendes Fenster von zwei Wochen Vergangenheit bis acht Wochen Zukunft. Er berücksichtigt A-/B-Wochen, schulfreie Tage und den internen SPH-Vertretungsplan. Vertretungen ändern vorhandene Unterrichtstermine, statt für dieselbe Stunde einen zusätzlichen unabhängigen Termin anzulegen. Das aktive Schul-Profil wird auch auf datumsbezogene Kalenderwerte angewandt.

### Bewegliche Ferientage

#### `calendar.bewegliche_ferientage_NAME_KUERZEL`

Wird angelegt, wenn ein Schulamtsbezirk konfiguriert ist. Der Kalender enthält die für das aktuelle hessische Schuljahr veröffentlichten beweglichen Ferientage des ausgewählten Bezirks.

Dieser Kalender bleibt unabhängig von der Einstellung für den gemeinsamen SPH-Kalender separat, da er zusätzlich als technische Quelle für schulfreie Tage des Stundenplans verwendet wird.

## Integrationsspezifische Services

SPH-HA registriert vier eigene Services im Domain-Namensraum `sph`.

### `sph.lerngruppen_termin_hinzufuegen`

Legt einen lokalen Leistungskontrolltermin an. Der Eintrag wird persistent gespeichert und mit den aus SPH geladenen Terminen zusammengeführt.

| Feld | Pflicht | Beschreibung |
|---|---:|---|
| `entity_id` | ja | zugehöriger Lerngruppen-Sensor |
| `datum` | ja | Datum der Leistungskontrolle |
| `art` | ja | z. B. `Arbeit` oder `Lernkontrolle` |
| `kurs` | ja | Fach/Kurs |
| `dauer_minuten` | nein | Dauer in Minuten, 1–1440 |
| `stunden` | nein | Schulstunden, z. B. `3,4` oder `3-4` |
| `lehrkraft` | nein | Lehrkraft |

Beispiel:

```yaml
action: sph.lerngruppen_termin_hinzufuegen
data:
  entity_id: sensor.lerngruppen_maxim_mk
  datum: "2026-09-30"
  art: Lernkontrolle
  kurs: Politik und Wirtschaft
  dauer_minuten: 30
  stunden: "3,4"
```

### `sph.lerngruppen_termin_loeschen`

Löscht ausschließlich einen lokal angelegten Leistungskontrolltermin. Aus SPH importierte Termine sind schreibgeschützt.

Pflichtfelder:

- `entity_id` – zugehöriger Lerngruppen-Sensor
- `id` – ID des lokal angelegten Termins

### `sph.meinunterricht_hausaufgabe_hinzufuegen`

Legt eine lokale Hausaufgabe an. Lokale Hausaufgaben bleiben unabhängig von SPH-Aktualisierungen gespeichert und werden sieben Tage nach dem eingetragenen Datum automatisch bereinigt.

| Feld | Pflicht | Beschreibung |
|---|---:|---|
| `entity_id` | ja | zugehöriger Mein-Unterricht-Sensor |
| `datum` | ja | Datum |
| `fach` | ja | Fach |
| `kurs` | nein | ursprüngliche/konkrete Kursbezeichnung |
| `thema` | nein | Thema |
| `aufgabe` | ja | Aufgabentext |
| `lehrer` | nein | Lehrkraft |
| `erledigt` | nein | Erledigt-Status, Standard `false` |

Beispiel:

```yaml
action: sph.meinunterricht_hausaufgabe_hinzufuegen
data:
  entity_id: sensor.mein_unterricht_maxim_mk
  datum: "2026-09-15"
  fach: Englisch
  thema: Unit 2
  aufgabe: Vokabeln lernen
  erledigt: false
```

### `sph.meinunterricht_hausaufgabe_loeschen`

Löscht ausschließlich eine lokal angelegte Hausaufgabe. Aus SPH importierte Aufgaben können nicht über diesen Service gelöscht werden.

Pflichtfelder:

- `entity_id` – zugehöriger Mein-Unterricht-Sensor
- `id` – ID der lokal angelegten Hausaufgabe

## JSON-Sensoren

Alle `*_json`-Sensoren sind vor allem für externe Verbraucher gedacht, die mit einem einzelnen JSON-String einfacher arbeiten können als mit verschachtelten Home-Assistant-Attributen.

Sie enthalten immer:

```text
json
format: application/json
bytes
```

Der logische Inhalt entspricht jeweils dem strukturierten Sensor des gleichen Moduls und enthält dieselben Schul-Profil-Transformationen.

## WebSocket-Befehle

### `sph/nachrichten`

Liefert die Unterhaltungen des Posteingangs aus dem letzten Abruf, ohne einen neuen Abruf beim Schulportal auszulösen. Parameter: `entity_id` des Nachrichtensensors (andere Entities werden abgelehnt). Der Befehl erfordert Leseberechtigung für die angegebene Entity.

Antwort: `nachrichten` (Liste mit `id`, `betreff`, `absender`, `datum`, `datum_text`, `datum_unix`, `ungelesen`; neueste zuerst), `ungelesen`, `abgerufen`, `aktiv`, `letzter_abruf_ok`, `portal_url`.

## Weitere technische Dokumentation

- [Architektur](ARCHITEKTUR.md)
- [Lovelace-Karten](lovelace/README.md)
- [Schul-Profile](SCHOOL_PROFILES.md)
- [Schul-Profile für Entwickler](SCHOOL_PROFILES_DEVELOPMENT.md)
- [Schulspezifische Profile](schools/README.md)
