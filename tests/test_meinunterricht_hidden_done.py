"""Regression tests for the current SPH "Aktuelle Einträge" markup.

In this layout the "erledigt" label is always present and only hidden while
the homework is open; the course rows also list technical accounts (school
number, VERW) next to the real teachers.
"""

from __future__ import annotations

import unittest

from bs4 import BeautifulSoup

from test_meinunterricht_parser import SphMeinUnterrichtClient

ROWS = """
<table><tbody>
<tr data-entry="45" data-book="4510" class="printable">
  <td><h3><a><span class="name">Deutsch 06x</span></a></h3>
    <span class="teacher">
      <div class="btn-group"><button title="Muster, Anna (MUST)">MUST</button></div>
      <div class="btn-group"><button title="Verwaltung, Zz (VERW)">VERW</button></div>
    </span></td>
  <td><b class="thema">Neutrales Thema</b> <small><span class="datum">11.12.2026</span></small>
    <div class="homework">
      <span class="label label-success title">Hausaufgabe</span>
      <span class="done label label-default hidden">erledigt</span>
      <span class="undone"><span class="label label-warning change">als "erledigt" markieren</span></span>
      <div class="markup text realHomework">Offene Testaufgabe</div>
    </div></td>
</tr>
<tr data-entry="46" data-book="4511" class="printable">
  <td><h3><a><span class="name">BEIS Englisch 06x Sj 26/27</span></a></h3>
    <span class="teacher">
      <div class="btn-group"><button title="1234, admin (1234)">1234</button></div>
      <div class="btn-group"><button title="Beispiel, Berta Clara (BEIS)">BEIS</button></div>
      <div class="btn-group"><button title="Verwaltung, Zz (VERW)">VERW</button></div>
    </span></td>
  <td><b class="thema">Unit 2</b> <small><span class="datum">10.12.2026</span></small>
    <div class="homework">
      <span class="label label-success title">Hausaufgabe</span>
      <span class="done label label-default">erledigt</span>
      <span class="undone hidden"><span class="label label-warning change">als "erledigt" markieren</span></span>
      <div class="markup text realHomework">Erledigte Testaufgabe</div>
    </div></td>
</tr>
</tbody></table>
"""


class HiddenDoneLabelTest(unittest.TestCase):
    def setUp(self):
        self.tbody = BeautifulSoup(ROWS, "html.parser").tbody

    def test_hidden_done_label_means_open(self):
        tasks = SphMeinUnterrichtClient._parse(self.tbody)
        by_id = {task["entry_id"]: task for task in tasks}
        self.assertFalse(by_id["45"]["erledigt"])
        self.assertTrue(by_id["46"]["erledigt"])

    def test_teacher_skips_technical_accounts(self):
        tasks = SphMeinUnterrichtClient._parse(self.tbody)
        by_id = {task["entry_id"]: task for task in tasks}
        self.assertEqual(by_id["45"]["lehrer"], "MUST")
        self.assertEqual(by_id["46"]["lehrer"], "BEIS")

    def test_subject_ignores_teacher_abbreviations(self):
        tasks = SphMeinUnterrichtClient._parse(self.tbody)
        by_id = {task["entry_id"]: task for task in tasks}
        self.assertEqual(by_id["46"]["kurs_lehrer"], ["BEIS"])

    def test_courses_with_teachers(self):
        courses = SphMeinUnterrichtClient._parse_courses(self.tbody)
        self.assertEqual(
            [(c["kurs"], [t["kuerzel"] for t in c["lehrer"]]) for c in courses],
            [("Deutsch 06x", ["MUST"]), ("BEIS Englisch 06x Sj 26/27", ["BEIS"])],
        )
        self.assertEqual(courses[1]["lehrer"][0]["nachname"], "Beispiel")
        self.assertEqual(courses[1]["lehrer"][0]["vorname"], "Berta Clara")


if __name__ == "__main__":
    unittest.main()
