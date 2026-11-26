# Patterns as emitted from a source instruction set, and their MSL rewrites

The cards describe patterns by the **shape of the MSL**. This page shows where some shapes come from when a translator maps a source instruction set to MSL one instruction at a time, and what a rewrite looks like. All code is toy code written for this page; the source side is described abstractly (a generic predicated instruction set), not any real ISA.

## 1. Predicate registers become a chain of selects

Source: each instruction can be guarded by a one-bit predicate register: `@p0 add r1, r2, r3`. A direct translation turns every guarded instruction into a select:

```metal
// before: one select per guarded instruction
float r1 = 0.0, r4 = 0.0, r5 = 0.0;   // initial values, as the source defines them
bool p0 = x > y;
r1 = select(r1, r2 + r3, p0);
r4 = select(r4, r1 * r2, p0);
r5 = select(r5, r4 - r3, p0);
```

Every guarded instruction executes whatever the predicate says, and every result stays live. When consecutive instructions share one predicate, group them under a branch:

```metal
// after: one branch, results live only inside it
float r1 = 0.0, r4 = 0.0, r5 = 0.0;
if (x > y) {
    r1 = r2 + r3;
    r4 = r1 * r2;
    r5 = r4 - r3;
}
```

Exact if the guarded instructions have no side effects other than their destination registers. A branch costs divergence handling, so measure: it pays when the group is long and the predicate is uniform across a SIMD group, and can lose for short groups ([card: flag-driven-dispatch-specialization](../../cards/flag-driven-dispatch-specialization.md) is the loop-carried version of this idea).

## 2. 64-bit address arithmetic as two 32-bit halves

Source: a 64-bit add is two 32-bit adds with a carry flag between them. A direct translation:

```metal
// before: low half, carry, high half
uint lo = a_lo + b_lo;
uint carry = lo < a_lo ? 1u : 0u;
uint hi = a_hi + b_hi + carry;
```

When the pair is then used as an address or a 64-bit integer, MSL has `ulong`:

```metal
// after
ulong sum = (ulong(a_hi) << 32 | ulong(a_lo)) + (ulong(b_hi) << 32 | ulong(b_lo));
uint lo = uint(sum), hi = uint(sum >> 32);
```

Exact. The compiler may already recognise the first form; check compiled output before writing a rule (see [rebuilt-then-undone-arithmetic](../../cards/rebuilt-then-undone-arithmetic.md)).

## 3. Bit-field extract and insert

Source: dedicated instructions extract or insert a bit range. A direct translation uses shifts and masks. MSL has `extract_bits` and `insert_bits`:

```metal
// before
uint field = (value >> offset) & ((1u << width) - 1u);   // undefined if width == 32
// after
uint field = extract_bits(value, offset, width);
```

Mind the edge cases: a width of 32 makes the shift-and-mask form undefined, and `extract_bits` defines it (per the MSL specification; not exercised here). Say which behaviour the source defines before choosing.

## 4. Clamp and min/max with NaN rules

Source instructions define what `min(x, NaN)` returns. MSL `min`/`max` and `fmin`/`fmax` define it differently depending on the math mode (see [nan-aware-compare-chains](../../cards/nan-aware-compare-chains.md)). A translator that must match the source emits extra tests:

```metal
float src_min(float a, float b) { return isnan(a) ? b : (isnan(b) ? a : min(a, b)); }
```

Keep the tests only where the source's NaN behaviour is observable; drop them where an input is provably finite (a value that came from a compare, or a texture fetch of a normalized format; a clamp does not prove it, since MSL does not specify a clamp's result for a NaN input).

## How to use this page

1. Find the shape in your emitted MSL ([msl_census.py](../../tools/shader/msl_census.py) counts several).
2. Compare registers, spill and time before and after on recorded content ([tools](../../tools/README.md)), with an A/A.
3. State the exactness condition in your own words and prove it on the hardware and math mode you ship.
