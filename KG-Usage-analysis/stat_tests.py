"""Shapiro-Wilk, Wilcoxon signed-rank and Spearman tests between two log intervals
(Table tab:stattests, Section 4.8.2). Same definition as usage_pattern_analysis.ipynb:
elements used in both logs, counts normalized by log duration in months (30.44-day month,
both end dates counted), ranks = dense ranking of the normalized counts (rank 1 = most used).
Also lists the elements with the largest rank changes ("rose" = moved towards rank 1 in the
later log), as cited in the ranking paragraphs.

Where both intervals have the same duration (the Wikidata int1/int7 pairs), normalization
cannot change the test, so raw counts are used; dividing by a float duration otherwise
introduces floating-point ties that shift W slightly without changing any conclusion.

Usage:  python KG-Usage-analysis/stat_tests.py
Writes: analysis-results/usage-patterns/stat_tests.txt"""
import os
import pandas as pd
from scipy.stats import shapiro, wilcoxon, spearmanr

G = "generated-usage-metadata"
OUT = "analysis-results/usage-patterns"
# (label, earlier log, later log, months earlier, months later)
PAIRS = [
 ("Bio2RDF All log2013_kg2024 vs All log2019_kg2024",
  "Bio2RDF All log2013_kg2024_combined_schema_elements.csv", "Bio2RDF All log2019_kg2024_combined_schema_elements.csv", 16.82, 29.96),
 ("Wikidata robotic-int1 log2017_kg2017 vs robotic-int7 log2018_kg2018",
  "Wikidata robotic-int1 log2017_kg2017_combined_schema_elements.csv", "Wikidata robotic-int7 log2018_kg2018_combined_schema_elements.csv", 1, 1),
 ("Wikidata organic-int1 log2017_kg2017 vs organic-int7 log2018_kg2018",
  "Wikidata organic-int1 log2017_kg2017_combined_schema_elements.csv", "Wikidata organic-int7 log2018_kg2018_combined_schema_elements.csv", 1, 1),
]

lines = []
for lab, f1, f2, m1, m2 in PAIRS:
    a = pd.read_csv(os.path.join(G, f1)).rename(columns={"TotalCount": "c1"})
    b = pd.read_csv(os.path.join(G, f2)).rename(columns={"TotalCount": "c2"})
    m = pd.merge(b[["Schema Element", "c2"]], a[["Schema Element", "c1"]], on="Schema Element")
    m = m[(m.c1 > 0) & (m.c2 > 0)]
    n1, n2 = m.c1 / m1, m.c2 / m2
    sw = shapiro(n2 - n1)
    w = wilcoxon(n2, n1)
    rho = spearmanr(n2.rank(method="dense", ascending=False), n1.rank(method="dense", ascending=False))
    lines.append(f"{lab}\n  n={len(m):,}  Shapiro-Wilk p={sw.pvalue:.3g}  Wilcoxon W={w.statistic:,.1f} p={w.pvalue:.3g}"
                 f"  Spearman rho={rho.correlation:.3f} p={rho.pvalue:.3g}  (p=0 means below float range, <1e-300)")
    r1 = n1.rank(method="dense", ascending=False); r2 = n2.rank(method="dense", ascending=False)
    ch = (r1 - r2).astype(int)            # > 0: rose (better rank in the later log)
    top = ch.reindex(ch.abs().sort_values(ascending=False, kind="stable").index).head(10)
    for i, c in top.items():
        lines.append(f"    {m.loc[i, 'Schema Element']}: {'rose' if c > 0 else 'dropped'} {abs(c)} ranks "
                     f"({int(r1[i])} -> {int(r2[i])})")
os.makedirs(OUT, exist_ok=True)
open(f"{OUT}/stat_tests.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
