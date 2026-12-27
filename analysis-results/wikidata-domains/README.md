# Wikidata domains: instances vs. class usage per domain

**Purpose.** Produces the domain table (`tab:domains`): each domain's share of all instances in
the 2017 KG, and its share of class usage in Wikidata organic-int1 log2017_kg2017 and Wikidata
robotic-int1 log2017_kg2017 (the same period, interval 1, 12 June – 9 July 2017). Class usage is
the number of unique queries that use a class in class position (object of `P31`/`P279`, or
subject of a path that starts with `P279`; property paths included). Domains are represented by manually selected general classes (anchors).
Each class gets the domain of its nearest anchor in the `P279` hierarchy (fewest subclass-of
links); when anchors of several domains are equally near, the class is split equally between
them. A sensitivity check shows how the table depends on these choices.

**Run** (from the repo root):
```
# 1. class-position usage per class (needs the interval-1 logs and the sparqljs worker)
python KG-Usage-analysis/wd_classvalue.py organic_int1   # -> out/wd_classpos_organic_int1_used.csv
python KG-Usage-analysis/wd_classvalue.py robotic2017    # -> out/wd_classpos_robotic2017_used.csv
# 2. domain table and sensitivity check (copies of the step-1 files are in this folder)
D=analysis-results/wikidata-domains
python KG-Usage-analysis/wd_domains.py $D/wd_classpos_organic_int1_used.csv $D/wd_classpos_robotic2017_used.csv > $D/domain_table.txt
python KG-Usage-analysis/wd_domains_sensitivity.py $D/wd_classpos_organic_int1_used.csv $D/wd_classpos_robotic2017_used.csv
```

**Input.**
- Step 1: `data/logs/wikidata/int1_2017_organic.tsv.gz` (organic) and
  `data/logs/wikidata/int1_2017_all.tsv.gz` (robotic rows only); `types_2017.txt`.
- Step 2: `wd_classpos_organic_int1_used.csv`, `wd_classpos_robotic2017_used.csv` (this folder);
  `generated-usage-metadata/wikidata-schema/p279_edges_2017.tsv` (not in git; produced by
  `KG-Schema-extractors/wd_p279_edges.py` from the 2017 dump);
  `generated-usage-metadata/wikidata-supply/instances_per_class_2017.csv`.

**Output.**
- `wd_classpos_organic_int1_used.csv`, `wd_classpos_robotic2017_used.csv`: class, number of
  unique queries using it in class position.
- `domain_table.txt`: the domain table (classes, instances, organic and robotic usage per domain).
- `domain_anchors.csv`: domain, anchor QID, English label in the 2017 KG (the labels are kept in
  `wd_domains.py`; some differ from today's, e.g. Q1190554 "event", now "occurrence").
- `domain_sensitivity.txt`: domain shares with ties split (as in the table), ties given to the
  first or last tied domain, without the anchor *work* (Q386724), and, for comparison, the
  earlier priority rule; plus a leave-one-out test (each anchor removed in turn: the largest
  change per domain, and every anchor whose removal moves a share by more than 1 point).
