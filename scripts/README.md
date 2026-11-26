# Scripts

Small Python 3 scripts with no dependencies. Run them from the repository root.

| Script | What it does | Run |
|---|---|---|
| [build_index.py](build_index.py) | Generates `index.yaml` from the cards' front matter and their "Data points" blocks, so the index and the cards cannot drift | `python3 scripts/build_index.py` (write) or `--check` (exit 1 if stale) |
| [check_anonymity.py](check_anonymity.py) | **Optional.** A pre-commit net some contributors use to keep identifying details (title and build IDs, hashes, local paths, tracker IDs, frame numbers, emails, names) out of what they write. It is not a requirement of the repository. | `JMT_WORDLIST=/path/outside/repo/words.txt python3 scripts/check_anonymity.py` |

`check_anonymity.py` also needs a **private word list** (one word or phrase per line, `#` for comments) of names you do not want in the text: titles, people, machines, project names. Keep that file **outside** the repository, so the list itself is not published. The script refuses to run without one, and every hit needs a human read: it is a net, not a proof.

Tests for the tools under [tools/](../tools/README.md) are in `tools/tests` (`python3 -m unittest discover tools/tests`).
