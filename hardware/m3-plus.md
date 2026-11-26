# M3 and later

**State: placeholder.** No measurements from the authors on this family.

## What is documented or expected

- Dynamic register allocation (Dynamic Caching) is documented as starting with this generation **(Apple's documentation, not exercised here)**, which should change how register pressure costs time. Hardware ray tracing and on-device profiling also arrive here **(unverified)**.
- Universal Texture Compression is reported from a later family (M5); if so it would change the [lossless-compression-flags](../cards/lossless-compression-flags.md) findings. **(unverified)**

## First things to re-measure

- The cost of specialized flexible pipelines at the register ceiling ([whole-pipelines-for-hot-shaders](../cards/whole-pipelines-for-hot-shaders.md)): the step may be different or absent.
- Spill-driven rules ([flag-driven-dispatch-specialization](../cards/flag-driven-dispatch-specialization.md), [size-optimized-compile](../cards/size-optimized-compile.md)) may shrink.
- Anything that grew a cache or buffer: memory class matters as much as the chip.

Add data points with the exact chip and memory.
