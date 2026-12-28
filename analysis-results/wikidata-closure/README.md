# Wikidata P279 closure: explicit vs. closure-based class usage

**Purpose.** Produces the numbers in the closure paragraph (`sec:Explicit_result`): how many
classes would count as used if every class reachable through a `wdt:P279*` (or
`wdt:P31/wdt:P279*`) path in a query counted, compared with the classes named in the queries.
Scope: Wikidata organic-int1 log2017_kg2017. An *anchor* is the class at the end of such a path;
the closure of an anchor is the anchor plus all its subclasses in the 2017 KG. A greedy selection
shows how few anchors are needed to reach the closure (one query anchored at *entity* reaches
most of it).

**Run** (from the repo root):
```
python KG-Schema-extractors/wd_p279_edges.py      # once: P279 edges from the 2017 dump (~7 h)
python KG-Usage-analysis/wd_closure_queries.py    # -> out/wd_closure_*; copied to this folder
python KG-Usage-analysis/wd_property_paths.py     # property-path shares; console -> wd_property_paths.log
```

**Input.**
- `data/logs/wikidata/int1_2017_organic.tsv.gz` (organic interval-1 log; needs Node + sparqljs);
  for `wd_property_paths.py` also `int7_2018_organic.tsv.gz` and worker `pathcount_worker.js`.
- `generated-usage-metadata/wikidata-schema/p279_edges_2017.tsv` (not in git; from the 2017
  dump `data/kg/wikidata-20170821-all-BETA.ttl.gz`), `types_2017.txt`.
- `wd_organic_int1_2017_used.csv` (this folder): types used in any position in the same log
  (output of `wd_coverage.py organic2017`), to count closure classes not used in any query.

**Output.**
- `wd_closure_bound_summary.txt`: anchors, closure size, classes in the closure not used in any
  query, schema coverage with and without the closure, the greedy selection, hierarchy check.
- `wd_closure_anchor_queries.tsv`: one row per greedy step: anchor, classes added, cumulative
  classes, one example query.
- `wd_property_paths.log`: share of valid queries with any property path and with a `*`/`+`
  path, Wikidata organic-int1 log2017 and organic-int7 log2018 (property-path paragraph of
  `sec:Explicit_result`).
