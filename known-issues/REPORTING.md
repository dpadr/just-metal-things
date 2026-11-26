# Reporting a bug to Apple

A short path from "I hit this" to a useful report, and how to make several people's reports of the same bug count. **Menu and area names and URLs here were written from memory and could not be verified from this repository; check them in the app, and correct this page if they have changed.**

## Where

- **Feedback Assistant**, Apple's reporting app: on macOS (the Feedback Assistant app, installed with the system; also reachable from Xcode's Help menu and from the Apple menu on recent betas), on iOS and iPadOS (the Feedback Assistant app on devices with a beta profile), or on the web at <https://feedbackassistant.apple.com> (an Apple Developer sign-in is needed). *Unverified: exact app locations.*
- **Area:** choose the closest match. For Metal API, driver or compiler behaviour, look for **Developer Technologies & SDKs** and then **Metal**. For Xcode's debugger, Instruments, `xctrace` or other tools, look for **Developer Tools & Resources**, then Xcode or Instruments. *Unverified: the area names change; if unsure, pick the nearest and say what the report is about in the title.*

## What to attach

1. **The smallest repro project** you can make: ideally a standalone app of a few hundred lines with no dependencies, that shows the problem in a minute. A zipped Xcode project beats a description. If you cannot reduce it, attach what you have and say it is not reduced.
2. **Versions:** OS version **and build number** (About This Mac, or `sw_vers`), Xcode version and build, the hardware model, the GPU family and memory, the display and whether it is fullscreen.
3. **A sysdiagnose taken right after it happens** (the logs rotate): on macOS the keyboard shortcut is Control-Option-Command-Shift-Period, or run `sudo sysdiagnose` in Terminal; Feedback Assistant can also gather diagnostics for you for some areas. *Unverified: check the current shortcut.*
4. **A `.gputrace` or `.trace`** where it helps (a GPU hang or a wrong picture: a Metal capture; a performance problem: an Instruments trace). They are large: zip them and say how big.
5. **Logs:** the app's own log, the compiler's error text, and for crashes the crash report.
6. **What you already tried:** which workaround worked, which did not.

## Report template (copy and fill)

```
Title: <component>: <what happens> (<hardware family>, <OS version>)
   e.g. "Metal: render command buffer on a second queue stalls ~4 s when it waits on the first queue (Apple silicon, macOS 27.x)"

Summary:
  One or two sentences: what goes wrong and what you would expect.

Steps to reproduce:
  1. ...
  2. ...
  (or: "Build and run the attached project; wait up to N minutes.")

Expected result:
Actual result:

Frequency:
  Always / n of m runs / roughly once per N frames. Whether it depends on load, time, window mode.

Regression range:
  Works on: <OS/Xcode/hardware>. Broken on: <OS/Xcode/hardware>. Not tested on: <...>.

Environment:
  OS <version> (<build>), Xcode <version> (<build>), <hardware model>, <GPU family, memory>, AC power or battery, display.

Attachments:
  repro project, sysdiagnose, .gputrace/.trace, logs.

Workaround:
  What avoids it, and its cost.

Related:
  Feedback numbers of the same or similar reports.
```

## When several people hit the same bug

Apple weighs duplicates: more independent reports of one bug raise its priority. So:

1. **Each issue page has a "Filed as" field.** When someone files, they put the Feedback number there (FBnnnnnnnn) and the date.
2. **If you hit the same bug, file your own report** and reference the first number in the text ("Duplicate of FBnnnnnnnn: also seen on ..."), with your own machine, OS and a log from your run. A comment on someone else's report does not count the same way as your own report. Then add your report's number to the page's **Me too** list (a pull request, or a note to the maintainers).
3. **Optionally mirror the report** where others can find it: Open Radar (<https://openradar.appspot.com>, a community archive of Feedback reports; *unverified: its current status*) and a post in the Apple Developer Forums (<https://developer.apple.com/forums>) with the Feedback number in the title or body. Apple's responses sometimes come there first.
4. **Private data:** worth keeping out: reports may become visible to others if mirrored. Remove anything that identifies a product you are working on under NDA or a person.

## After filing

Record the number on the issue page ("Filed as"). If Apple answers (a fix in a beta, a request for more information, a duplicate), record that too. Re-test on each OS beta and note the result on the page.
