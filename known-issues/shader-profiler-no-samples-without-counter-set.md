# Shader profiler shows the shader list but no samples: a GPU counter set must be active

**Kind:** gotcha (a setting, not a bug)  **Status:** explained

## Symptom

A Metal System Trace with Instruments' shader profiler / Shader Timeline turned on lists the app's shaders, but the shader-profiler sample table is empty and the Shader Timeline has no rows.

## Cause

The shader profiler and Shader Timeline only collect samples while a **GPU counter set** is active in the recording. With the counter set set to **None**, you get the shader list but 0 samples and 0 timeline rows.

## Fix

Choose any counter set (the default, **Metal GPU Counters**, works) and keep **Shader Timeline** on. In one test, a plain app recorded with the default counter set produced about 147,000 sample rows and about 2,600 timeline rows from an `xctrace` launch; with the counter set set to None the same setup produced none.

## Notes

- Counters change how the app runs: a recording with a counter set active slows the app more than a plain trace ([traces inflate CPU waits](traces-inflate-cpu-waits.md)). Read shader samples from such a recording; read frame time from runs with no tool attached.
- To check your recording, export the shader-profiler table (`xctrace export`, see [tools/trace/xctrace_export.py](../tools/trace/xctrace_export.py)) and count its rows.
