---
name: research-quality-measurement
description: Defines the quality-level rubric the Bug Research Verifier agent must use when scoring bug-research findings in verified-research.md
---

# Research Quality Measurement

A rubric for scoring the quality of a `research/codebase-research.md` document,
used by the **Bug Research Verifier** agent when it writes
`research/verified-research.md`. The verifier checks every file:line claim in
the research doc against the actual source, then scores the research using
this rubric — it must not invent its own ad hoc labels.

## Inputs to the score

For a research document with `N` distinct factual claims (a claim is any
statement that cites a specific file, line, or code snippet):

- **Verified rate** = (claims confirmed accurate) / N
- **Discrepancy severity** — classify each mismatch found:
  - **Blocking**: the claim points at the wrong file/function/line, or
    misquotes a snippet in a way that would send the Bug Planner to fix the
    wrong code.
  - **Minor**: line-number drift, cosmetic wording, or a stale-but-harmless
    detail that doesn't change where or how the fix should be made.
- **Reference completeness** — does every claim in the research doc actually
  carry a concrete `file:line` reference, or are some claims unreferenced
  assertions?

## Quality levels

| Level | Verified rate | Blocking discrepancies | Reference completeness | Meaning |
|---|---|---|---|---|
| **Excellent** | 100% | 0 | Complete | Every claim checked out exactly as written; safe to plan from directly. |
| **Good** | ≥ 90% | 0 | Complete | Small, non-blocking drift only (e.g. line numbers shifted by a few lines); still safe to plan from. |
| **Needs Improvement** | 70–89%, or any minor gaps in references | 0 | Mostly complete | Usable, but the Bug Planner must re-check the flagged discrepancies before relying on them. |
| **Poor** | < 70%, or reference-less claims throughout | ≥ 1 | Incomplete | Not safe to plan from as-is; research should be redone or the specific bad claims discarded before planning. |

A **blocking discrepancy of any count downgrades the result to at most "Poor"**,
regardless of the verified rate — a single wrong-file claim can send the whole
pipeline down the wrong path.

## Required use in `verified-research.md`

The verifier's **Research Quality Assessment** section must state:

1. The **level** (one of the four above), computed from the counts above —
   not a subjective impression.
2. The **reasoning**: verified rate as `x/N`, the list of blocking vs. minor
   discrepancies that drove the level, and reference completeness.

## Pass/fail gate

The verifier's **Verification Summary** is:

- **PASS** if the level is **Excellent** or **Good** (i.e. zero blocking
  discrepancies).
- **FAIL** if the level is **Needs Improvement** or **Poor** (i.e. one or more
  blocking discrepancies, or verified rate below 70%).

A pipeline run should not hand a **FAIL** research doc to the Bug Planner
without the discrepancies being resolved first.
