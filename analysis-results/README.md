# `analysis-results/` — index

Downstream analyses that consume the usage metadata and schema data in
`generated-usage-metadata/` to produce a specific manuscript table or figure. Each subfolder has
its own README with the script(s) to run, inputs, and outputs.

- `rarefaction/` — Table 6, Figure 4
- `frequency-distribution/` — frequency-distribution figure (`fig:l6`)
- `concentration/` — Tables 7, 13
- `bio2rdf-2013-organic/` — 2013-era Bio2RDF organic queries: coverage and 2013 vs. 2019 at equal effort (§sec:bio2013; see also
  `generated-usage-metadata/bio2rdf-schema-release2/` for the version-matched robustness check)
- `wikidata-classvalue/` — class-position vs. value-position (`tab:classvalue`)
- `wikidata-class-validation/` — validity of the extracted Wikidata classes (§4.7.2)
- `wikidata-subproperty/` — check on the subproperties of `P279` (parent taxon, `P171`; `sec:subproperty`)
- `usage-patterns/` — Tables 14–16 (statistical tests, top-10 frequent types) and the top-50 overlaps
- `wikidata-mismatch/` — class size vs. class usage figure (`fig:mismatch`)
- `wikidata-domains/` — instances and class usage per domain (`tab:domains`)
- `bio2rdf-classvalue/` — Bio2RDF organic log2019: class position vs. value position of used types (`tab:generality`)
- `dbpedia-schema/` — DBpedia class position vs. value position (`tab:generality`) and class size vs. class usage
- `wikidata-closure/` — explicit vs. P279-closure class usage (`sec:Explicit_result`)
- `wikidata-utility/` — Tables 18–20 (utility ranking) and the bootstrap confidence intervals
- `wikidata-temporal/` — equal-length intervals (`sec:equalintervals`, `tab:temporaltraj`)
- `wikidata-example-queries/` — effect of example queries (`sec:examplecon`)
- `adoption/` — adoption of newly introduced predicates (`sec:adoption`)
- `query-signatures/` — predicate contexts of queried classes (`sec:templates`) and composition of Bio2RDF organic log2019
- `wikidata-coverage/` — Wikidata parsing counts and used schema elements (`tab:1`, `tab:2`, `tab:4`, `tab:5`)
- `schema-usage-graph/` — Bio2RDF schema usage graph (`fig:l5`), static and interactive
- `bio2rdf-preprocessing/` — Bio2RDF parsing counts and used schema elements, 2013 and 2019 (`tab:1`, `tab:2`, `tab:4`, `tab:5`)

## Not regenerable on every machine

`wd_temporal.py` and `wd_decontaminate.py` (results in `wikidata-temporal/` and
`wikidata-example-queries/`) and `template_linkage.py` (results in `query-signatures/`; all in `KG-Usage-analysis/`) need Wikidata log intervals or the
Bio2RDF 2019 log beyond what's kept locally by default — see `REPRODUCIBILITY.md` for the full
input-data list and sources.
