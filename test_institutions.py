"""Offline tests of institutional matching and extraction."""

import re
import unittest
from datetime import date
from urllib.parse import urlsplit

import institutions as providers


class InstitutionTests(unittest.TestCase):
    def setUp(self):
        self.rows = providers.catalog()

    def test_sources(self):
        self.assertEqual(len(self.rows), len({r["url"] for r in self.rows}))
        for r in self.rows:
            self.assertEqual(urlsplit(r["url"]).scheme, "https")
            self.assertIn(r["town"], providers.local.towns()[r["state"]])
            self.assertTrue(set(r["themes"]) <= set(providers.TYPES))
            for expression in [r["action"], *r["notices"].split("~")]:
                re.compile(expression)
            self.assertTrue(providers.extract(r, b"")["error"])
            self.assertTrue(
                providers.extract(r, b"<p>Unexpected redirect</p>")["error"]
            )

    def test_county_and_grade(self):
        nj = providers.nearby("North Brunswick", "NJ", 40)
        self.assertEqual(
            {r["kind"] for r in nj}, {"District", "Hospital", "Library", "University"}
        )
        self.assertTrue(any("Woodbridge" in r["provider"] for r in nj))
        self.assertFalse(any("Mercer" in r["provider"] for r in nj))
        hospital = next(r for r in nj if r["program"] == "Teen volunteers")
        self.assertEqual(
            providers.fit(hospital, 8, 13, "North Brunswick", "NJ"), "Plan ahead"
        )
        self.assertEqual(
            providers.fit(hospital, 10, 16, "North Brunswick", "NJ"),
            "Check requirements",
        )
        self.assertTrue(
            any(
                "Mercer" in r["provider"]
                for r in providers.nearby("Princeton", "NJ", 10)
            )
        )

    def test_dates_and_restricted_links(self):
        wood = next(r for r in self.rows if "Woodbridge" in r["provider"])
        html = b"<main>Admissions Process Application deadline: January 4, 2027</main>"
        result = providers.extract(wood, html)
        self.assertEqual(
            providers.check_status(wood, result, date(2027, 1, 5)),
            "Posted deadline passed",
        )
        self.assertIsNone(result["action"])
        scholars = next(r for r in self.rows if "Summer Scholars" in r["program"])
        html = b"""<main>Summer Scholars Program Dates
        <a href="/academies/application">Application Information</a>
        <a href="/scholars/application">Application Information</a></main>"""
        result = providers.extract(scholars, html)
        self.assertTrue(result["action"].endswith("/scholars/application"))
        self.assertFalse(result["notices"])
