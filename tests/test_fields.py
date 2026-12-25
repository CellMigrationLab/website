"""A misspelt field in a data file stops the build (scripts/cellmig/fields.py)."""

import copy
import unittest
from unittest.mock import patch

from cellmig import fields
from cellmig.config import DATA, load


def places(node, path=()):
    """The path of every field in a data file."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield (*path, key)
            yield from places(value, (*path, key))
    elif isinstance(node, list):
        for i, value in enumerate(node):
            yield from places(value, (*path, i))


class FieldTests(unittest.TestCase):
    def test_the_data_files_pass(self):
        fields.check_fields()

    def test_the_large_picture_may_have_a_description(self):
        site = load(DATA / "site.yaml")
        site["hero"]["caption"] = "Cells"
        self.assertEqual(fields.problems(site, fields.SHAPES["site.yaml"], "site.yaml"), [])

    def test_every_field_is_checked(self):
        for name, shape in fields.SHAPES.items():
            data = load(DATA / name)
            for path in places(data):
                changed = copy.deepcopy(data)
                parent = changed
                for step in path[:-1]:
                    parent = parent[step]
                parent[f"{path[-1]}x"] = parent.pop(path[-1])
                with self.subTest(file=name, field=path):
                    self.assertTrue(fields.problems(changed, shape, name))

    def test_the_build_stops_and_names_the_field(self):
        with patch.object(fields, "load", lambda path: [{"title": "T", "yuotube": "x"}] if path.name == "talks.yaml" else {}):
            with self.assertRaisesRegex(SystemExit, "data/talks.yaml, entry 1: unknown field `yuotube`"):
                fields.check_fields()
