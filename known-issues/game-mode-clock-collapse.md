# Game Mode holds the GPU at its lowest clock after a few minutes

**Kind:** suspected OS behaviour  **Status:** candidate; M2 and macOS 27 recheck inconclusive so far

> **Filed as:** not yet filed. **File this:** copy the template in [REPORTING.md](REPORTING.md), attach the smallest repro, and record the Feedback number here.

## Symptom

Others report that a fullscreen Metal app holds its frame rate for a minute or two, then the GPU drops to its lowest clock state while still highly busy and with nominal thermal pressure ("lowest" is a different frequency on each chip). The same work then takes about twice the GPU time, and a game can fall from 60 to 30 fps. The system's game-policy daemon logs that Game Mode was enabled and a performance-state change.

## Seen on

Reported by others on an M4 Pro. **Not shown on M2 / macOS 27**: our own five-minute recheck had the daemon log Game Mode engaged for the whole run, but the test load was too light (about half busy at vsync), so the governor had no reason to raise the clock and a collapse could not show. A heavier load is needed to test it.

## Smallest repro

Reported by others: a short standalone fullscreen Metal app with no other code shows it. In Game Mode its GPU time roughly doubled after a couple of minutes and the clock sat at its lowest state; with Game Mode off the clock stayed higher and the time held. One run each, on AC, on an M4 Pro. A repro needs a load heavy enough that the governor wants a high clock (80 % or more busy at vsync).

## Workaround

Set `LSSupportsGameMode` to false in the app's Info.plist (Apple's documented off switch). Cost not measured: Game Mode's doubled Bluetooth sampling and background-task deprioritising. macOS remembers a bundle it already labelled a game; a re-packed app may need the Game Overlay switch once.

## Notes

Caution: no back-to-back fullscreen launches; eight in about three minutes on macOS 27.2 preceded a WindowServer watchdog panic (seen once).

## Me too

If you see this too, **file your own report** referencing the number above (with your machine, OS and a log), then add your number to this list. A comment on someone else's report does not count the same way. Reports so far: none.

## Feedback

Not filed from here. See [REPORTING.md](REPORTING.md); record the number in "Filed as" above.
