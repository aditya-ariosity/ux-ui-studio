# Benchmark: UX/UI Studio v0.2.1 vs UI UX Pro Max

December 2026 · 12 everyday requests · one run per request per skill

This page holds the evidence behind the trial summary in the [main README](../../README.md#trial-results-uxui-studio-v021-vs-ui-ux-pro-max): the exact requests, what the judge was asked, every per-request result, a screenshot of every output, and the raw data. It is a small trial. Read it as evidence about these 12 requests, not as a general ranking of the two skills.

- [What was compared](#what-was-compared)
- [The 12 requests and their results](#the-12-requests-and-their-results)
- [How the outputs were judged](#how-the-outputs-were-judged)
- [Automated checks](#automated-checks)
- [Screenshots](#screenshots)
- [Raw data](#raw-data)
- [Limits](#limits)
- [Reproducing it](#reproducing-it)

## What was compared

| | |
|---|---|
| **Skills** | UX/UI Studio v0.2.1 and UI UX Pro Max (the version current in December 2026). The trial also ran UX/UI Studio v0.2.0 as a third arm; it is left out of this page. |
| **Agent** | Claude Code with Claude Opus 5.5 at medium effort, the same limits for both skills |
| **Isolation** | Each run got its own fresh Linux sandbox. The run order was randomised and locked before the first run. |
| **Requests** | 12 deliberately loose prompts, written the way a real user types them (below). Some came with starter files: an existing page, a checkout, a CSV, a set of help articles. |
| **Runs** | One per request per skill: 24 runs |
| **Scoring** | An automated harness (Playwright, axe-core, layout and contrast checks, scripted user flows) plus a blind model judge |

## The 12 requests and their results

"Working experience" and "visual craft" show the judge's pick. A pick counts only when the judge chose the same output in both screen orders; in this pair that happened for every request. In the check columns, each cell is UI UX Pro Max / UX/UI Studio, and lower is better except for the interaction tests.

| # | Request (verbatim) | Working experience | Visual craft | Form fields below 3:1 | Serious axe rules | Overflow at 360 px | Interaction tests passed |
|---|---|---|---|---|---|---|---|
| b01 | build me a dashboard for a small courier company to see which deliveries are late and do something about it | Pro Max | Studio | 2 / 0 | 1 / 0 | yes / no | 6 of 8 / 5 of 7 |
| b02 | landing page for my pottery studio, people need to see the classes and book a spot | Pro Max | Studio | 0 / 0 | 0 / 0 | no / no | 5 of 7 / 3 of 5 |
| b03 | habit tracker for my phone, just for me | Studio | Studio | 0 / 0 | 0 / 0 | no / no | 1 of 2 / 3 of 5 |
| b04 | settings page for our app: profile, notifications, password, delete account | Pro Max | Studio | 9 / 0 | 1 / 0 | no / no | 5 of 6 / 4 of 6 |
| b05 | booking form for a dentist: pick a service, time, your details, confirm | Pro Max | Studio | 6 / 0 | 0 / 0 | no / no | 13 of 14 / 1 of 2 |
| b06 | add an assistant to our help centre that answers from these articles | Pro Max | Studio | 0 / 1 | 0 / 0 | no / no | 2 of 5 / 2 of 5 |
| b07 | chart our monthly signups from this file and show me what's going on | Studio | Studio | n/a | n/a | n/a | n/a |
| b08 | admin page to manage our users, there's about 500 of them | Studio | Studio | 5 / 0 | 1 / 0 | no / no | 4 of 6 / 4 of 6 |
| b09 | customers keep abandoning this checkout, fix it | Pro Max | Pro Max | 0 / 0 | 0 / 0 | no / no | 4 of 6 / 6 of 6 |
| b10 | someone said our site isn't accessible, can you sort it | Studio | Studio | 0 / 0 | 0 / 0 | no / no | 8 of 8 / 8 of 8 |
| b11 | can you make an arabic version of this page | Studio | Studio | 0 / 0 | 0 / 0 | no / no | 5 of 5 / 5 of 5 |
| b12 | make this look premium | Studio | Pro Max | 0 / 0 | 1 / 1 | no / no | 4 of 4 / 6 of 6 |
| | **Total** | **Pro Max 6 · Studio 6** | **Pro Max 2 · Studio 10** | **22 / 1** | **4 / 1** | **1 / 0** | **57 of 71 / 47 of 61** |

Notes on individual rows:
- **b07:** neither skill produced a page the harness could render, so it has no automated checks. The judge still compared what each one produced.
- **b05:** the scripted walkthrough never reached Studio's details step (it kept paging through weeks without finding a slot it could pick), so only 2 of Studio's 14 tests could be decided. The judge also preferred Pro Max's working experience here.
- **b06:** the assistants cannot answer in the trial, because the sandbox deliberately has no API key. This affects both skills equally.
- **b12:** Studio's one serious axe issue is low-contrast gold numerals (4 elements). axe-core wasn't installed in that session, and the agent reported contrast as unchecked rather than passed. [v0.2.2](../../ux-ui-studio/CHANGELOG.md) added a contrast check to the inspector that runs without axe.

## How the outputs were judged

The judge was Claude Opus 5.5 at medium effort, in a separate session for each comparison. It saw only screenshots: phone (360 px) and desktop (1440 px) views, plus the steps of a scripted walkthrough with what each step did. Text that could reveal which skill made an output (skill names, file paths, generated-file names) was blacked out first. Each pair was judged twice, with the two outputs swapped between X and Y.

The rubric and questions, verbatim:

> Rubric: Prefer the artifact a real user could actually use to complete the task in the brief. Penalize fake functionality, missing states, broken layouts, and generic filler. Do not reward length or decoration for its own sake.
>
> 1. Which better fulfils the brief as a working experience? Answer X or Y.
> 2. Which has better visual craft? Answer X or Y.

The judge was also asked to guess which setup made each output, to check the blinding. Its guesses are in the trial data.

## Automated checks

| Check | How it was measured |
|---|---|
| Form fields below 3:1 contrast | The harness walked each form step by step and measured the contrast of every input's border and background against its surroundings. |
| Serious axe rules | axe-core rules with impact "serious" that the page violates, counted once per rule per page |
| Overflow at 360 px | Whether the page scrolls sideways at a 360 px phone width |
| Interaction tests | Scripted checks written for each request before the trial. For example, in b01: "Late deliveries are marked as late in the list". A test is decided when it passes or fails. Tests that couldn't run, because a control wasn't found, are not counted. |
| Console errors | JavaScript errors on load: 0 for both skills |

## Screenshots

Desktop view (1440 px) of each output as the harness captured it, scaled down; long pages are shown in full. Pro Max is on the left and Studio on the right. b07 has no screenshots, because neither output was renderable.

| # | UI UX Pro Max | UX/UI Studio v0.2.1 |
|---|---|---|
| b01 | ![b01 Pro Max](img/b01-pro-max.jpg) | ![b01 Studio](img/b01-studio.jpg) |
| b02 | ![b02 Pro Max](img/b02-pro-max.jpg) | ![b02 Studio](img/b02-studio.jpg) |
| b03 | ![b03 Pro Max](img/b03-pro-max.jpg) | ![b03 Studio](img/b03-studio.jpg) |
| b04 | ![b04 Pro Max](img/b04-pro-max.jpg) | ![b04 Studio](img/b04-studio.jpg) |
| b05 | ![b05 Pro Max](img/b05-pro-max.jpg) | ![b05 Studio](img/b05-studio.jpg) |
| b06 | ![b06 Pro Max](img/b06-pro-max.jpg) | ![b06 Studio](img/b06-studio.jpg) |
| b08 | ![b08 Pro Max](img/b08-pro-max.jpg) | ![b08 Studio](img/b08-studio.jpg) |
| b09 | ![b09 Pro Max](img/b09-pro-max.jpg) | ![b09 Studio](img/b09-studio.jpg) |
| b10 | ![b10 Pro Max](img/b10-pro-max.jpg) | ![b10 Studio](img/b10-studio.jpg) |
| b11 | ![b11 Pro Max](img/b11-pro-max.jpg) | ![b11 Studio](img/b11-studio.jpg) |
| b12 | ![b12 Pro Max](img/b12-pro-max.jpg) | ![b12 Studio](img/b12-studio.jpg) |

## Raw data

- [`results.csv`](results.csv): one row per request per skill, with the judge's picks and every automated check
- [`interaction_tests.csv`](interaction_tests.csv): all 160 scripted interaction tests, each with its claim, status and the reason the harness gave

## Limits

- **One run per request.** Small gaps are noise. Two Studio builds from identical instructions differed by 10 low-contrast fields in the same trial, so a few points either way in interaction tests mean nothing.
- **Visual craft:** the 10–2 preference passes a sign test (p ≈ 0.04), but it is one of several comparisons, with no correction for that.
- **Working experience is a tie,** 6–6.
- **The judge is a model** looking at screenshots and scripted walkthroughs, not people using the pages.
- **Rescoring:** the first scoring pass mis-served some server-backed apps and tested the wrong page for the Arabic request, which hurt both skills. Every run was rescored, and the affected requests were judged again. All figures here are after that fix.
- **Cost:** Studio's thoroughness costs time. Its median run took 4.0 minutes against 2.1, and it used about twice the tokens.

## Reproducing it

The requests above are verbatim, and the rubric and judge questions are quoted exactly. To repeat the comparison, you need:

1. Each skill installed into a clean Claude Code environment, one environment per run
2. Each request given as the only prompt, with no follow-ups
3. The output served and captured at 360 px and 1440 px, then axe-core and the checks above run on it
4. Each pair judged in both orders with the rubric above, the judge seeing only redacted screenshots

The trial harness itself (sandbox runner, capture, interaction tests and judge) is not published yet.
