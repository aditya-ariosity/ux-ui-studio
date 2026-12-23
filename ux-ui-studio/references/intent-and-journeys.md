# Interpret Intent and Complete the Journey

Read existing files before asking questions. A rough prompt is an input to interpret, not a reason to outsource the design brief back to the user.

## Request expansion

For "build me a CRM", infer a bounded prototype with records, search/filter, detail, create/edit, validation, save feedback, and return preserving scope. State that prototype scope briefly and build it. Do not claim email or backend integration unless connected and tested.

For "make this dashboard good", inspect its real decisions, data, hierarchy, states, and system. Preserve useful dense comparisons; improve the requested surface. Do not create its marketing website.

For "make this look premium", inspect the subject, existing branding, actual media, composition, type hierarchy, alignment, and surfaces. Choose a coherent direction and implement it. Do not substitute a list of aesthetic adjectives or ask the user for every token.

For "an app for tourists", choose a reasonable first journey such as discover -> inspect place -> save -> plan -> edit -> confirm. Expand only as needed for the requested scope. Location, camera, or payment permissions remain real integration boundaries.

For an unclear pronoun such as "fix this" with no artifact available, ask for the missing artifact; a script cannot invent the intended interface.

## Minimal clarification rule

Ask for a consequential missing value: regulated eligibility, a destination the user has not identified, required brand identity when exact replication is requested, permission for real external transactions, or an unavailable source file. Infer ordinary layout, naming, reversible prototype state, and styling choices. Record assumptions outside the product UI.

## Classify by the requested surface

| Surface | Main structure | Common wrong default |
| --- | --- | --- |
| Operational/analytical tool | scope, signals, comparisons, records, detail, action | hero, testimonials, contact sales |
| AI workspace | context, input, evidence, proposal, review, bounded execution | chat bubble plus a send button |
| Expert editor | objects, selection, canvas, inspector, history | oversized cards and wasted work area |
| Institutional site | identity, audience needs, mandate/services, publications, contact | benefits/CTA funnel only |
| Content site (blog, docs, help center) | navigation, search, reading view, table of contents, related content | marketing hero above every article |
| Commerce | product evidence, options, availability, totals, purchase/recovery | generic feature grid |
| Transaction | input, validation, review, status, confirmation/recovery | decorative form with fake submit |
| Mobile/native | current task, appropriate navigation, detail, safe areas | scaled desktop page |
| Marketing | literal offer, real subject media, value/proof, conversion | abstract visual with no inspectable subject |

The planner is lexical and deliberately transparent. It returns a confidence and a runner-up; treat `low` as "this may span two surfaces" and `none` as "classify it yourself". It cannot read non-Latin requests or infer unseen project decisions. Correct it using the brief and observed app.

## Journey acceptance

Each major control needs a meaningful result, state feedback, recovery, and a return path. Use local state and explicit samples for prototypes. Preserve search, selection, inputs, and scroll where appropriate. Distinguish disabled, pending, failure, success, stale, and zero.

Read only relevant internal modules. Keep a compact decision record so later pages preserve the same product model and visual system.
