# `analysis-results/` — index

Downstream analyses that consume the usage metadata and schema data in
`generated-usage-metadata/` to produce a specific manuscript table or figure. Each subfolder has
its own README with the script(s) to run, inputs, and outputs.

- `rarefaction/` — Table 6, Figure 4
- `concentration/` — Tables 7, 13
- `bio2rdf-2013-organic/` — Table 8, 2013-era Bio2RDF (see also
  `generated-usage-metadata/bio2rdf-schema-release2/` for the version-matched robustness check)
- `wikidata-classvalue/` — Table 10 (class-position vs. value-position)
- `wikidata-subproperty/` — §4.7.2 check on the subproperties of `P279` (parent taxon, `P171`)
- `usage-patterns/` — Tables 14–16 (statistical tests, top-10 frequent types) and the top-50 overlaps
- `wikidata-mismatch/` — Figure 5, domain content–demand table
- `dbpedia-schema/` — Table 12 (DBpedia generality comparison)
- `wikidata-closure/` — P279-closure bound (Discussion limitations)
- `wikidata-utility/` — Tables 18–20 (utility ranking)

## Not regenerable on every machine

`adoption_dynamics.py`, `wd_temporal.py`, `wd_decontaminate.py`, and `template_linkage.py` (all
in `KG-Usage-analysis/`, no dedicated result folder here) need Wikidata log intervals or the
Bio2RDF 2019 log beyond what's kept locally by default — see `REPRODUCIBILITY.md` for the full
input-data list and sources.
