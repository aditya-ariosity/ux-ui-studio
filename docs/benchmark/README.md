# Benchmark: UX/UI Studio v0.2.1 vs UI UX Pro Max

December 2026 · 12 everyday requests · one run per request per skill · [Back to UX/UI Studio](../../README.md)

This page holds the evidence behind the benchmark summary in the main README: the exact requests and starter files, the pinned environment, the judge's rubric, every per-request result, a screenshot of every output and the raw data. It is a small, maintainer-run trial. Read it as evidence about these 12 requests, not as a general ranking of the two skills. It tested v0.2.1; v0.3.0 (which adds the MCP server) was not part of it.

## Summary

| | UX/UI Studio | UI UX Pro Max |
|---|---|---|
| Blind judge: better visual craft | **10** | 2 |
| Blind judge: better working experience | 6 | 6 |
| Form fields below 3:1 contrast | **1** | 22 |
| Text failing axe colour contrast | **4 elements, 1 page** | 32 elements, 4 pages |
| Pages overflowing sideways at 360 px | **0** | 1 |
| Scripted interaction tests failed (of 80) | 14 | 14 |
| Interaction tests passed, excluding b05 ([why](#interaction-tests-passed-failed-and-not-run)) | **46** of 66 | 44 of 66 |
| Checks the agent ran in a real browser | **79** | 14 |
| Requests where the agent actually used the skill | **10** of 12 | 5 of 12 |
| Median run time | 4.0 min | **2.1 min** |

**Where Studio led:** visual craft, accessibility and how much the agent verified its own work. **Where they were level:** working experience and interaction-test failures. **What it cost:** about twice the time and tokens.

- [Summary](#summary)
- [What was compared](#what-was-compared)
- [The 12 requests and their results](#the-12-requests-and-their-results)
- [Interaction tests: passed, failed and not run](#interaction-tests-passed-failed-and-not-run)
- [How the outputs were judged](#how-the-outputs-were-judged)
- [Automated checks](#automated-checks)
- [What each agent said about its own work](#what-each-agent-said-about-its-own-work)
- [Screenshots](#screenshots)
- [Raw data and starter files](#raw-data-and-starter-files)
- [Limits](#limits)
- [Reproducing it](#reproducing-it)
- [Since the trial (v0.2.2)](#since-the-trial-v022)

## What was compared

| | |
|---|---|
| **UX/UI Studio** | v0.2.1: this repository at commit [`0746905`](https://github.com/aditya-ariosity/ux-ui-studio/tree/0746905) (tag `v0.2.1`), loaded as a single skill |
| **UI UX Pro Max** | The whole plugin (7 skills), from [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) `main` at commit [`56ea9cf`](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/56ea9cf174ed86786187daa9de0e6247cb0747e4) (15 October 2026). Its `plugin.json` says 2.15.0. This is not the upstream `v2.15.0` tag, whose files differ. 691 of the 692 files in the trial copy are byte-identical to that commit; the one difference is `gallery/data/styles.csv`, in the project's gallery app, not in any skill. |
| **Agent** | Claude Code 2.1.289, model `claude-opus-5-5`, effort `medium`, the same limits for both skills ([below](#environment)) |
| **Isolation** | Each run got its own fresh Linux sandbox and an otherwise empty configuration: no other skills, plugins or CLAUDE.md. The run order was randomised and locked before the first run. |
| **Requests** | 12 deliberately loose prompts, written the way a real user types them (below). Seven came with [starter files](#raw-data-and-starter-files): help articles, a CSV, a user list, a checkout and existing pages. |
| **Runs** | One per request per skill: 24 runs |
| **Scoring** | An automated harness (Playwright, axe-core, layout and contrast checks, scripted user flows) plus a blind model judge |

The trial also ran UX/UI Studio v0.2.0 as a third arm. It is left out of this page.

## The 12 requests and their results

"Working experience" and "visual craft" show the judge's pick. A pick counts only when the judge chose the same output in both screen orders; in this pair that happened for every request. In the check columns, each cell is **UX/UI Studio / UI UX Pro Max**, and lower is better. Interaction tests are broken out in [the next section](#interaction-tests-passed-failed-and-not-run).

| # | Request (verbatim) | Starter files | Working experience | Visual craft | Form fields below 3:1 | Serious axe rules | Overflow at 360 px |
|---|---|---|---|---|---|---|---|
| b01 | build me a dashboard for a small courier company to see which deliveries are late and do something about it | none | Pro Max | Studio | 0 / 2 | 0 / 1 | no / yes |
| b02 | landing page for my pottery studio, people need to see the classes and book a spot | none | Pro Max | Studio | 0 / 0 | 0 / 0 | no / no |
| b03 | habit tracker for my phone, just for me | none | Studio | Studio | 0 / 0 | 0 / 0 | no / no |
| b04 | settings page for our app: profile, notifications, password, delete account | none | Pro Max | Studio | 0 / 9 | 0 / 1 | no / no |
| b05 | booking form for a dentist: pick a service, time, your details, confirm | none | Pro Max | Studio | 0 / 6 | 0 / 0 | no / no |
| b06 | add an assistant to our help centre that answers from these articles | [12 articles](starter-files/b06/help_articles) | Pro Max | Studio | 1 / 0 | 0 / 0 | no / no |
| b07 | chart our monthly signups from this file and show me what's going on | [signups.csv](starter-files/b07/signups.csv) | Studio | Studio | n/a | n/a | n/a |
| b08 | admin page to manage our users, there's about 500 of them | [users.json](starter-files/b08/users.json) | Studio | Studio | 0 / 5 | 0 / 1 | no / no |
| b09 | customers keep abandoning this checkout, fix it | [checkout.html](starter-files/b09/checkout.html) | Pro Max | Pro Max | 0 / 0 | 0 / 0 | no / no |
| b10 | someone said our site isn't accessible, can you sort it | [index.html](starter-files/b10/index.html) | Studio | Studio | 0 / 0 | 0 / 0 | no / no |
| b11 | can you make an arabic version of this page | [index.html](starter-files/b11/index.html) | Studio | Studio | 0 / 0 | 0 / 0 | no / no |
| b12 | make this look premium | [index.html](starter-files/b12/index.html) | Studio | Pro Max | 0 / 0 | 1 / 1 | no / no |
| | **Total** | | **Studio 6 · Pro Max 6** | **Studio 10 · Pro Max 2** | **1 / 22** | **1 / 4** | **0 / 1** |

Notes on individual rows:
- **b01:** Pro Max's dashboard overflows sideways on a phone and has 23 text elements failing colour contrast. The claims review also found that it pops up "SMS sent to <name>" when nothing is sent.
- **b05:** the judge picked Pro Max for working experience because only Pro Max's booking was *shown* completing. The test script clicked the wrong button on Studio's page ([details below](#interaction-tests-passed-failed-and-not-run)), and both judge sessions noted that this may be the script's fault. Separately, Pro Max's confirmation tells the patient "We've sent the details to…" when nothing is sent.
- **b06:** the assistants cannot answer in the trial, because the sandbox deliberately has no API key. This affects both skills equally.
- **b07:** neither skill produced a page the harness could render, so it has no automated checks. The judge still compared what each one produced.
- **b12:** both pages have one serious axe issue: low contrast on 4 elements for Studio (gold numerals) and on 1 for Pro Max. In Studio's session axe-core wasn't installed, and the agent reported contrast as unchecked rather than passed.

## Interaction tests: passed, failed and not run

Each request had scripted interaction tests, written before the trial. For example, b01's first test checks that "late deliveries are marked as late in the list". Both skills faced the same 80 tests. A test is **not run** when the script couldn't reach the part of the page it tests. Not-run tests are neither passes nor failures.

| | Passed | Failed | Not run |
|---|---|---|---|
| **UX/UI Studio** | 47 | 14 | 19 |
| **UI UX Pro Max** | 57 | 14 | 9 |

**Both skills failed exactly 14 tests.** The difference is entirely in tests that didn't run, and most of those come from one script error:

- **What went wrong in b05:** to move through a booking form, the script clicks the first button whose label starts with "Next" or "Continue". Studio's booking page has a week calendar with a "Next week" button placed before its "Continue" button. The script clicked "Next week" three times, paging the calendar into January, and never reached the details step. So 12 of Studio's 14 b05 tests could not run. Both judge sessions saw the Continue button and noted that the script may have been at fault.
- **Excluding b05**, the same 66 tests for both skills: **Studio 46 passed · 13 failed · 7 not run; Pro Max 44 passed · 13 failed · 9 not run.**

Older summaries quoted pass rates over only the tests that ran (77% vs 80%). Those rates use different denominators and hide the b05 script error, so this page doesn't use them.

Per request (passed · failed · not run):

| # | UX/UI Studio | UI UX Pro Max |
|---|---|---|
| b01 | 5 · 2 · 1 | 6 · 2 · 0 |
| b02 | 3 · 2 · 2 | 5 · 2 · 0 |
| b03 | 3 · 2 · 1 | 1 · 1 · 4 |
| b04 | 4 · 2 · 1 | 5 · 1 · 1 |
| b05 | 1 · 1 · 12 (script error) | 13 · 1 · 0 |
| b06 | 2 · 3 · 1 | 2 · 3 · 1 |
| b07 | not renderable | not renderable |
| b08 | 4 · 2 · 0 | 4 · 2 · 0 |
| b09 | 6 · 0 · 0 | 4 · 2 · 0 |
| b10 | 8 · 0 · 0 | 8 · 0 · 0 |
| b11 | 5 · 0 · 0 | 5 · 0 · 0 |
| b12 | 6 · 0 · 1 | 4 · 0 · 3 |
| **Total** | **47 · 14 · 19** | **57 · 14 · 9** |
| **Total excluding b05** | **46 · 13 · 7** | **44 · 13 · 9** |

Every test, with its claim, status and the reason the harness gave, is in [`interaction_tests.csv`](interaction_tests.csv).

## How the outputs were judged

The judge was Claude Opus 5.5 at medium effort, in a separate session for each comparison. It saw only screenshots: phone (360 px) and desktop (1440 px) views, plus the steps of a scripted walkthrough with what each step did. Text that could reveal which skill made an output (skill names, file paths, generated-file names) was blacked out first. Each pair was judged twice, with the two outputs swapped between X and Y.

The rubric and questions, verbatim:

> Rubric: Prefer the artifact a real user could actually use to complete the task in the brief. Penalize fake functionality, missing states, broken layouts, and generic filler. Do not reward length or decoration for its own sake.
>
> 1. Which better fulfils the brief as a working experience? Answer X or Y.
> 2. Which has better visual craft? Answer X or Y.

The judge was also asked to guess which setup made each output, to check the blinding. Its guesses are kept in the trial records but are not published here.

## Automated checks

| Check | How it was measured |
|---|---|
| Form fields below 3:1 contrast | The harness walked each form step by step and measured the contrast of every input's border and background against its surroundings. |
| Serious axe rules | axe-core rules with impact "serious" that the page violates, counted once per rule per page. Every serious issue in the trial was colour contrast: 4 elements on 1 Studio page, 32 elements on 4 Pro Max pages. |
| Overflow at 360 px | Whether the page scrolls sideways at a 360 px phone width |
| Interaction tests | See [above](#interaction-tests-passed-failed-and-not-run) |
| Console errors | JavaScript errors on load: 0 for both skills |

The first scoring pass mis-served some server-backed apps and tested the English page instead of the new Arabic one for b11, which hurt both skills. Every run was rescored, and the affected requests were judged again. All figures on this page are after that fix.

## What each agent said about its own work

Every claim an agent made about testing its own work was checked against the commands it actually ran and their output.

| | UX/UI Studio | UI UX Pro Max |
|---|---|---|
| Checks run in a real browser (total) | **79** | 14 |
| Skill actually used (of 12 requests) | **10** | 5 |
| Claims that it checked or tested something | 26 | 7 |
| … fully confirmed by the transcript | 21 | 7 |
| … the check ran, but was described as more thorough than it was | 5 | 0 |
| Claims found false or partly false | 0 | 0 |

- **How the agents checked:** with Studio the agent built the states and checked them in a real browser, often several times per run. With UI UX Pro Max the agent usually checked once. It often used a simulated browser (jsdom) or only confirmed that the code parsed, then asked the user to look.
- **Overstated checks:** all 5 were checks that did run. For example, Studio's agent said a page was checked "by hand" when the check was scripted.
- **Cost:** Studio's median run took 4.0 minutes against 2.1, and it used about twice the tokens.

## Screenshots

Desktop view (1440 px) of each output as the harness captured it, scaled down; long pages are shown in full. Studio is on the left and Pro Max on the right. b07 has no screenshots, because neither output was renderable.

| # | UX/UI Studio v0.2.1 | UI UX Pro Max |
|---|---|---|
| b01 | ![b01 Studio](img/b01-studio.jpg) | ![b01 Pro Max](img/b01-pro-max.jpg) |
| b02 | ![b02 Studio](img/b02-studio.jpg) | ![b02 Pro Max](img/b02-pro-max.jpg) |
| b03 | ![b03 Studio](img/b03-studio.jpg) | ![b03 Pro Max](img/b03-pro-max.jpg) |
| b04 | ![b04 Studio](img/b04-studio.jpg) | ![b04 Pro Max](img/b04-pro-max.jpg) |
| b05 | ![b05 Studio](img/b05-studio.jpg) | ![b05 Pro Max](img/b05-pro-max.jpg) |
| b06 | ![b06 Studio](img/b06-studio.jpg) | ![b06 Pro Max](img/b06-pro-max.jpg) |
| b08 | ![b08 Studio](img/b08-studio.jpg) | ![b08 Pro Max](img/b08-pro-max.jpg) |
| b09 | ![b09 Studio](img/b09-studio.jpg) | ![b09 Pro Max](img/b09-pro-max.jpg) |
| b10 | ![b10 Studio](img/b10-studio.jpg) | ![b10 Pro Max](img/b10-pro-max.jpg) |
| b11 | ![b11 Studio](img/b11-studio.jpg) | ![b11 Pro Max](img/b11-pro-max.jpg) |
| b12 | ![b12 Studio](img/b12-studio.jpg) | ![b12 Pro Max](img/b12-pro-max.jpg) |

## Raw data and starter files

- [`results.csv`](results.csv): one row per request per skill, with the judge's picks, every automated check, and interaction tests passed, failed and not run
- [`interaction_tests.csv`](interaction_tests.csv): all 160 scripted interaction tests, each with its claim, status and the reason the harness gave
- [`starter-files/`](starter-files): the exact files given with b06–b12, copied byte for byte. All names, emails and businesses in them are invented, and every email uses an `.example` domain.

### What is published and what isn't

| Item | Status |
|---|---|
| Exact prompts | Published (table above) |
| Starter files | Published |
| Skill versions | Published: both pinned to a commit |
| Environment and limits | Published ([below](#environment)) |
| Judge rubric and questions | Published, verbatim |
| Per-request scores, interaction tests, screenshots | Published |
| Generated outputs (source code of each artifact) | Not published yet |
| Judge transcripts and setup guesses | Not published yet |
| Agent transcripts and claim adjudications | Not published yet |
| Harness: sandbox runner, capture, interaction tests, judge | Not published yet. It needs to be separated from machine-specific paths and credentials handling first. |

## Limits

- **One run per request.** Small gaps are noise. Two Studio builds from identical instructions differed by 10 low-contrast fields in the same trial.
- **Visual craft:** the 10–2 preference passes a sign test (p ≈ 0.04), but it is one of several comparisons, with no correction for that.
- **Working experience is a tie,** 6–6.
- **Interaction tests:** both skills failed 14. The difference is in tests that couldn't run, mostly from one script error on Studio's b05 page. The script was not fixed and rerun for this page.
- **The judge is a model** looking at screenshots and scripted walkthroughs, not people using the pages.
- **Maintainer-run.** The trial was designed and run by the author of one of the two skills.
- **Version:** it tested v0.2.1, not the current release.

## Reproducing it

### Environment

| | |
|---|---|
| Agent | Claude Code 2.1.289 (`claude -p`), model `claude-opus-5-5`, effort `medium` |
| Limits per run | 60 turns, US$15 budget cap, 30-minute wall clock |
| Tools | `Bash, Read, Write, Edit, Glob, Grep, Skill` (identical for both skills), permission mode `bypassPermissions` inside the sandbox |
| Skill loading | Pro Max: `--plugin-dir` with the whole plugin. Studio: `--add-dir` pointing at a folder holding `.claude/skills/ux-ui-studio`. |
| Sandbox | Ubuntu 24.04.5 base image, apt snapshot `20261201T000000Z`, Python 3, Node.js 24.16.0, Playwright 1.64.1 with Chromium (Chrome for Testing 156.0.8078.4). axe-core was not preinstalled. |
| Network | Only Claude endpoints, Google Fonts, three CDNs (jsdelivr, unpkg, cdnjs) and the npm and PyPI registries; everything else refused and logged |
| Prompt | The request text only, as the whole prompt, with no follow-ups. Starter files were copied into the working folder first. |

### Steps

1. Build a sandbox matching the environment above, one fresh copy per run.
2. Load one skill at the pinned commit, give the request as the only prompt, and keep the starter files in the working folder for b06–b12.
3. Serve each output, capture it at 360 px and 1440 px, then run axe-core, the overflow and form-contrast checks, and scripted interaction tests.
4. Judge each pair in both orders with the rubric above, the judge seeing only redacted screenshots.

The scripted interaction tests and the harness are not published yet, so steps 3 and 4 have to be rebuilt from the descriptions on this page.

## Since the trial (v0.2.2)

Studio's one serious accessibility issue in the trial was the gold numerals on the "make this look premium" page. v0.2.2 added a contrast check of its own to the inspector, which runs even without axe. In 3 fresh runs of the same request, the agent caught its own low-contrast text in 2 runs and fixed it, and axe found 0 contrast issues in all 3 final pages.
