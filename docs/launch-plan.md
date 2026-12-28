# UX/UI Studio — launch playbook

**Objective:** acquire genuine users of the skill/MCP server and turn useful adoption into voluntary GitHub stars, feedback and contributions. No paid stars, star exchanges, mass unsolicited DMs or duplicated community posts.

## Positioning

- Primary: AI-assisted frontend developers (Claude Code, Codex, Cursor and VS Code) with rough requirements or existing interfaces to repair.
- Secondary: product designers who prototype with agents, accessibility-minded builders, and agent tooling maintainers.
- Core message: **An AI agent skill that takes interfaces from rough prompts to working, browser-tested experiences.**
- Differentiator: end-to-end journey and state coverage plus measured browser inspection, with honest blocked/skipped reporting. Avoid promising automatic quality or compliance.
- Proposed GitHub About description (maintainer to apply after approval): “Open-source UX/UI agent skill + MCP server. Plan, build, repair and inspect working interfaces with real-browser checks.”
- Keep existing topics (accessibility, agent-skills, claude-code, claude-skills, codex, design-system, frontend, playwright, ui-design, ux-design); consider adding mcp, mcp-server, artificial-intelligence, ai-agents, ui-ux, frontend-development. Only use accurate topics. Set website URL to a published demo/docs page after it exists; no repository settings are changed by this PR.
- Attribution: third-party catalogue/toolkit files originate from UI UX Pro Max and retain their licences; differentiate Studio's original workflow, planner, inspector and scaffold rather than claiming all data as original.

## Launch gates (before broad distribution)

- [ ] Merge reviewed README only after maintainer approval; test links and first-time installation on a clean supported host with skill + MCP separately.
- [ ] Capture real demo using [storyboard](demo-storyboard.md); link poster/clip after files exist.
- [ ] Verify PyPI package, registry, Glama listing and per-client config (the repo includes glama.json; listing status is separate).
- [x] Publish the historical benchmark evidence: prompts, starter files, pinned versions, environment, rubric, per-request results, screenshots and CSVs are on the [benchmark page](benchmark/README.md). Still to publish: generated outputs, transcripts and the harness.
- [ ] Pin repository on personal profile; upload a social preview; add a short contribution/issue guide, enable discussions only if maintainable.
- [ ] Snapshot GitHub Insights traffic, clones, stars, forks, release counts and PyPI downloads before launch.

## Channel-by-channel distribution

| Priority | Channel and link | Content / action | Success signal |
|---|---|---|---|
| P0 | [Official MCP Registry](https://registry.modelcontextprotocol.io/) and [PyPI](https://pypi.org/project/ux-ui-studio-mcp/) | Confirm entry, install metadata and version; keep release links consistent. | Successful fresh installs |
| P0 | [Glama](https://glama.ai/mcp/servers) | Verify maintainer and listing; add accurate screenshots/instructions if supported. | Referral traffic, tool feedback |
| P0 | [LinkedIn](https://www.linkedin.com/) | Post a real design-agent run with a specific problem and measured correction; personal design background makes it credible. | Relevant clicks, comments, trials |
| P1 | [r/ClaudeAI](https://www.reddit.com/r/ClaudeAI/), [r/mcp](https://www.reddit.com/r/mcp/), [r/webdev](https://www.reddit.com/r/webdev/) | Check community rules and use the allowed self-promotion thread/flair. Tailor to the audience; lead with a useful finding and ask for specific feedback. | Quality discussion, issue reports |
| P1 | [Show HN](https://news.ycombinator.com/show) | Post when a stranger can try it immediately; explain trade-offs and how to reproduce. Follow Show HN guidelines. | Feedback, qualified visits |
| P1 | Agent skill collections / [GitHub discovery](https://github.com/topics/agent-skills) | Locate active relevant curated lists, read contribution requirements, submit a focused PR if eligible. | Accepted listing and referrals |
| P2 | [DEV Community](https://dev.to/) | Tutorial: how to inspect AI-generated interfaces with a reproducible example and explain blocked checks. | Tutorial visits, installs |
| P2 | [Ariosity](https://ariosity.com/) | Add an open-source project page with real demo and repo link once the portfolio page is live. | Portfolio-to-repo clicks |

Channel availability and submission/self-promotion rules must be checked before posting. No submissions or messages have been sent.

## First 30 days (3–5 hours/week)

| Week | Work | Deliverable |
|---|---|---|
| 1 | README + installation smoke tests, beta with 5–10 consenting relevant users, capture baseline and demo | Ready-to-share repository, first feedback |
| 2 | Publish one LinkedIn post, one allowed community post; validate registry/directory presence | Measured launch and feedback |
| 3 | Write a short technical tutorial and submit one qualifying curated-list entry; fix onboarding friction | One useful tutorial and improved install docs |
| 4 | Publish release/update only if meaningful, Share a second demo or repair case; review referral and adoption signals | Learning report and prioritized backlog |

Days 31–60: address the top installation and workflow failures; publish two useful demonstrations/tutorials per month; seek feedback from real users who opt in. Days 61–90: publish a reproducible follow-up benchmark if ready; expand to another relevant directory/community only if results justify it. Keep responding to issues and maintain release notes.

## Draft launch copy (publish only after demo capture and validation)

**LinkedIn:** “AI-generated UIs often look finished before they actually work. I built UX/UI Studio, an open-source skill and MCP server that gives coding agents a design workflow, including journeys, states and browser inspection. The interesting part is what happens after the first render: what breaks, what gets fixed, and what couldn't be checked. Try it on a real project and tell me where it falls short. https://github.com/aditya-ariosity/ux-ui-studio”

**Show HN title:** “Show HN: UX/UI Studio – an agent skill for building and inspecting interfaces”

**Developer tutorial:** “How to inspect the interface your AI coding agent just built — with a real browser, not just a successful compile.”

Avoid using benchmark wins as clickbait. If citing the trial, state version, 12 prompts, model judging, tied working-experience preference, equal interaction-test failures (14 each) and resource cost, plus evidence status.

## Measurement

Record weekly snapshots in a private tracker; GitHub's traffic history is short, so export regularly. Do not commit private traffic or identities to the public repo without approval.

- **Reach:** repo views, unique visitors, referrers, posts published.
- **Intent:** unique clones, release asset downloads, PyPI downloads (downloads are not unique users and may include automation).
- **Adoption:** voluntarily reported successful installations, useful issue reports, returning testers, external contributors.
- **Advocacy:** net new stars, forks, organic mentions.
- **Directional conversion:** new stars / unique visitors over the same period (not an exact funnel; users aren't linked and can arrive through different paths). Compare 14-day pre/post windows, subtract net star baseline, track source/date and annotate releases.
- Maintain a simple log: date, channel, post URL, audience, visits, unique clones, downloads, net stars, useful feedback, owner, follow-up. Mark unavailable as N/A; don't substitute zeros.

Decision rules: if reach is low, improve targeted distribution. If reach is high but clones/downloads and feedback are low, revise demo, positioning and install UX. If trials fail, fix the product rather than promoting harder. Illustrative first-month targets (not forecasts): 10 meaningful installation/usage feedback reports, 3 actionable issues, and 25 genuine net new stars; reset after measuring baseline.

[Back to repository](../README.md)
