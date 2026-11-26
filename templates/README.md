# Templates

Empty forms for the things this repository records. Copy one, fill it in, and put it where the table below says.

| Template | Use it for | Goes in |
|---|---|---|
| [card.md](card.md) | A technique: symptom, suited and not suited shapes, how to detect it, the change, exactness, data points | `cards/<id>.md` (then run `python3 scripts/build_index.py`) |
| [data-point.yaml](data-point.yaml) | One piece of evidence on a card: renderer shape, hardware, change, result, exactness, confidence | the card's "Data points" block |
| [frame-map.md](frame-map.md) | One frame's passes, boundaries, dependencies and aliasing; the first step of [START-HERE](../START-HERE.md) | your own notes, or `renderers/` as a worked example |
| [spec.md](spec.md) | A short design before building: what is wrong, the card, steps with kill lines, expected gain | your own notes |
| [known-issue.md](known-issue.md) | An issue seen on Apple platforms: symptom, versions, smallest repro, workaround, "Filed as", "Me too" | `known-issues/<slug>.md` |

Values for the data-point fields (exactness, confidence) are in [data-point.yaml](data-point.yaml); the card `effort` values are defined in [cards/README.md](../cards/README.md).
