"""The fields each data file may have; any other one, such as a misspelt one, stops the build.

The files with rules of their own are checked where they are read: featured.yaml (featured.py),
members/ (people.py), software.yaml (ledger.py), previews.yaml and media.yaml (previews.py, rights.py).
"""

from typing import Any

from .config import DATA, fail, load

VIDEO = {"title": None, "youtube": None, "vimeo": None, "start": None}
LOGO = {"name": None, "url": None, "logo": None, "scale": None}

# A dict lists the fields of an entry; a list holds the shape of each of its items; None is a value.
SHAPES: dict[str, Any] = {
    "talks.yaml": [{**VIDEO, "event": None, "year": None}],
    "team.yaml": {
        "photos": [{"image": None, "caption": None}],
        "videos": [{"title": None, "youtube": None, "vimeo": None}],
    },
    "research.yaml": {
        "intro": None,
        "videos": [VIDEO],
        "themes": [{"title": None, "image": None, "fit": None, "lead": None, "text": None, "credit": None, "papers": None}],
    },
    "gallery.yaml": {
        "covers": [{"image": None, "caption": None}],
        "images": [{"image": None, "caption": None}],
    },
    "site.yaml": {
        "name": None, "motto": None, "tagline": None, "intro": None, "footer_logo": None,
        "hero": {"image": None, "caption": None},
        "bands": [{"image": None, "caption": None}],
        "contact": {"address": None},
        "social": [{"label": None, "icon": None, "url": None}],
        "affiliations": [{"id": None, "relation": None, **LOGO}],
        "funding": [{"funder": None, "pin": None, "hide": None, **LOGO}],
        "programmes": [{"program": None, "scheme": {"name": None, "url": None, "logo": None}, **LOGO}],
        "resources": [{"title": None, "text": None, "url": None}],
    },
}


def problems(data: Any, shape: Any, where: str) -> list[str]:
    """Return a line for each field of `data` that `shape` does not have."""
    if isinstance(shape, list):
        if not isinstance(data, list):
            return [f"{where}: must be a list"] if data else []
        return [line for i, item in enumerate(data, 1) for line in problems(item, shape[0], f"{where}, entry {i}")]
    if isinstance(shape, dict):
        if not isinstance(data, dict):
            return [f"{where}: must have fields ({', '.join(shape)})"]
        lines = [f"{where}: unknown field `{key}` (allowed: {', '.join(shape)})" for key in data if key not in shape]
        return lines + [line for key in data if shape.get(key)
                        for line in problems(data[key], shape[key], f"{where}, {key}")]
    return []


def check_fields() -> None:
    """Stop the build when a data file has a field that nothing reads."""
    found = [line for name, shape in SHAPES.items() for line in problems(load(DATA / name), shape, f"data/{name}")]
    if found:
        fail("\n  ".join(["fields that nothing reads; correct or remove them", *found]))
