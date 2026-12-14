"""things_done data, as copied to data/things_done/ by scripts/sync_things_done.py.

Every file there is required: a missing or empty one stops the build instead
of silently leaving a section out of the site.
"""

from typing import Any

from .config import DATA, LEDGER_DATA, fail, load
from .text import precision_of, year_of

Record = dict[str, Any]


def _records(name: str, key: str = "records") -> list[Record]:
    """The list under `key` in data/things_done/<name>.yaml; must not be empty."""
    rows = load(LEDGER_DATA / f"{name}.yaml").get(key) or []
    if not rows:
        fail(f"data/things_done/{name}.yaml has no {key}; re-run scripts/sync_things_done.py")
    return rows


class Ledger:
    """Publications, software, datasets and reports from things_done."""

    def __init__(self) -> None:
        self.pubs: list[Record] = _records("publications")
        for p in self.pubs:   # optional in things_done, but every citation on the site shows it
            if not p.get("venue"):
                fail(f"things_done publication {p['doi']} has no venue (journal or preprint server); add it to the ledger")
            if not p.get("publication_date"):
                fail(f"things_done publication {p['doi']} has no publication_date; re-run scripts/sync_things_done.py")
        self.software: list[Record] = _records("software")
        self.datasets: list[Record] = _records("datasets")
        self.coauthors: list[Record] = _records("coauthors", "coauthors")
        self.affiliations: list[Record] = _records("affiliations")
        self.talks: list[Record] = _records("talks")
        self.grants: list[Record] = _records("grants")
        self.profile: Record = load(LEDGER_DATA / "profile.yaml")
        for key in ("name", "title", "short_bio", "appointments", "education"):
            if not self.profile.get(key):
                fail(f"data/things_done/profile.yaml has no {key}; re-run scripts/sync_things_done.py")
        for key in ("editorial", "service"):   # lists that may be empty, but must be there
            if not isinstance(self.profile.get(key), list):
                fail(f"data/things_done/profile.yaml has no {key} list; re-run scripts/sync_things_done.py")
        self.lag_pairs: list[Record] = _records("preprint_lag", "pairs")   # the sync keeps pairs with a gap only
        self.lag_summary: Record = load(LEDGER_DATA / "preprint_lag.yaml").get("summary") or fail(
            "data/things_done/preprint_lag.yaml has no summary; update things_done and re-sync")
        self.metrics: Record = load(LEDGER_DATA / "metrics.yaml")
        for key in ("citation_count", "h_index", "fetched_at", "scholar_url"):
            if key not in self.metrics:
                fail(f"data/things_done/metrics.yaml has no {key}")
        self.by_doi: dict[str, Record] = {p["doi"].lower(): p for p in self.pubs}
        # First-publication dates from things_done, as precise as known
        # ("2021-09-14" or "2021-09"; online first, so possibly in the year
        # before `year`). A year alone adds nothing to the publication's year,
        # so those papers are undated.
        self.dates: dict[str, str] = {
            p["doi"].lower(): str(p["publication_date"]) for p in self.pubs
            if precision_of(str(p["publication_date"])) != "year"}

    def get(self, doi: str) -> Record | None:
        """Publication by DOI (case-insensitive), or None."""
        return self.by_doi.get(str(doi).lower())

    def require(self, doi: str, where: str) -> Record:
        """Publication by DOI; the build stops if it is not in the ledger."""
        rec = self.get(doi)
        if not rec:
            fail(f"{where}: DOI {doi} is not in the things_done ledger")
        return rec

    def related(self, rec: Record) -> list[Record]:
        """The other versions of a paper (preprint <-> journal) in the ledger."""
        return [r for r in (self.get(d) for d in rec.get("related_dois") or []) if r]

    def published_version(self, rec: Record) -> Record:
        """For a preprint, its journal version when the ledger links one; else rec."""
        if rec.get("status") == "published":
            return rec
        for other in self.related(rec):
            if other.get("status") in ("published", "in_press"):
                return other
        return rec

    def preprint_of(self, rec: Record) -> Record | None:
        """The preprint of a journal paper, when the ledger links one."""
        return next((r for r in self.related(rec) if r.get("status") == "preprint"), None)

    def papers(self, dois: list[str], where: str) -> list[Record]:
        """The papers behind `dois`, each preprint replaced by its journal version
        once the ledger links one (so a link made to a preprint follows it to
        publication); duplicates dropped, order kept. A DOI not in the ledger
        stops the build."""
        out: list[Record] = []
        for doi in dois:
            rec = self.published_version(self.require(doi, where))
            if rec not in out:
                out.append(rec)
        return out

    def dataset_papers(self, d: Record) -> list[Record]:
        """The papers of a dataset (Ledger.papers); every dataset needs one."""
        if not d.get("related_publication_dois"):
            fail(f"dataset {d['title']!r} has no paper: add its DOI to related_publication_dois "
                 "in the things_done registry (ledger/registries/datasets.yaml)")
        return self.papers(d["related_publication_dois"], f"things_done dataset {d['title']!r}")

    def family_dois(self, doi: str) -> set[str]:
        """Lower-case DOIs of a paper and all its versions."""
        rec = self.require(doi, "ledger")
        return {doi.lower(), self.published_version(rec)["doi"].lower()} | {
            r["doi"].lower() for r in self.related(rec)}

    def grouped(self) -> list[Record]:
        """Publications, each preprint folded into its journal version unless
        things_done marks it `standalone` (display override). Newest first:
        by year, then the journal date as far as it is known (a month comes
        after the days in it; undated papers come last in their year), then
        ledger order."""
        shown = [r for r in self.pubs
                 if not (r.get("status") == "preprint" and not r.get("standalone")
                         and self.published_version(r) is not r)]
        date = {id(r): self.dates.get(r["doi"].lower()) for r in shown}
        shown.sort(key=lambda r: date[id(r)] or "", reverse=True)         # stable: ties keep ledger order
        shown.sort(key=lambda r: (-int(r["year"]), date[id(r)] is None))
        return shown


# data/software.yaml keys: the look of a project. Its facts (name, year, code,
# papers, text) come from the things_done software registry.
SOFTWARE_LOOK = {"id", "image", "video", "fit", "links"}


def software_list(ledger: Ledger) -> list[Record]:
    """Software projects: things_done (title, year, code link, papers, summary
    text) merged with data/software.yaml (picture or video, fit, extra links).
    Every project has a code link and at least one paper in the ledger;
    `papers` are those papers, a preprint replaced by its journal version once
    there is one. An entry in data/software.yaml without a ledger `id`, or with
    a key that is not about the look (a fact such as `title` or `text`), stops
    the build. Newest first; within a year, in the order of data/software.yaml."""
    presentation = load(DATA / "software.yaml") or []
    for s in presentation:
        extra = sorted(set(s) - SOFTWARE_LOOK)
        if extra:
            fail(f"data/software.yaml ({s.get('id') or s.get('title')}): remove {extra}; this file only gives a "
                 "project's look (image, video, fit, links). Its name, year, code link, papers and text come "
                 "from the things_done software registry (ledger/registries/software.yaml)")
    by_id = {s.get("id"): (i, s) for i, s in enumerate(presentation)}
    unknown = sorted(str(k) for k in set(by_id) - {r["id"] for r in ledger.software})
    if unknown:
        fail(f"data/software.yaml: ids not in the things_done software registry: {unknown}")
    out = []
    for rec in ledger.software:
        absent = [k for k in ("summary", "related_publication_dois") if not rec.get(k)]
        if absent:
            fail(f"data/things_done/software.yaml ({rec['id']}) has no {absent}; "
                 "add them in things_done and re-run scripts/sync_things_done.py")
        pos, look = by_id.get(rec["id"], (999, {}))
        s = {k: v for k, v in look.items() if k != "id"}
        s.update(id=rec["id"], title=rec["title"], year=year_of(rec["start_date"]),   # all required in
                 github=rec["github_repo_url"], text=rec["summary"],                  # the registry
                 dois=rec["related_publication_dois"], _pos=pos)
        s["papers"] = ledger.papers(s["dois"], f"things_done software {s['title']!r}")
        out.append(s)
    out.sort(key=lambda s: (-s["year"], s["_pos"], s["title"].casefold()))
    return out


def _presentation(section: str, entries: list[Record], key: str, current: set[str], source: str) -> list[Record]:
    """The data/site.yaml `section` entries (logo and link) for what things_done
    says is current, matched by `key`, in site.yaml order. A current item
    without an entry, or an entry without name, url and logo (null for
    text only), stops the build. An entry for something no longer current
    (a grant or affiliation that ended since the last edit) is left out with
    a warning, so the site does not break on the day something ends."""
    listed = [e.get(key) for e in entries]
    missing = sorted(current - set(listed))
    if missing:
        fail(f"data/site.yaml {section}: add an entry ({key}, name, url, logo) for {missing} (current in {source})")
    for e in entries:
        absent = [k for k in (key, "name", "url", "logo") if k not in e]
        if absent:
            fail(f"data/site.yaml {section}: entry {e.get(key)!r} has no {absent}")
    for e in entries:
        if e[key] not in current:
            print(f"warning: data/site.yaml {section}: {e[key]!r} is no longer current in {source}; "
                  "it is not shown, remove it")
    return [e for e in entries if e[key] in current]


def affiliation_list(presentation: list[Record], ledger: Ledger) -> list[Record]:
    """Guillaume's current affiliations (things_done, current as of the sync)
    with their logo and link from data/site.yaml `affiliations` (matched by
    ledger `id`), in the order of data/site.yaml; see _presentation()."""
    current = {a["id"]: a for a in ledger.affiliations}
    shown = _presentation("affiliations", presentation, "id", set(current),
                          "things_done ledger/profile/affiliations.yaml")
    bad = [a["id"] for a in shown if a.get("relation") not in AFFILIATION_RELATIONS]
    if bad:
        fail(f"data/site.yaml affiliations {bad}: relation must be one of {AFFILIATION_RELATIONS}")
    return [{**current[a["id"]], **a} for a in shown]


AFFILIATION_RELATIONS = ("parent", "member", "leader")


def support_list(funders: list[Record], programmes: list[Record], ledger: Ledger) -> list[Record]:
    """Current research support (home-page logo row, llms-full.txt and the
    JSON-LD funders), grouped by meaning (website#27), from the grants
    things_done marks `current`:

    - a funder (logo and link from data/site.yaml `funding`), with the
      programmes it alone funds (e.g. the Research Council of Finland ->
      Centre of Excellence IMMENs);
    - a programme with several direct funders (e.g. EOSS Cycle 6: Wellcome
      and the Chan Zuckerberg Initiative) as one group with their logos and
      the programme's co-funders (ledger `program_cofunders`). A funder
      whose only current grants are such awards has no group of its own,
      so an award is never listed twice.

    Programmes are matched by the ledger `program` (data/site.yaml
    `programmes`: program, name, url, logo, optional `scheme` mark with
    name, url and logo). Strict like _presentation(): a current funder or
    programme without an entry stops the build; an entry that is no longer
    current is left out with a warning. A funder marked `hide: true` is left
    out by choice, with the grants it alone funds. A funder marked
    `pin: true` is shown even with no current grant (owner's choice, e.g.
    support that continues past the grant the ledger records); with current
    grants it is shown as usual."""
    bad = [p["program"] for p in programmes if "scheme" in p and set(p["scheme"]) != {"name", "url", "logo"}]
    if bad:
        fail(f"data/site.yaml programmes: `scheme` needs exactly name, url and logo: {bad}")
    hidden = {f["funder"] for f in funders if f.get("hide")}
    pinned = {f["funder"] for f in funders if f.get("pin")}
    if pinned & hidden:
        fail(f"data/site.yaml funding: {sorted(pinned & hidden)} cannot be both `pin` and `hide`")
    current = [g for g in ledger.grants if g["current"] and not set(g["funders"]) <= hidden]
    funders = [f for f in funders if not f.get("hide")]
    by_funder = {f["funder"]: f for f in _presentation(
        "funding", funders, "funder", ({n for g in current for n in g["funders"]} | pinned) - hidden,
        "things_done ledger/registries/grants.yaml")}
    by_programme = {p["program"]: p for p in _presentation(
        "programmes", programmes, "program", {g["program"] for g in current if g.get("program")},
        "things_done ledger/registries/grants.yaml (`program`)")}
    shared = [g for g in current if len(g["funders"]) > 1]
    groups: list[Record] = []
    for f in funders:                                  # data/site.yaml order
        if f["funder"] not in by_funder:
            continue
        own = [g for g in current if g["funders"] == [f["funder"]]]
        in_shared = any(f["funder"] in g["funders"] for g in shared)
        if not own and (in_shared or f["funder"] not in pinned):   # only in shared awards: shown with them
            continue
        subs = [by_programme[p] for p in dict.fromkeys(g["program"] for g in own if g.get("program"))]
        groups.append({"logos": [f], "programmes": subs, "title": None, "cofunders": []})
    for p in programmes:
        grants = [g for g in shared if g.get("program") == p["program"]]
        if p["program"] not in by_programme or not grants:
            continue
        logos = [by_funder[n] for n in dict.fromkeys(n for g in grants for n in g["funders"]) if n not in hidden]
        cofunders = list(dict.fromkeys(c for g in grants for c in g.get("program_cofunders") or []))
        groups.append({"logos": logos, "programmes": [], "title": p, "cofunders": cofunders})
    unplaced = [g["title"] for g in shared if not g.get("program")]
    if unplaced:
        fail(f"things_done grants {unplaced} have several funders but no `program`; "
             "the home page groups a joint award by its programme")
    return groups
