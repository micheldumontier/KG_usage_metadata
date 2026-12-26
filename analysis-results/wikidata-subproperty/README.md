# Wikidata: subproperties of `P279` (subclass of)

**Purpose.** Checks whether identifying Wikidata classes through `wdt:P31`/`wdt:P279` only, without following the declared subproperties of `P279`, affects the results. Feeds the last paragraph of the class/value section (`sec:subproperty`, inside `sec:valuepos`) and the reply to Reviewer 2, comment 2.1(iv).

**Run.**
```
python KG-Usage-analysis/wd_p279_subproperty_check.py
```

**Input.**
- `data/kg/wikidata-20170821-all-BETA.ttl.gz` (2017 dump; the step-1 grep takes ~12 min and is cached in `data/kg/p171_scan_2017.txt`)
- `data/logs/wikidata/int1_2017_organic.tsv.gz` (organic interval-1 log)
- `generated-usage-metadata/wikidata-schema/{types,preds}_2017.txt`
- `Schema-coverage-method/sparqljs-worker/classvalue_worker_p171.js` (needs `sparqljs` from `~/.local/sparqljs-worker/node_modules`)

**Output.**
- `results.txt`: declared subproperties of `P279` in the 2017 dump, candidate-class counts, query usage of `P31`/`P279`/`P171`, the class/value split with and without `P171`, and the coverage change
- `p171_new_classes_2017.txt`: the 227,226 objects of `P171` not already in the 2017 type set
