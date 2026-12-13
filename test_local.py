"""Offline checks. The listings below are synthetic test fixtures."""

import json
import unittest
from datetime import UTC, date, datetime

import local


def page(obj):
    return (
        '<script type="application/ld+json">' + json.dumps(obj) + "</script>"
    ).encode()


class LocalTests(unittest.TestCase):
    def test_grade_age(self):
        self.assertIsNone(local.eligible("Grades 9–12", 8))
        self.assertIsNone(local.eligible("Ages 14–17", 9, 13))
        self.assertIsNone(local.eligible("Ages 16+", 10, 15))
        self.assertIsNone(local.eligible("Adults only", 9))
        self.assertIsNone(local.eligible("3rd-5th graders", 9))
        self.assertEqual(
            local.eligible("Grades 6–8, ages 11 to 14", 8, 13),
            "Grades 6–8 · Ages 11–14",
        )
        self.assertEqual(
            local.eligible("Teen orientation", 7), "Grade and age not confirmed"
        )

    def test_geography(self):
        towns = local.towns()
        self.assertEqual(towns["NJ"]["Princeton"][2], "Mercer")
        self.assertEqual(towns["TX"]["Austin"][2], "Travis")
        self.assertEqual(towns["NJ"]["North Brunswick"][2], "Middlesex")
        groups = [{"areas": ["Middlesex County"]}, {"areas": ["Mercer County"]}]
        self.assertEqual(local.matching_fairs(groups, "Mercer"), [groups[1]])

    def test_events(self):
        today = date(2027, 1, 1)
        now = datetime(2027, 1, 1, tzinfo=UTC)
        e = {
            "@type": "EducationEvent",
            "name": "Teen coding, grades 7-9",
            "url": "https://www.eventbrite.com/e/example-123",
            "location": {
                "geo": {"latitude": 40.45, "longitude": -74.48},
                "address": {
                    "addressLocality": "North Brunswick",
                    "addressRegion": "NJ",
                },
            },
            "startDate": "2027-02-01",
        }

        def candidates(city, d):
            return list(
                local.event_candidates(
                    page(e), local.towns()["NJ"][city], 10, "Computer science", 8, 13, d
                )
            )

        self.assertFalse(candidates("Princeton", today))
        self.assertFalse(candidates("North Brunswick", date(2027, 3, 1)))
        row = candidates("North Brunswick", today)[0]
        for status, end in [
            ("SoldOut", "2027-01-30T00:00:00Z"),
            ("InStock", "2026-12-10T00:00:00Z"),
        ]:
            e["offers"] = [{"availability": status, "availabilityEnds": end}]
            self.assertIsNone(local.detail(row, page(e), 8, 13, now))
        e["offers"] = [{"availability": "InStock"}]
        self.assertIsNone(local.detail(row, page(e), 8, 13, now)["until"])
        e["offers"][0]["availabilityEnds"] = "2027-01-20T18:00:00Z"
        self.assertEqual(
            local.detail(row, page(e), 8, 13, now)["until"].date(), date(2027, 1, 20)
        )
        e["description"] = "Ages 16-17"
        self.assertIsNone(local.detail(row, page(e), 8, 13, now))
