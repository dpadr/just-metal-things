# Contributing

Contributions are welcome: new cards, data points on existing cards, corrections, tools, and pages for the placeholder renderer and hardware sections.

- **Licences.** Prose you contribute is under CC BY 4.0 and code under MIT, as in [LICENSE](LICENSE) and [LICENSE-CODE](LICENSE-CODE). By contributing you confirm you have the right to do so.
- **Third-party code or text.** Welcome only under a licence compatible with the above, with attribution. Add it to [THIRD-PARTY.md](THIRD-PARTY.md): what it is, where it came from, its licence, and which files carry it. Keep the original licence header in the file. Short quotations of documentation are fine with attribution.
- **Source architectures.** You may write about them. Describing a pattern by the MSL shape and why Apple's compiler or GPU handles it badly keeps a card useful to the most readers; it is a suggestion, not a requirement.
- **Evidence.** Add measurements as data points ([templates/data-point.yaml](templates/data-point.yaml)): the shape of the frame, the hardware, the change, the result with its A/A spread and run count, and your confidence. Report clock, power-limited share and temperature. Mark bench-only or single-run results as such.
- **Cards.** Copy [templates/card.md](templates/card.md), run `python3 scripts/build_index.py` to regenerate `index.yaml`, and keep "what it is suited for / not suited for / how to tell" honest: a result that did not pay is a data point, not a failure of the technique.
- **Optional check.** `scripts/check_anonymity.py` is a pre-commit helper some contributors use to keep identifying details out of what they write. It is not required.
