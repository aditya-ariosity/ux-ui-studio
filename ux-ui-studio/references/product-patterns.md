# Product Behavior Patterns

## Dashboards and data tools

Start with `Decision | Signal | Comparison | Grain | Freshness | Action | Failure cost`. Establish scope and data state, actionable exceptions, core comparisons, causes, and records. Define metric units, denominators, ordering, timestamps, missing/stale semantics, and source access. Keep filter and drilldown context on return. Use tables for exact lookup/action and charts for patterns; do not represent every metric as a card.

## AI products and agents

Distinguish suggestion, drafting, recommendation, and execution. Resolve `Task | AI role | Source | Failure | Consequence | Human control | Escalation`. Provide context scope, provenance, output distinction, compare/diff, edit, accept/reject, retry, undo, and non-AI fallback. Preserve original content. Preview exact changes before consequential execution. Do not invent confidence percentages or backend guarantees. Show uncertainty that changes the decision. Without a model, key or network, still answer from the supplied material by local search, labelled as such; "not configured" is not an outcome. Keep a human route visible throughout and repeat it whenever the assistant cannot answer. Handle partial generation, source conflict, permission denial, tool failure, cancellation, and compensation.

## Forms, transactions, commerce

Use visible labels, appropriate input types, retained values, inline errors, a linked error summary when needed, review, repeat-submission prevention, status, safe retry, and confirmation. Show actual product imagery, options, availability, complete costs, and source-dependent policies when supplied. Local demo submission must not claim a real booking/order/payment, or that an email or text was sent; say what would happen and that this is a demo. A call to action must reach the step it names: if the page says "Book", build the booking step. Give each step one forward control and label calendar or list pagers specifically ("Later dates"), so they are not mistaken for it. Missing policy is an open product decision; it does not prevent implementing ordinary reversible visual choices.

## Expert tools

Open on a usable canvas or document, not on a welcome screen; keep templates, samples and past files one step away. Preserve selection, object identity, history, precise values, shortcuts, direct manipulation, and edit/interaction modes. Keep control panels compact and predictable. Use deliberate density and stable baselines. Check zoom/pan, collapsed panels, large values, undo/redo, import failure, and recovery.

## Institutional and public-service experiences

Preserve authoritative identity, findability, audience needs, governance, records/publications, language, document access, dates, and contact routes. Use supplied content as the authority. Support search, detail, downloads, empty/error states, and accessible navigation. Avoid fabricated claims or imposing startup marketing sections on institutional needs.

## Content sites, documentation, and help centers

Optimize for arrival from search, scanning, and reading. Provide search with no-result recovery, topic browsing, a readable measure (about 60-75 characters), heading anchors and a table of contents for long pages, last-updated dates, related content, and stable URLs. Code blocks need copy controls and horizontal scrolling without page overflow. Do not put a marketing hero above every article.

## Mobile and native

Use platform navigation, target sizes/units, safe areas, keyboard avoidance, gestures with alternatives, appropriate back behavior, deep links, offline state, dynamic type, and permissions. Detect the actual framework and use its adapter. A mobile-width web prototype is not a compiled native app.

## Review mode

Inspect before diagnosing. Report evidence, affected user/task, consequence, cause, minimal correction, and observable acceptance. Label untested risk separately. Severity follows impact and recurrence; aesthetic preference is not automatically a usability defect. Preserve strengths and deliberate variation.

## Handoff

Map actual tokens/components to anatomy, variants, content/data, interactions, states, responsiveness, semantics, events, ownership, and acceptance. Use flexible layout constraints and real fixtures. Do not invent backend contracts or analytics permissions.
