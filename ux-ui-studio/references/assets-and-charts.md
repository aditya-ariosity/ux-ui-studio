# Sources, Assets, and Charts

## Assets

Record `Purpose | Exact subject | Source/owner | Rights | Local file | Crop/ratio | Alt-text intent | Loading/failure`. Inspect the actual image, not just a search title. Use official logos and subject-matched product/place/person imagery. Keep all essential assets project-local when the deliverable must be standalone. Do not substitute an unrelated stock photo or decorative drawing for an inspectable subject.

Use available image-generation tools for new raster assets. Keep text editable in the interface when possible. Deliver only generated files that exist. If no generation capability is available, use supplied/licensed assets or mark a necessary asset pending. Never claim an unavailable API was used.

Catalog icon records contain imports/usage. Use one coherent family, contextual accessible names, optical alignment, and proper states. Treat fonts as assets with script coverage, loading, fallbacks, and rights. The font catalog does not bundle font binaries.

## Charts

1. Establish the analytical question, metric definition, source, units, scope/timezone, comparisons, baseline, grain, freshness, and missing-data semantics.
2. Search the chart catalog and inspect official examples: [Highcharts](https://www.highcharts.com/demo), [ECharts](https://echarts.apache.org/examples/en/index.html), [Plotly](https://plotly.com/javascript/), [Chart.js](https://www.chartjs.org/docs/latest/).
3. Use the existing library or select based on chart type, volume, accessibility, interaction, export, stack, and licensing. Highcharts requires appropriate usage rights; public examples do not imply a free commercial license.
4. Fetch data from authorized first-party sources or a named public dataset. Keep chart-pattern attribution and actual data provenance separate. Never treat demo values as the user's real data.
5. Build and inspect actual charts. Check labels, scales, zero baselines for magnitude bars, long legends, direct labeling, non-color encodings, hover alternatives, keyboard access, summary, and table access. Verify filters and values against the source.

```bash
python3 "$STUDIO/scripts/studio.py" chart-spec --data values.csv --x month --y revenue --library echarts --source "<actual source>"
```

`chart-spec` preserves null as a gap and zero as a value. It emits a line-series starting configuration for ECharts, Highcharts, Chart.js, or Plotly, with an accessible table. For distributions, hierarchies, geography, funnels, and other chart types, use the catalog and official examples to construct the correct representation. This helper does not download a library, render a chart, validate metric semantics, or certify accessibility.

## State and export

Handle loading, partial/stale, empty, error, permission, source failure, and slow query. Verify exported data and images when export is requested. Never send sensitive source data to a public export service without authorization. For static scientific/publication plots, use appropriate plotting tools rather than generated imagery.
