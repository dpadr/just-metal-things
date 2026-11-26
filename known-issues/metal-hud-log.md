# The Metal performance HUD log: what we know

**Kind:** tool note  **Status:** unverified

> **Filed as:** not yet filed. **File this:** copy the template in [REPORTING.md](REPORTING.md), attach the smallest repro, and record the Feedback number here.

## Symptom

The HUD can write a log of frame rate, frame time, GPU time and memory (environment switches `MTL_HUD_ENABLED`, `MTL_HUD_LOG_ENABLED` and `MTL_HUD_ENCODER_TIMING_ENABLED`). Its GPU time is a span, not busy time. The HUD man page marks `MTL_HUD_LOG_ENABLED` as deprecated and points to `metalperftrace` (not exercised here). The man page also says encoder GPU time is only available if the app does not use the counter sample buffer, so it conflicts with per-encoder timestamp counters used beside it.

## Seen on

Not yet used by us beyond reading its documentation.

## Smallest repro

What we did was set the switches before the first device was created; the man page states no such requirement and lists other routes (an Info.plist key, a default, enabling it in a running process). The log's read-out path may need extra environment on some versions (not verified).

## Workaround

We treated the HUD as a second opinion on frame time and presentation mode, not as a busy-time source.

## Me too

If you see this too, **file your own report** referencing the number above (with your machine, OS and a log), then add your number to this list. A comment on someone else's report does not count the same way. Reports so far: none.

## Feedback

Not filed from here. See [REPORTING.md](REPORTING.md); record the number in "Filed as" above.
