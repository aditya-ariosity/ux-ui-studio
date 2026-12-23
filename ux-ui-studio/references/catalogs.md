# Catalogs

## Licences

The catalogue data and search modules in `assets/catalog/` and the resources in `assets/toolkit/` are third-party files from UI UX Pro Max by Next Level Builder (MIT, commit `56ea9cf`), included with their licence at `assets/catalog/LICENSE` and their original author metadata. The rest of the skill (this workflow, the references, the planner, inspector, scaffold and tests) is UX/UI Studio's own.

Catalog rows are useful choices and implementation examples, not verified evidence that a style improves outcomes for a given industry. Existing product requirements override them. When reporting to the user, do not present catalogue content as your own invention. External libraries, fonts, imagery, providers, and tools retain their own licenses and availability requirements.

## Local search coverage

| Domain | Resource |
| --- | --- |
| `style` | 79 searchable styles: 50 active, 29 supplemental; nine additional deprecated rows |
| `product`, reasoning | 192 product profiles and 192 associated reasoning profiles |
| `color` | 192 role-based palettes |
| `typography` | 74 font pairings and import/configuration examples |
| `google-fonts` | 1,934 family records, scripts, weights, axes, links |
| `chart` | 25 chart-type recipes, tradeoffs, interaction, fallback, library suggestions |
| `landing` | 34 marketing composition patterns; do not use as functional-workspace architecture |
| `ux` | 119 guideline records |
| `icons` | 105 contextual icon/import records |
| `gsap` | 17 motion snippets |
| `react` | 44 performance patterns |
| `web` | 32 app-interface patterns |
| `--stack` | 1,271 records across 22 platforms/frameworks |

`studio.py catalog` reports actual stored counts; deprecated style rows are included in the storage count but filtered by search. Data is loaded from `assets/catalog/data`; the search modules are in `assets/catalog/scripts`.

## Internal toolkit

`assets/toolkit/` contains brand, token, UI-styling, graphic/logo/CIP/icon/social, banner, and slide resources. Each toolkit folder's `WORKFLOW.md` is an internal resource, not a separately installed skill. Root UX/UI Studio instructions govern scope, permissions, providers, source truth, and verification. Do not follow stale agent-specific paths or automatically install an external skill because an imported example mentions one.

`assets/fonts-web/` contains Latin WOFF2 subsets of bundled families, generated with fontTools and licensed under the SIL OFL 1.1 (license files beside them). Only families without a Reserved Font Name are subset; see its README. Every bundled TTF has its license file.

Use official documentation for current APIs. Recorded verification dates and internal confidence numbers do not replace compatibility checks or empirical evidence.
