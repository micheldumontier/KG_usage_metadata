# Effect of Wikidata example queries (`sec:examplecon`)

Matches the organic Wikidata log against the Wikidata Query Service example set of
2017-06-30 and measures how much of the log consists of verbatim example queries, and how
removing them changes the used-type count, the most frequently used types, and the usage of
*female* and *male*.

Run: `python3 KG-Usage-analysis/wd_decontaminate.py`

Input: the seven organic interval logs in `data/logs/wikidata/` (see `REPRODUCIBILITY.md`),
`generated-usage-metadata/wdqs-examples/examples_2017_fp.ndjson`

Output (this folder): `wd_decontaminate.log` — share of example queries, top types before and
after removal, *female*/*male* counts, used-type count before and after.
