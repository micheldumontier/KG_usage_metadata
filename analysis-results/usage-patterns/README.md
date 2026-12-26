# Usage patterns: frequent types and statistical tests

**Purpose.** Top-10 frequent schema types per log (Tables 15 and 16), the top-50 type overlaps between paired logs (§4.8.3), and the Shapiro–Wilk / Wilcoxon / Spearman comparisons between log intervals (Table 14, §4.8.2).

**Run.**
```
python KG-Usage-analysis/top_types_tables.py
python KG-Usage-analysis/stat_tests.py
```

**Input.**
- `generated-usage-metadata/*_combined_schema_elements.csv` (per-element unique-query counts)
- `generated-usage-metadata/bio2rdf-schema/schema_elements_26subgraphs.csv` (Bio2RDF type/predicate membership)
- `generated-usage-metadata/wikidata-schema/qid_labels_en.tsv` (Wikidata labels)

**Output.**
- `top10_bio2rdf.tex`, `top10_wikidata.tex`: table rows of Tables 15 and 16
- `top50_overlap.txt`: top-50 overlaps between paired logs, and the count ranges inside and outside the top 50 (method section example)
- `stat_tests.txt`: n, Shapiro–Wilk p, Wilcoxon W and p, Spearman ρ and p per compared pair, and the ten elements with the largest rank changes
