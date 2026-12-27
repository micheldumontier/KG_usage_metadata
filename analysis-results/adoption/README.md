# Adoption of newly introduced schema elements (section `sec:adoption`)

Purpose: for Wikidata, takes the predicates in the 2018 schema that are absent from the 2017
schema (68 candidates; 56 of them have an identifier above the highest 2017 property, P4151) and
reports how many are referenced in the 2018 interval-7 logs and how high the best one ranks among
all queried predicates. For Bio2RDF, reports how much of the Release-3-added predicate vocabulary
is referenced in the 2019 log.

Run (from the repository root):
```
python KG-Usage-analysis/adoption_dynamics.py > analysis-results/adoption/adoption_dynamics.txt
```

Input:
- `generated-usage-metadata/wikidata-schema/preds_2017.txt`, `preds_2018.txt`
- `generated-usage-metadata/Wikidata robotic-int7 log2018_kg2018_combined_schema_elements.csv`
- `generated-usage-metadata/Wikidata organic-int7 log2018_kg2018_combined_schema_elements.csv`
- `generated-usage-metadata/bio2rdf-schema-release{2,3}/`, `Bio2RDF All log2019_kg2024_combined_schema_elements.csv`

Output: `adoption_dynamics.txt`
