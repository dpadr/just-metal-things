# Frame map

One frame, every pass in submission order. It is the dependency oracle: which passes could overlap, which boundaries carry real traffic, which can merge or move. Fill from a frame capture; mark what you could not read.

**Build / scene / hardware / settings:**  
**How captured:**  

## Passes

| # | Name or label | Kind (render / compute / copy / clear) | What it renders or computes | Targets (format, size) | Load / store | Draws or dispatches | Queue | Reads (from which pass) | Writes | Shares memory with | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | | | | | | | | | | | |

## Boundaries

For each pair of adjacent passes: does the second read only at its own pixel the first wrote (mergeable), or across pixels (not)? Is a barrier or fence between them, of which form?

| From | To | Same-pixel read? | Barrier / fence form | Notes |
|---|---|---|---|---|

## Dependencies and aliasing

List resources written by one pass and read by a later one, and any set of resources that share memory (heap offsets, textures over buffers, overlapping buffers). Writers that are not attachments (storage images or buffers) belong here too.

## What the map does not show

(Unlabelled work, passes you could not read, content that varies frame to frame.)
