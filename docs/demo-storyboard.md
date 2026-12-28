# Demo production brief

Goal: let a first-time visitor understand the difference between design generation and verified delivery in 60 seconds. This is a shooting plan, not a completed demo or a claim that the run has occurred.

## Primary demo — one real request, one real result

Record a clean sandbox with a pinned skill/package release, known agent/model and Node/Playwright/Chromium installed. Use synthetic sample data only. Record the full run and keep an unedited recording/log; edit the short version for pace, not to conceal failures. If the agent generates a different UI than the existing bundled dispatch example, show its actual result. Do not silently replace the output with a hand-designed mockup.

| Time | Visual / action | On-screen copy / narration |
|---|---|---|
| 00–05 | Real prompt on screen: build a courier dispatch dashboard to find late deliveries and review a route. | “A rough prompt. A complete journey.” |
| 05–12 | Show the agent invoking Studio and the plan: route list → details → review feedback; zoom into the actual token and state decisions. | “Plan the job, not just the page.” |
| 12–22 | Show the agent scaffold/build; cut to the actual rendered dashboard. Label any time compression. | “Build the interface and its states.” |
| 22–33 | Filter delayed routes, open route details, mark a route reviewed, show resulting feedback. Test an empty search and reset it. | “A working flow, not a screenshot.” |
| 33–43 | Show desktop and 360 px views, then actual inspector output at the widths tested. | “Inspect what actually renders.” |
| 43–53 | Highlight one real detected issue, show the exact fix and re-run the same check. If no finding exists, demonstrate a clearly labelled intentional defect in a separate test fixture or show the recorded checks without inventing one. | “Measure. Correct. Re-check.” |
| 53–60 | Show final status, including unexecuted checks, version and installation link. | “UX/UI Studio • open source • try it on GitHub.” |

## Capture list

- One uninterrupted full-run recording; retain agent commands, actual version, elapsed time, raw inspection JSON and screenshot timestamps.
- Desktop 1440 px, tablet 768 px and phone 360 px. Capture transitions, not only screens. Show whether state tests actually ran.
- Separate 8–12 second looping clip of the route interaction for README, with a static poster if animation is disabled. Use readable text; no tiny terminal/video text.
- 16:9 captioned 60-second video for LinkedIn, Reddit and launch page; a short text transcript for accessibility.
- 1280×640 social-preview image: one real output screenshot, product name, short line “From rough prompt to inspected UI”; avoid claims of superiority, badges or invented scores.

## Acceptance gate

- Every image is an actual example or recorded output; label existing examples vs fresh agent output.
- No client assets, secrets, user information or confidential logs. No staged metrics. Never say “accessible” or “all checks pass” if the evidence is partial.
- Include exact prompt, model/agent, skill version, browser environment, install link and known limits in the demo caption.
- Export poster and optimized clip to a future `docs/media/` folder; link in README only once the files actually exist. Test rendering on GitHub in dark/light mode and mobile.

## Optional second clip

Use an existing intentionally flawed synthetic checkout fixture: reproduce a broken mobile interaction, perform a narrow repair, then run the same browser check. This reaches frontend developers who already have a codebase. Distinguish the original defect from any injected negative-control defect.

[Back to repository](../README.md)
