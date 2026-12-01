# Scripts

Small Python 3 scripts with no dependencies. Run them from the repository root.

| Script | What it does | Run |
|---|---|---|
| [build_index.py](build_index.py) | Generates `index.yaml` from the cards' front matter and their "Data points" blocks, so the index and the cards cannot drift | `python3 scripts/build_index.py` (write) or `--check` (exit 1 if stale) |
| [jmt.py](jmt.py) | Query, inspect, validate, and update technique cards (`cards/*.md`) and known issues (`known-issues/*.md`) without external dependencies | `python3 scripts/jmt.py query --hardware m2` (see subcommands below) |
| [check_anonymity.py](check_anonymity.py) | **Optional.** A pre-commit net some contributors use to keep identifying details (title and build IDs, hashes, local paths, tracker IDs, frame numbers, emails, names) out of what they write. It is not a requirement of the repository. | `JMT_WORDLIST=/path/outside/repo/words.txt python3 scripts/check_anonymity.py` |

## `jmt.py` subcommands

`cards/*.md` and `known-issues/*.md` remain the single source of truth. Every read command supports `--json`.

- `python3 scripts/jmt.py query [filters]` (alias `list`): filter `index.yaml` by `--renderer`, `--hardware`, `--bottleneck`, `--status`, `--effort`, `--exactness`, `--has-dp` / `--no-dp`, `--match <text>`, `--limit N`.
- `python3 scripts/jmt.py show <id> [--detect-only | --dp-only | --frontmatter-only]`: print targeted sections of `cards/<id>.md`.
- `python3 scripts/jmt.py issues [--match <text>] [--limit N]`: search and list `known-issues/*.md`.
- `python3 scripts/jmt.py stats`: counts by status, hardware, bottleneck, renderer, effort, exactness, and zero-data-point cards.
- `python3 scripts/jmt.py add-dp <card-id> [--from-yaml <file> | --renderer ... --shaders ... ...] [--dry-run] [--no-rebuild]`: validate a data point against `templates/data-point.yaml`, append it to `cards/<card-id>.md`, and rebuild `index.yaml`.
- `python3 scripts/jmt.py check`: run `build_index.py --check`, validate card front matter and data-point schemas, and report drift in `cards/README.md`.
- `python3 scripts/jmt.py sync-readme [--dry-run]`: sync the summary table in `cards/README.md` from `cards/*.md` front matter.

Run the CLI self-tests with `python3 -m unittest scripts/test_jmt.py`.

`check_anonymity.py` also needs a **private word list** (one word or phrase per line, `#` for comments) of names you do not want in the text: titles, people, machines, project names. Keep that file **outside** the repository, so the list itself is not published. The script refuses to run without one, and every hit needs a human read: it is a net, not a proof.

Tests for the tools under [tools/](../tools/README.md) are in `tools/tests` (`python3 -m unittest discover tools/tests`).
