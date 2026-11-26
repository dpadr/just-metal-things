# Forward and forward+

## Example 1: a forward+ renderer with a depth pre-pass

A forward+ renderer with a depth pre-pass, shadow cascades and full-screen passes before a lit main pass. GPU-bound frame, M2-class Mac, shaders translated.

| Card | Result on this shape |
|---|---|
| [whole-pipelines-for-hot-shaders](../cards/whole-pipelines-for-hot-shaders.md) | pays (figures pending re-check) |
| [alias-flush-scope](../cards/alias-flush-scope.md) | open: stage overlap was serialized by the flush |
| [flag-driven-dispatch-specialization](../cards/flag-driven-dispatch-specialization.md) | pays on shaders with the shape (figures pending re-check: bench re-run after binding fixes) |
| [hsr-safe-shaders](../cards/hsr-safe-shaders.md) | ruled out by detection: the depth pre-pass already culls |
| [pass-fusion](../cards/pass-fusion.md) | did not pay: boundaries hid behind neighbours, frame not bandwidth-bound |
| [pass-reorder](../cards/pass-reorder.md) | 0.08 ms at best (a desk bound): no vertex-heavy pass with a legal move |

## Example 2: a draw-heavy forward renderer with large off-screen targets

Submit CPU time dominated (measured on one application). The unordered-compare fold ([nan-aware-compare-chains](../cards/nan-aware-compare-chains.md)) paid on fill-heavy shaders (figures from an offline bench, pending re-check); the same-pass read split and barrier mode are candidates.

## What these two have in common

In our one example with a depth pre-pass, the hidden-surface-removal card was ruled out by its detection test and the frame was shader-bound, so the shader cards came first.
