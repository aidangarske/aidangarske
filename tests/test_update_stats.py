from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

from scripts import update_stats

NS = update_stats.NS


class StatsCardTests(unittest.TestCase):
    def card(self):
        return ET.parse(Path(__file__).resolve().parent.parent / update_stats.CARD).getroot()

    def value(self, root, key):
        return root.find(".//{%s}text[@data-testid='%s']" % (NS, key)).text

    def test_values_replace_every_row_and_keep_rank(self):
        root = self.card()
        rank = ET.tostring(root.find(".//{%s}g[@data-testid='rank-circle']" % NS))
        update_stats.apply(root, {
            "stars": 31, "commits": 5321, "prs": 814, "prs-merged": 1234,
            "prs-reviewed": 316, "issues": 330, "contribs": 30,
        })
        self.assertEqual(self.value(root, "stars"), "31")
        self.assertEqual(self.value(root, "commits"), "5.3k")
        self.assertEqual(self.value(root, "prs-merged"), "1,234")
        self.assertEqual(rank, ET.tostring(root.find(".//{%s}g[@data-testid='rank-circle']" % NS)))
        self.assertNotIn("vercel", ET.tostring(root, encoding="unicode"))

    def test_short_format_matches_original_card(self):
        self.assertEqual(update_stats.short(9000), "9k")
        self.assertEqual(update_stats.short(9300), "9.3k")
        self.assertEqual(update_stats.short(776), "776")

    def test_commits_come_from_private_inclusive_languages_history(self):
        languages = Path(__file__).resolve().parent.parent / update_stats.LANGUAGES
        self.assertGreater(update_stats.career_commits(languages), 0)

    def test_missing_row_fails_instead_of_saving_partial_card(self):
        with self.assertRaisesRegex(ValueError, "no bogus row"):
            update_stats.apply(self.card(), {"bogus": 1})


if __name__ == "__main__":
    unittest.main()
