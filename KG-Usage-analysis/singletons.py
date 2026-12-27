"""
Effect of singletons on schema coverage (singletons table, tab:singletons).

A singleton is a schema element referenced in exactly one unique query (TotalCount == 1).
For each log, reports the number of used elements, the number and share of singletons, and
schema coverage with and without singletons (over the total schema elements, TSE).

Input:  generated-usage-metadata/*_combined_schema_elements.csv
Output: console table (saved as analysis-results/concentration/table_singletons.txt)

Run from the repository root:
  python KG-Usage-analysis/singletons.py
"""
import csv
import os

G = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "generated-usage-metadata")
DATASETS = [  # (label, file, TSE)
    ("Wikidata robotic-int1 log2017_kg2017", "Wikidata robotic-int1 log2017_kg2017", 104286),
    ("Wikidata organic-int1 log2017_kg2017", "Wikidata organic-int1 log2017_kg2017", 104286),
    ("Wikidata organic-full log2017_kg2017", "Wikidata organic-full log2017_kg2017", 104286),
    ("Bio2RDF robotic log2019_kg2024", "Bio2RDF robotic log2019_kg2024", 541),
    ("Bio2RDF organic log2019_kg2024", "Bio2RDF organic log2019_kg2024", 541),
]


def load_counts(name):
    with open(os.path.join(G, name + "_combined_schema_elements.csv"), newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        next(r)
        return [int(float(row[1])) for row in r if len(row) > 1 and float(row[1]) > 0]


print(f"{'Log':<38}{'Used':>8}{'Singletons':>18}{'Coverage':>10}{'Excl. singletons':>18}")
for label, name, tse in DATASETS:
    x = load_counts(name)
    n, s = len(x), sum(1 for c in x if c == 1)
    print(f"{label:<38}{n:>8,}{s:>10,} ({100 * s / n:4.1f}%){100 * n / tse:>9.2f}%"
          f"{100 * (n - s) / tse:>17.2f}%")
