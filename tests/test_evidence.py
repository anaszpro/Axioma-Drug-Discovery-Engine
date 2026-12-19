import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from src.evidence import compare_evidence
from src.import_evidence import build_database

MEDICINE = "Nintedanib"
FVC = "fvc_annual_rate"
INPULSIS_1 = "NCT01335464"
INPULSIS_2 = "NCT01335477"


class EvidenceComparisonTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.database = build_database(Path(folder) / "evidence.sqlite3")

    def test_baseline_lookup_and_citation(self):
        comparison = compare_evidence(self.database, MEDICINE, FVC)
        results = {row["result_id"]: row for row in comparison["included"]}

        self.assertEqual(len(results), 3)
        self.assertEqual(comparison["included_trial_ids"], [INPULSIS_1, INPULSIS_2])
        self.assertEqual(comparison["removed"], [])
        first = results["inpulsis1_fvc_rate"]
        self.assertEqual(first["effect_estimate"], 125.3)
        self.assertEqual(first["publication_url"], "https://pubmed.ncbi.nlm.nih.gov/24836310/")
        self.assertEqual(first["source_location"], "Figure 1A")

    def test_exclude_trial_and_undo(self):
        baseline = compare_evidence(self.database, MEDICINE, FVC)
        comparison = compare_evidence(self.database, MEDICINE, FVC, INPULSIS_2)

        self.assertEqual(
            [row["result_id"] for row in comparison["included"]],
            ["inpulsis1_fvc_rate"],
        )
        self.assertEqual(
            [row["result_id"] for row in comparison["removed"]],
            ["inpulsis2_fvc_rate", "inpulsis_pooled_fvc_rate"],
        )
        self.assertEqual(comparison["included_trial_ids"], [INPULSIS_1])
        for row in comparison["removed"]:
            self.assertIn(INPULSIS_2, row["removal_reason"])

        restored = compare_evidence(self.database, MEDICINE, FVC)
        self.assertEqual(restored, baseline)

    def test_unknown_trial_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown trial"):
            compare_evidence(self.database, MEDICINE, FVC, "unknown-trial")

    def test_excluding_only_trial_leaves_no_results(self):
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("INSERT INTO outcomes VALUES (?, ?, ?)", (
                "single_trial", "Test outcome", "Outcome with one linked result",
            ))
            db.execute(
                "UPDATE results SET outcome_id = ? WHERE result_id = ?",
                ("single_trial", "inpulsis2_fvc_rate"),
            )

        comparison = compare_evidence(self.database, MEDICINE, "single_trial", INPULSIS_2)
        self.assertEqual(comparison["included"], [])
        self.assertEqual(comparison["included_trial_ids"], [])
        self.assertEqual(len(comparison["removed"]), 1)