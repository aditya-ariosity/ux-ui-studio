# Web font subsets

Latin and Latin Extended-A/B subsets, WOFF2, upright weights only, used by `scripts/prototype.py` so scaffolds embed fonts offline at about 25 KB per weight.

Generated with fontTools `pyftsubset` from the TTFs in `assets/toolkit/ui-styling/canvas-fonts`. Each family is licensed under the SIL Open Font License 1.1; its license file is beside the fonts. Under the OFL a subset is a Modified Version, so only families without a Reserved Font Name are subset here. Families with a Reserved Font Name (for example Lora, IBM Plex) are embedded only from their unmodified files.

Unicode range: U+0000-00FF, U+0100-024F, common punctuation, U+20AC, U+2122, arrows, U+2212. Text outside that range falls back to the next family in the stack.
