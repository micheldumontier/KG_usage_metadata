"""
Bio2RDF organic log2013 vs. Bio2RDF organic log2019 at equal sampling effort (Section
sec:bio2013, paragraph after Table tab:bio2013comp).

Both logs are evaluated against the same 2024 Bio2RDF schema (TSE 541). One occurrence is
one reference to a schema element in one valid unique query. The larger log (2013) is
rarefied to the number of occurrences in the smaller one (2019):
  - expected distinct elements by individual-based rarefaction (Hurlbert 1971), and
  - a Monte Carlo interval: R = 400 subsamples without replacement (seed 20260612),
    median and 2.5th/97.5th percentiles,
the same method as rarefaction_size_control.py and rarefaction_ci.py (organic vs. robotic).

Inputs:
  analysis-results/bio2rdf-2013-organic/bio2rdf2013_organic_used.csv
      (bio2rdf2013_organic_coverage.py; column unique_queries)
  generated-usage-metadata/Bio2RDF organic log2019_kg2024_combined_schema_elements.csv
      (sparql_log_preprocess.py --agent organic; counts are unique queries)
Output:
  console (saved as analysis-results/bio2rdf-2013-organic/rarefaction_2013_vs_2019.txt)

Run from the repository root:
  python KG-Usage-analysis/bio2rdf_organic_2013_vs_2019.py
"""
import os
import csv
import numpy as np
from rarefaction_size_control import hurlbert_expected_richness, load_counts
from rarefaction_ci import mc_rarefy, R, SEED

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
F2013 = os.path.join(ROOT, "analysis-results", "bio2rdf-2013-organic",
                     "bio2rdf2013_organic_used.csv")
F2019 = os.path.join(ROOT, "generated-usage-metadata",
                     "Bio2RDF organic log2019_kg2024_combined_schema_elements.csv")
TSE = 541  # 350 types + 191 predicates


def load_2013_unique(path):
    with open(path, newline="", encoding="utf-8") as f:
        c = [int(r["unique_queries"]) for r in csv.DictReader(f)]
    return np.array([x for x in c if x > 0], dtype=np.int64)


if __name__ == "__main__":
    c13 = load_2013_unique(F2013)
    c19 = load_counts(F2019)
    N13, N19 = int(c13.sum()), int(c19.sum())
    S13, S19 = len(c13), len(c19)
    n = min(N13, N19)
    big, small, Sbig, Ssmall, lbig, lsmall = (
        (c13, c19, S13, S19, "2013", "2019") if N13 >= N19 else
        (c19, c13, S19, S13, "2019", "2013"))

    print(f"numpy {np.__version__}; R = {R}; seed = {SEED}; TSE = {TSE}")
    print(f"organic 2013: {S13} distinct elements, {N13:,} occurrences, "
          f"coverage {100 * S13 / TSE:.2f}%")
    print(f"organic 2019: {S19} distinct elements, {N19:,} occurrences, "
          f"coverage {100 * S19 / TSE:.2f}%")
    es = hurlbert_expected_richness(big, n)
    lo, med, hi = np.percentile(mc_rarefy(big, n), [2.5, 50, 97.5])
    print(f"\nequal effort n = {n:,} occurrences (= organic {lsmall} total)")
    print(f"  organic {lbig} rarefied (Hurlbert): {es:.1f} elements "
          f"({100 * es / TSE:.2f}%) vs. organic {lsmall} {Ssmall} ({100 * Ssmall / TSE:.2f}%)")
    print(f"  ratio {lbig}/{lsmall}: {es / Ssmall:.4f}")
    print(f"  Monte Carlo: median {med:.1f}, 95% interval [{lo:.1f}, {hi:.1f}] "
          f"({100 * med / TSE:.2f}% [{100 * lo / TSE:.2f}, {100 * hi / TSE:.2f}])")
    verdict = ("interval above 1" if lo > Ssmall else
               "interval below 1" if hi < Ssmall else "interval includes 1")
    print(f"  ratio: median {med / Ssmall:.4f}, 95% interval "
          f"[{lo / Ssmall:.4f}, {hi / Ssmall:.4f}] -> {verdict}")
