"""Stadtgymnasium Frankfurt school profile."""

from ..base import SchoolProfile

# Public staff directory, school year 2026/27:
# https://stadtgymnasium-frankfurt.de/kollegium/
TEACHERS = {
    "Adm": "Lena Adelmann",
    "And": "Jakob Anders",
    "Bil": "Mazlum Bilgin",
    "Bön": "Kevin Bönicke",
    "Bra": "Dr. Christoph Bramann",
    "Brn": "Franziska Brauner",
    "Cey": "Semih Ceyhan",
    "Drt": "Herdan Dachroth",
    "Deg": "Julius Degünther",
    "Edt": "Sören Eidt",
    "Frm": "Benedikt Frerichmann",
    "Grz": "Imke Greitzke",
    "Hup": "Astrid Huppertz",
    "Ibr": "Alessandra Imbrogno",
    "Jdl": "Annabelle Judel",
    "Khl": "Felix Kohl",
    "Kon": "Lorena Konle",
    "Mau": "Lena Maurer",
    "Noh": "Leonie Noh",
    "Rhm": "Ronja Röhm",
    "Sre": "Lena Scheerer",
    "Sbt": "Leona Schubert",
    "Slz": "Torsten Schulz",
    "Skp": "Maxim Skupsch",
    "Sbr": "Jan Steckelbroeck",
    "Ta": "Bianca Taubenheim",
    "Vds": "Natascha Vonderschmitt",
    "Wnr": "Antje Wagner",
    "Wag": "Norman Wagner",
}


class SGFProfile(SchoolProfile):
    """Resolve the school's published teacher abbreviations."""

    id = "sgf"
    name = "Stadtgymnasium Frankfurt"
    description = "Schulprofil für das Stadtgymnasium Frankfurt."
    frontend_module = "lovelace.js"
    teacher_entity = "sensor.sgf_kollegium"
    teacher_attribute = "lehrer"
    description_teacher_labels = ("lehrer", "lehrkraft", "verantwortlich")

    def teacher_map(self, hass) -> dict:
        """Use the published directory with optional local overrides."""
        mapping = {key.casefold(): value for key, value in TEACHERS.items()}
        for key, value in super().teacher_map(hass).items():
            if isinstance(value, str) and value.strip():
                mapping[str(key).strip().casefold()] = value
        return mapping


PROFILE = SGFProfile()
