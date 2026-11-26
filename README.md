# Just Metal things

Notes on making Metal frames cheaper on Apple GPUs, written for someone who arrives with their own game or renderer: measure it, classify the bottleneck, pick techniques from a buffet of cards, test them.

![One frame, before and after: an illustrative 28 ms frame reduced to about 18 ms, with each saving shown where it came from](assets/frame-before-after.svg)

*Illustrative, not a measurement. Where the time can come from: shader rewrites ([the MSL-shape cards](cards/README.md), for example [flag-driven dispatch](cards/flag-driven-dispatch-specialization.md) and [NaN-aware compares](cards/nan-aware-compare-chains.md)) and [whole pipelines](cards/whole-pipelines-for-hot-shaders.md); [pass fusion](cards/pass-fusion.md); [encode ahead](cards/encode-ahead.md); barriers and commit timing ([relaxed barriers](cards/relaxed-barriers-stage-overlap.md), [commit when the GPU runs dry](cards/commit-when-the-gpu-runs-dry.md)).*

This is a work in progress. Placeholders are marked **[placeholder]**: there is no data there and the page says so. What is planned is in [ROADMAP.md](ROADMAP.md).

## How to use it

1. Read [START-HERE.md](START-HERE.md): build a frame map, measure your frame, classify it, follow the decision tree, test each candidate.
2. Open the cards the tree names. Each card says what it is suited for, what it is not suited for and why, how to tell which you have before building anything, the change, whether it is exact, and the evidence as separate data points.
3. Record your own result as a data point on the card ([templates/data-point.yaml](templates/data-point.yaml)).

Agents: read [AGENTS.md](AGENTS.md). Machine-readable index: [index.yaml](index.yaml), generated from the cards.

## Layout

| Path | What |
|---|---|
| [START-HERE.md](START-HERE.md) | A path from measuring to testing a technique |
| [cards/](cards/README.md) | One technique per file; the buffet |
| [renderers/](renderers/README.md) | Which cards tend to pay for which renderer type |
| [hardware/](hardware/README.md) | Which findings are tied to which Apple GPU family |
| [method/](method/measuring.md) | How to measure without fooling yourself, and [ordering the work](method/ordering.md) |
| [known-issues/](known-issues/README.md) | One page per issue seen on Apple platforms, with versions, repro and workaround |
| [architecture-differences/](architecture-differences/README.md) | Source GPUs and APIs against Apple's: tiles, conventions, queues, missing features |
| [process/](process/README.md) | How the work is run: queue, disk, records |
| [ROADMAP.md](ROADMAP.md) | What is planned: tools, examples, `learn/`, an interactive app |
| [examples/](examples/README.md) | Worked examples: upscaling, frame generation, source-API formats, layouts and patterns |
| [capture/](capture/README.md) | The guided capture and diagnosis flow |
| [tools/](tools/README.md) | Tools, what each shows, where it misleads |
| [templates/](templates/README.md) | Empty forms for cards, data points, frame maps, specs and known issues |
| [scripts/](scripts/README.md) | Index builder and an optional pre-commit check |

## How this repository works

- **Evidence by shape.** Cards describe evidence as a shape ("a forward+ renderer, about 25 ms GPU-bound frame, M2"), which keeps them useful to readers with other applications. Contributors may add more, including named sources, as long as they have the right to share it.
- **Every technique is a card.** A result that did not pay is a data point on the technique for one shape, not a verdict on the technique.
- **Complements Apple's own material.** Apple's Game Porting Toolkit skills say how to call the API correctly; these cards say which choices cost time on which frames, and how to test. See [tools/README.md](tools/README.md#apples-game-porting-toolkit-skills).

## Contributing

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). Third-party material is listed in [THIRD-PARTY.md](THIRD-PARTY.md).

## Licensing

- **Prose** (cards, method, pages, templates, index): CC BY 4.0, full text in [LICENSE](LICENSE); copyright line in [NOTICE](NOTICE).
- **Code** (the scripts and the toy code blocks in the pages): MIT, see [LICENSE-CODE](LICENSE-CODE).
- Third-party material (Apple's Apache-2.0 skills, other people's numbers) is linked or briefly quoted with attribution, not relicensed.
