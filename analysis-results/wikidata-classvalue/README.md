# Wikidata class position vs. value position (Table `tab:classvalue`)

**Purpose.** Classifies each type used in Wikidata organic-full log2017_kg2017 and Wikidata
robotic-int1 log2017_kg2017 as class-position (object of `wdt:P31`/`wdt:P279`, or subject of a path that
starts with `wdt:P279`; property paths included) or value-only. Also writes the class-position usage per class (unique queries) used
by the class size and domain analyses.

**Run** (from the repo root; server, needs Node + sparqljs):
```
python KG-Usage-analysis/wd_classvalue.py organic2017 > analysis-results/wikidata-classvalue/wd_classvalue_organic2017.log
python KG-Usage-analysis/wd_classvalue.py robotic2017 > analysis-results/wikidata-classvalue/wd_classvalue_robotic2017.log
```

**Input.** The 7 organic 2017 interval logs (`data/logs/wikidata/*_organic.tsv.gz`) and
`int1_2017_all.tsv.gz` (robotic rows); `generated-usage-metadata/wikidata-schema/types_2017.txt`.

**Output.**
- `wd_classvalue_organic2017.log`, `wd_classvalue_robotic2017.log` (this folder): used types,
  class-position and value-only counts, reference counts (weighted by query executions).
- `out/wd_classpos_<src>_used.csv`: class-position usage per class; copies are in
  `../wikidata-mismatch/` (organic) and `../wikidata-domains/` (robotic; organic-int1 from
  `wd_classvalue.py organic_int1`).
