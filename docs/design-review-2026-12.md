# Design review before the launch film (December 2026)

**Question.** Is the current interface strong enough to star in a launch film and a portfolio?

**Verdict: improve, do not redesign.** The identity is good enough. The answer view is not yet
ready for a close-up: it shows a rendering bug and raw source markup. The refusal view is
already close.

Basis: the live demo (`/ask`, `/library`, `/benchmarks`) in dark and light at 1440x900 and
390 px wide, the frontend at `87d2a7e` (2.3.0), and two independent reviews of both. Nothing
was changed in the code. Paths are under `web/src/app/`. Effort: S small, M medium.

## Fix before filming, in this order

| # | Change | Files | Effort |
|---|--------|-------|--------|
| 1 | **Render fenced code blocks.** The coroutine answer shows ``` ``python async def read_data(db): pass `` ``` on one line: the parser only knows inline code. Parse fences before inline marks, keep the citation that follows clickable, add a spec. | `pages/ask/answer-format.ts`, `answer-view.ts`, `answer-format.spec.ts` | S |
| 2 | **Make passages readable.** They show reStructuredText marks (` `` `, `::`, `----`), lose line breaks and start mid-word (`xpression`). Keep line breaks, hide only the markup (the words stay verbatim), add `…` where a chunk is cut. | `pages/ask/passage-card.ts`, `passage-card.css` | M |
| 3 | **Explain the three scores.** Each card has three bars, the legend names two: the third is the rerank score. Also, `§ 10` is a chunk index when there is no section; label it as one. | `pages/ask/ask-page.html`, `ask-page.css`, `passage-card.ts` | S |
| 4 | **Collapse the passages that were not cited.** Five tall cards outweigh a short answer and leave the left column empty. Show cited ones in full, the rest as one line that expands. | `pages/ask/ask-page.html`, `passage-card.ts` | M |
| 5 | **Give the evidence score weight.** It reads as a progress bar with a tiny `τ`. Larger number and two plain labels: best match, minimum to answer. This is the answer view's signature. | `pages/ask/evidence-meter.ts` | S |
| 6 | **Tighten the refusal shot.** Larger gauge, less empty card. With uploads off, replace "Add a document" (it leads nowhere useful) with "Browse library". | `pages/ask/abstain-card.ts`, `gauge.ts` | S |

## Polish, only if there is room

| # | Change | Files | Effort |
|---|--------|-------|--------|
| 7 | Compact the question panel after asking (mode, passages and help behind one control). The answer does fit at 1440x900 today, so this is hierarchy, not a blocker. | `pages/ask/ask-page.html`, `ask-page.css` | M |
| 8 | Pulse the passage border when its citation is used; respect reduced motion. Highlight, dim, scroll and focus already work. | `pages/ask/passage-card.css` | S |
| 9 | "2 sources" counts cited passages, here from one file. Say "2 cited passages". | `core/i18n/messages.ts` | S |
| 10 | Hide the delete buttons when uploads are off. | `pages/library/document-row.ts` | S |

## Leave alone

- The Deep Ink tokens, both themes, the three typefaces, the logo, and the colour roles
  (mint accent, blue similarity, violet keywords, rose refusal).
- The gauge design, the refusal copy, and the existing gauge and evidence-bar motion.
- The benchmarks page layout, the mobile layout, the sample questions (the Spanish one shows
  cross-language retrieval).
- The demo threshold of 0.45: it is deliberately below the calibrated 0.60 (`render.yaml`).
- No animated connector lines from citations to passages, and no rebrand. The film can add
  camera movement and emphasis without the product carrying it.
- PEP titles in the library would help, but the API would have to provide them. Out of scope.

## Filming notes (no code)

- An English film needs English questions, including the one that gets refused. Check the
  English coroutine answer after change 1.
- The demo allows 5 questions per client per hour and 15 per day. Answers are cached: the
  `0.17 s` on screen is not real latency.
- The benchmarks page shows calibrated thresholds (0.55 local, 0.60 Cohere), and its
  answered/refused rates belong to them, not to the demo's 0.45. Do not cut from one to the
  other as if they were the same setting.

## Disagreements between the reviews

- One ranked changes 5 and 6 as polish. They are treated as blockers because they are the two
  moments the film is about.
- One proposed English-only sample questions; rejected, see "Leave alone".
- One proposed a sticky answer column; dropped, change 4 removes most of the empty space.
