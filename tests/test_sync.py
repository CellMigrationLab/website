"""The things_done sync copies only what may be published."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

import sync_things_done


class PublicRecordsTests(unittest.TestCase):
    def test_internal_and_confidential_records_are_never_copied(self):
        rows = [{"id": "a"}, {"id": "b", "confidentiality": "public"},
                {"id": "c", "confidentiality": "internal"}, {"id": "d", "confidentiality": "confidential"}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "talks.yaml"
            path.write_text(yaml.safe_dump({"records": rows}), encoding="utf-8")
            self.assertEqual([r["id"] for r in sync_things_done.public_records(path)], ["a", "b"])

    def test_the_doi_of_a_hidden_paper_is_never_copied(self):
        """Not through the paper it belongs to, a tool, a dataset, or an old report."""
        paper = {"title": "Shown", "year": 2026, "abstract": "Text."}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = {
                "ledger/publications/2026.yaml": {"records": [
                    {**paper, "doi": "10.1/Shown", "related_dois": ["10.1/hidden", "10.1/other"]},
                    {**paper, "doi": "10.1/Hidden", "title": "Secret", "confidentiality": "confidential"}]},
                "ledger/publications/display_overrides.yaml": {},
                "ledger/registries/software.yaml": {"records": [
                    {"title": "Tool", "related_publication_dois": ["10.1/HIDDEN"]},
                    {"title": "Other", "related_publication_dois": ["10.1/HIDDEN", "10.1/Shown"]}]},
                "report/generated/publications/preprint_publication_crosswalk.json": {"matched_pairs": [
                    {"evidence": {"preprint_doi": "10.1/hidden", "published_doi": "10.1/shown"}}]},
                "report/generated/publications/preprint_lag.json": {
                    "summary": {"pairs": 1, "median_months": 2},
                    "pairs": [{"preprint_doi": "10.1/hidden", "published_doi": "10.1/shown", "published_title": "Shown", "gap_days": 3}]},
            }
            for name, data in files.items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(yaml.safe_dump(data) if name.endswith("yaml") else json.dumps(data), encoding="utf-8")
            with mock.patch.object(sync_things_done, "OUT", root / "out"), mock.patch.object(sync_things_done, "WRITTEN", set()), \
                    contextlib.redirect_stdout(io.StringIO()):
                sync_things_done.publications(root)
                sync_things_done.registry(root, "software", sync_things_done.SOFTWARE_FIELDS)
                sync_things_done.preprint_lag(root)
            text = "".join(p.read_text(encoding="utf-8") for p in (root / "out").glob("*.yaml"))
        self.assertNotIn("hidden", text.lower())
        self.assertNotIn("Secret", text)
        self.assertIn("10.1/other", text)
        self.assertEqual(text.count("related_publication_dois"), 1)



class CleanTextTests(unittest.TestCase):
    def test_inline_tags_leave_no_space_before_punctuation(self):
        text = "Mounting <jats:italic>in vitro</jats:italic>\n , <i>in vivo</i> and clinical evidence."
        self.assertEqual(sync_things_done.clean_text(text, abstract=True), "Mounting in vitro, in vivo and clinical evidence.")

    def test_only_abstracts_lose_a_leading_heading(self):
        self.assertEqual(sync_things_done.clean_text("<jats:title>Abstract</jats:title><jats:p>Cells move.</jats:p>",
                                                     abstract=True), "Cells move.")
        self.assertEqual(sync_things_done.clean_text("Summary statistics of cell migration"),
                         "Summary statistics of cell migration")


if __name__ == "__main__":
    unittest.main()
