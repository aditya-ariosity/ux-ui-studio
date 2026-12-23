# Third-party notices

UX/UI Studio's own workflow, references and code are original and MIT-licensed (see [LICENSE](LICENSE)). The skill folder also includes the third-party files below, with their licence files and author metadata kept as their licences require.

| Path | Source | Licence |
|---|---|---|
| `ux-ui-studio/assets/catalog/` (data and search modules) | [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) by Next Level Builder, commit `56ea9cf` | MIT, `assets/catalog/LICENSE` |
| `ux-ui-studio/assets/toolkit/` (brand, design, design-system, banner, slides resources) | UI UX Pro Max repository (author metadata: claudekit) | MIT. Most `WORKFLOW.md` files state it; `brand/` and `slides/` have no licence line and fall under that repository's MIT licence |
| `ux-ui-studio/assets/toolkit/ui-styling/` | UI UX Pro Max repository (metadata: claudekit) | Ships an Apache-2.0 `LICENSE.txt`; its `WORKFLOW.md` front matter says MIT. Both are kept unchanged |
| `ux-ui-studio/assets/toolkit/ui-styling/canvas-fonts/` | Google Fonts families (various authors) | SIL Open Font License 1.1, with each `*-OFL.txt` beside its font |
| `ux-ui-studio/assets/fonts-web/`, `assets/examples/*/` fonts | Bricolage Grotesque, Instrument Sans, Instrument Serif, Outfit, Work Sans, Young Serif | SIL OFL 1.1. Latin WOFF2 subsets made with fontTools, only for families without a Reserved Font Name |
| `ux-ui-studio/assets/catalog/data/google-fonts.csv` | Google Fonts metadata | Each family's licence is recorded in `google-font-licenses.json` |

Changes to these files are limited to renaming internal `SKILL.md` files to `WORKFLOW.md`, one fix in `html-token-validator.py`, and two added OFL licence files (listed in `ux-ui-studio/assets/manifest.json`).

Libraries, services, fonts and imagery that the skill *recommends* (but does not bundle) keep their own licences and terms of use.
