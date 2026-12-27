# Wikidata class size vs. class usage (Figure `fig:mismatch`)

**Purpose.** Produces the figure and numbers in the Class Size and Class Usage section
(`sec:Qdemandsec`): for every class, its size (instances in the 2017 KG) against its usage (number
of unique queries in Wikidata organic-full log2017_kg2017 that use it in class position: object
of `P31`/`P279`, or subject of a path that starts with `P279`; property paths included). Reports the share of schema types never used in class
position and the share of instances they hold, the Spearman correlation between size and usage,
and example classes. The domain table of the same section is in `../wikidata-domains/`.

**Run** (from the repo root):
```
# 1. class-position usage per class (server; needs all 7 organic 2017 interval logs)
python KG-Usage-analysis/wd_classvalue.py organic2017   # -> out/wd_classpos_organic2017_used.csv (copy in this folder)
# 2. figure and statistics
python KG-Usage-analysis/wd_mismatch.py 2017 analysis-results/wikidata-mismatch/wd_classpos_organic2017_used.csv > analysis-results/wikidata-mismatch/wd_mismatch.log
cp out/wd_mismatch_2017.png analysis-results/wikidata-mismatch/
```

**Input.**
- `wd_classpos_organic2017_used.csv` (this folder): class, unique queries using it in class
  position (Wikidata organic-full log2017_kg2017).
- `generated-usage-metadata/wikidata-supply/instances_per_class_2017.csv` (class size).
- `generated-usage-metadata/wikidata-schema/types_2017.txt` (the 103,355 schema types).

**Output.**
- `wd_mismatch_2017.png`: the figure (`wd_mismatch_2017.png` in the paper).
- `wd_mismatch.log`: quadrant counts (dotted lines = top quartile of size and of usage); classes
  and schema types never used in class position and their share of instances; Spearman
  correlation; examples of large unused classes and of small heavily used classes.
