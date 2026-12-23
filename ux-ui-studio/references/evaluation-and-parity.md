# Evaluation and Feature Parity

## Included surface

The package includes core catalog domains and all 22 stack datasets, search and three design dials, master/page persistence, brand/token/component resources, charts, motion, icons, font catalogs, banner/social/logo/CIP workflows, presentation resources, and browser inspection support. These workflows are available through one skill. External execution still depends on the host's available tools, packages, credentials, and permissions.

## Deliberate improvements

1. Interpret incomplete requests and infer reversible scope before asking routine design questions.
2. Classify the requested artifact before applying product/style catalogs.
3. Keep working-app composition separate from marketing compositions.
4. Resolve values into a reusable visual contract with source precedence.
5. Preserve masters and explicit page overrides across sessions.
6. Cover the user journey, feedback, recovery, and retained state.
7. Connect assets and charts to source contracts and truthful integration status.
8. Use implementation recipes and the existing stack rather than advice alone.
9. Record executed versus blocked verification without false passes.
10. Evaluate resulting artifacts and held-out behavior separately from instruction-review scores.

These are implemented mechanisms and workflow goals, not proof of a tenfold performance gain.

## Gates

- Validate structure, relative paths, datasets, and CLI behavior.
- Test incomplete, ambiguous, negative, and existing-project requests.
- Check specific failure cases: dashboard -> marketing confusion, ignored brand/theme, Arabic font support, stale/zero conflation, overwrite, traversal, missing data, and unavailable browser.
- Forward-test realistic builds in fresh sessions without leaking expected results.
- Compare the same model, brief, assets/data, tools, and budget across no-skill, baseline, and candidate conditions.
- Capture actual states/screens and use independent craft and task judgments. Do not treat a retrieval hit, token file, unit test, or automated accessibility check as a final UI-quality score.

Promote a release only with the verification status and unresolved limitations stated. Expand the corpus from observed failures rather than row-count targets.

## Recorded evidence (v0.2.0)

`assets/validation/preview-status.json` is the current record; `inspection-sweep.json` holds per-target results. What was executed:

- 33 regression tests, including negative controls: a page with an unavailable font, an action hidden in a horizontal scroller, and a no-op state hook must produce findings. That test fails against the v0.1.0 inspector and passes against v0.2.0.
- A browser sweep of both examples and a scaffold for each of the 14 artifact recipes in light and dark themes at 360, 768, and 1440 px, with axe-core: 0 axe violations, 0 page-overflow runs. Fonts hosted on Google were unreachable in the test environment and are reported as unavailable, not as loaded.
- Classifier: a 30-prompt held-out set written after tuning scored 29/30 (v0.1.0: 18/30; 3 of those prompts target the new `content-site` recipe).

This evidence supports those tested behaviours on one Chromium engine. It does not establish visual quality, superiority over a competing skill, behaviour on native stacks, or WCAG conformance. No matched end-to-end comparison against UI UX Pro Max has been run; until one is, make no comparative quality claim.
