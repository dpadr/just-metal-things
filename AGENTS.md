# Notes for agents

A routine for an agent using this repository on a new renderer, and for adding to it. A human's instructions take precedence.

## Running the path

1. **Build the frame map first** ([START-HERE.md](START-HERE.md) step 1, [templates/frame-map.md](templates/frame-map.md)); every later number is read against it.
2. **Ask the human first** for the scene and for permission to launch the app and attach a trace. Nothing is launched, killed or deleted without it. Anything outward-facing (posting, filing, pushing) and anything destructive needs the human's explicit yes.
3. **Measure** the items in [START-HERE.md](START-HERE.md) step 2 with the tools in [tools/README.md](tools/README.md); the guided version is [capture/README.md](capture/README.md). One capture at a time, the machine otherwise idle. Delete only traces you made, after export.
4. **Classify.** If clock, power limit, temperature or paging differ between captures, stop and report rather than classify a confounded run.
5. **Read [index.yaml](index.yaml)**, filtered by `renderer`, `hardware` and `bottleneck`. Evaluate each candidate's `detect` test before building anything.
6. **Write a spec with a kill line** (template: [templates/spec.md](templates/spec.md)) and give it to the human to approve. Propose the first test rather than starting it uninvited.
7. **Test** in-run, ABBA order, with an A/A beside it ([method/measuring.md](method/measuring.md)).
8. **Record the verdict** as a data point ([templates/data-point.yaml](templates/data-point.yaml)) on the card, for the human to review. A technique that did not pay for your shape is still a data point on its card.

## If Apple's Game Porting Toolkit skills are installed

Load the matching skill before writing Metal 4 code for a card (synchronization, resources, pipelines, presentation) and use its capture skills in the capture flow. If it is not installed, say so and continue with the SDK headers. Installing a plugin is the human's decision.

## Adding or editing cards

- Copy [templates/card.md](templates/card.md). The front matter is the index; the **Data points** block at the end of the file is a fenced `yaml` block in the data-point format.
- After editing a card run `python3 scripts/build_index.py` to regenerate `index.yaml`. `--check` fails if it is stale.
- `scripts/check_anonymity.py` is an optional pre-commit check some contributors use to keep identifying details out of what they write; it is not a rule of the repository. If you use it, review every hit, and keep its private word list outside the repository.
- Third-party code or text goes in only under a compatible licence with attribution ([CONTRIBUTING.md](CONTRIBUTING.md), [THIRD-PARTY.md](THIRD-PARTY.md)).
- Nothing here is published or pushed unless the human says so.
