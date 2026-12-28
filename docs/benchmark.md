# Benchmark: UX/UI Studio vs UI UX Pro Max

[Back to UX/UI Studio](../README.md)

> **Evidence status:** historical maintainer-reported trial, not an independent or reproducible benchmark yet. The public repository does not currently contain the full run artifacts, raw judge outputs or harness. The following is the original v0.2.1 trial report, retained for transparency; no new tests were run for this documentation update. The v0.3.0 MCP release was not evaluated in that trial.

## Trial results: UX/UI Studio v0.2.1 vs UI UX Pro Max

In December 2026 we ran both skills on the same 12 everyday requests and compared the results. The requests were deliberately loose, like a real user would type them:

- "build me a dashboard for a small courier company to see which deliveries are late and do something about it"
- "booking form for a dentist"
- "customers keep abandoning this checkout, fix it"
- "someone said our site isn't accessible, can you sort it"
- "make this look premium"

**How it was run**
- **Same setup for both:** same model (Claude Opus 5.5, medium effort), same limits, one run per request per skill.
- **Isolation:** each run had its own fresh, isolated Linux sandbox, and the order was locked and randomised.
- **Scoring:** every result was scored by an automated harness (Playwright, axe-core, layout and contrast checks, scripted user flows) and by a blind model judge that never saw which skill made what.
- **Claim checks:** every claim each agent made about its own testing was checked against the recorded commands and their output.

These figures are after a harness fix. The first scoring pass missed two kinds of server-backed apps and tested the wrong page for the Arabic request, which hurt both skills. Every run was rescored, and the affected requests were judged again.

**Blind judging** (per request, counted only when the judge picked the same side in both screen orders)

| | UI UX Pro Max | UX/UI Studio |
|---|---|---|
| Better visual craft | 2 | **10** |
| Better working experience | 6 | 6 |

**Automated checks** (11 renderable results each; neither skill produced a page for the chart request)

| | UI UX Pro Max | UX/UI Studio |
|---|---|---|
| Form fields below 3:1 contrast | 22 | **1** |
| Serious axe accessibility issues | 4 | **1** |
| Pages overflowing sideways at 360 px | 1 | **0** |
| Console errors | 0 | 0 |
| Scripted interaction tests passed | 57/71 (80%) | 47/61 (77%) |

**What each agent said about its own work**

| | UI UX Pro Max | UX/UI Studio |
|---|---|---|
| Claims that it checked or tested something | 7 | 26 |
| Claims found false or partly false | 0 | 0 |
| Checks run in a real browser (total) | 14 | 79 |
| Skill actually used (of 12 requests) | 5 | 10 |

- **How the agents checked:** with UI UX Pro Max the agent usually checked once. It often used a simulated browser (jsdom) or only confirmed that the code parsed, then asked the user to look. With Studio the agent built the states and checked them in a real browser.
- **Cost:** Studio's thoroughness costs time. Its median run took 4.0 minutes against 2.1, and it used about twice the tokens.
- **Overstated checks:** in 5 of Studio's 26 testing claims, the check ran but the agent described it as more thorough than it was. For example, it said a page was checked "by hand" when it was scripted.

**Read these numbers with care.**
- **One run per request:** small gaps here are noise. Two Studio builds with identical instructions differed by 10 low-contrast fields in the same trial, so a 3-point gap in interaction tests means nothing either way.
- **Visual craft:** the 10–2 preference passes a sign test (p ≈ 0.04), but it is one of several comparisons, with no correction for that.
- **Working experience:** a tie.
- **The judge:** a model looking at screenshots and scripted walkthroughs, not people using the pages.

**Since the trial (v0.2.2):** Studio's one serious accessibility issue was low-contrast gold numerals on the "make this look premium" page. axe-core wasn't installed in that session, so contrast went unchecked. v0.2.2 added a contrast check of its own to the inspector, which runs even without axe. In 3 fresh runs of the same request, the agent caught its own low-contrast text in 2 runs and fixed it, and axe found 0 contrast issues in all 3 final pages.

## Evidence publication structure

Publish the original material if it is still available; do not recreate or invent missing records. Keep raw results immutable, label any new runs with a new run ID, and remove secrets or personal data before publication.

```text
benchmarks/
  README.md                # protocol, versions, aggregate results and caveats
  prompts.jsonl            # exact prompts + fixtures, stable IDs
  protocol.md              # predeclared rubric and measurement rules
  harness/                 # scoring, launch and interaction scripts + dependency lock
  runs/<run-id>/
    manifest.json         # commit IDs, model/settings, budgets, randomization, environment
    results.csv           # paired prompt-level metrics and missing checks
    <prompt-id>/<variant>/
      artifact/           # generated output and reproducible launch instructions
      screenshots/       # desktop/mobile; relevant states
      inspection.json     # raw browser, contrast and axe results
      interaction.json    # assertion outcomes with numerator and denominator
      execution.log      # commands, duration, token counts, blocked checks
      judge.json         # anonymized pairwise scores and order
  corrections.md          # harness changes, rescoring rationale and impact
```

### Minimum reproducibility checklist

- Exact version/commit for both skills, model identifier, tool availability, context, token/time budget and environment; disclose shared third-party catalogues.
- All 12 exact prompts, input files, paired outputs, randomization seed/order and a mapping that can be revealed after blind scoring.
- Define each metric, thresholds, unit of count and denominator; distinguish failed, skipped and not applicable. Report both render and interaction coverage.
- Keep original and corrected scores with an explanation of the harness bugs. Export screenshots and logs supporting each aggregate, including losses/ties and time/token trade-offs.
- Pin harness dependencies; provide a small reproduction command only after it has been tested. Publish the judge rubric, prompts, ordering and disagreement handling.
- For a stronger future comparison, predeclare primary metrics, use repeated runs and independent human reviewers; report uncertainty and resource cost. Do not present a single small model-judged trial as a general win, causal proof or WCAG certification.

If any artifact is missing, mark it unavailable and explain why. Until the underlying evidence is published, launch copy should say ‘maintainer-reported pilot’ and should link here rather than use an unqualified superiority claim.
