# DBpedia: class position vs. value position, and class size vs. class usage

**Purpose.** DBpedia is a third KG (OWL-style schema like Bio2RDF, broad like Wikidata). This
folder produces the DBpedia numbers in the Class Size and Class Usage section and in
`tab:generality`: which `dbo:` classes are used in class position (object of `rdf:type` or
`rdfs:subClassOf`, including property paths, or subject of a path that starts with
`rdfs:subClassOf`) and which only as values; and how class
usage relates to class size. Class usage is counted once per unique query, as for Wikidata;
the count per execution is also reported.

**Run** (from the repo root):
```
# 1. query log (one line per query execution; ~2-4 h)
python3 KG-Schema-extractors/dbpedia_lsq_extract.py data/logs/dbpedia/dbpedia_texts.txt
# 2. analysis (needs Node + sparqljs, worker classvalue_worker_dbo.js in ~/.local/sparqljs-worker/)
python3 KG-Usage-analysis/dbpedia_analysis.py data/logs/dbpedia/dbpedia_texts.txt > analysis-results/dbpedia-schema/dbpedia_analysis.log
```
Step 2 saves the parse results to `out/dbpedia_parsed.jsonl.gz` and reuses them on later runs
(minutes instead of a full parse); delete that file to parse again.

**Input.**
- `data/logs/dbpedia/dbpedia_texts.txt` (1.7 GB, not in git): DBpedia query texts from the LSQ
  2.0 endpoint, one line per recorded execution (6,535,500 lines, 4,205,038 unique texts).
- `classes.txt`, `predicates.txt` (this folder): the 790 `dbo:` classes and 3,024 `dbo:`
  predicates.
- `instances_per_class.csv` (this folder): instances per `dbo:` class.
  (Both schema files were added in commit `57ab8be`; the code that extracted them is not in
  the repo.)

**Output.**
- `dbpedia_analysis.log`: coverage; class-position vs. value-only classes (722 referenced,
  682 in class position, 40 value-only); top classes by unique queries and by executions;
  largest classes never used in class position; class size vs. class usage (share of classes
  never used and their share of instances, how many of the 10/25/100 largest classes are used,
  Spearman correlation).
- `dbpedia_classpos_used.csv`: one row per class used in class position: class, unique
  queries, executions, instances.
- `out/dbpedia_parsed.jsonl.gz` (not in git; kept on the server): parser output per unique
  query text with its number of executions.
