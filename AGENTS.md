# Instructions for coding agents

The website of the Cell Migration Lab, https://cellmig.org. Read [README.md](README.md) for where each
page comes from and [MAINTAINING.md](MAINTAINING.md) for what happens automatically.

## Where each fact lives

| What | Where |
| --- | --- |
| Papers, people, roles, grants, software, datasets | the private things_done ledger. `data/things_done/` is a copy made by an Action: never edit it here |
| Pictures, texts, logos, talks, research themes | `data/*.yaml`, `data/members/`, `data/photos/`, `content/*.md` |
| Rights and creators of every image | `data/media.yaml` |
| The fields a data file may have | `scripts/cellmig/fields.py`, and the module that reads the file |
| Pages in `docs/` listed in `GENERATED` (`scripts/cellmig/config.py`) | made by the build: never edit them |

## Rules

- Never invent a fact, a caption, a credit or a licence. When it is not known, ask, or leave it out. An image whose
  rights are not established is `rights: unknown`.
- A wrong fact about a paper, a person or a grant is corrected in things_done, not here. Tell the owner what to change.
- This repository is public. Do not add private notes, unpublished results, or an e-mail address or photograph of a
  person who has not agreed to it.
- When the build stops, correct the data or ask. Do not loosen a check or a test to make it pass.
- A new field needs three changes: the code that shows it, the allowed fields, and a test.
- Keep page addresses (`slug`) as they are: other sites link to them.
- Work on a branch and open a pull request. Merging to `main` publishes the site.

## Before you say it is done

```bash
python scripts/check_shared.py
python scripts/check_licences.py
PYTHONPATH=scripts python -m unittest discover -s tests
python scripts/build_pages.py
zensical build --strict
python scripts/write_sitemap.py
```

Look at the changed pages, also on a narrow screen. Say what you changed and what you could not verify.

## Independent review

Before a change to code, checks, Actions, schemas, licences or what becomes public is merged, an agent
that did not write it reviews it. Start one without this conversation, or ask the owner to. Give it the
number of the pull request, and say what is unfinished on purpose. A corrected typo or an ordinary new
record does not need this.

If you are the reviewer:

- Follow this section as it is on `main`. Change nothing on GitHub; work in your own new copy.
- Read the change before you run it. If it comes from a stranger, run it only where there are no
  passwords or private files. Use invented data, and keep private details out of the report.
- Check that each claim in the description is true, and that the pull request points at `main`.
- Run the checks and builds on `main` and on the change, without steps that publish or write issues.
  Compare the results: the description must explain every difference.
- Try to break it: files that passed before, things people really do, mistakes, and tests that cannot fail.
- Look for private information that becomes public, permissions that are too wide, owners or licences
  that nothing confirms, and other places that need the same change.
- Report first in two plain sentences: is it safe, and what must the owner decide? Then the verdict
  (merge, merge after corrections, or do not merge) and the commit, and the problems, the most serious
  first: where, how you showed it, what happens because of it, and the smallest correction. Say what you
  only suspect and what you could not check. No remarks about style.

If you wrote the change, check each finding before you correct it; a reviewer can be wrong. Tell the owner
which ones you did not follow and why. Do not merge unless the owner asked you to.
