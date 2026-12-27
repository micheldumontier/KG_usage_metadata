"""
Schema coverage at equal sampling effort: organic vs. robotic logs (Table 6, Figure 4).

Each reference to a schema element in a unique query is one occurrence. Individual-based
rarefaction (Hurlbert 1971) gives the expected number of distinct schema elements in a
subsample of n occurrences drawn without replacement. The robotic log is rarefied to the
number of occurrences in the organic log of the same collection period. Chao1 (Chao 1984)
is printed as an asymptotic richness estimate.

Compared pairs (same collection period within each KG):
  Bio2RDF   log2019_kg2024: organic vs. robotic
  Wikidata  log2017_kg2017: organic-int1 vs. robotic-int1 (both 28-day interval 1)

Inputs:
  generated-usage-metadata/Bio2RDF {organic,robotic} log2019..._combined_schema_elements.csv
  analysis-results/rarefaction/wd_organic_int1_2017_used.csv  (wd_coverage.py organic2017)
  analysis-results/rarefaction/wd_robotic_int1_2017_used.csv  (wd_coverage.py robotic2017)
Outputs:
  console table (saved as analysis-results/rarefaction/table6_point_estimates.txt)
  analysis-results/rarefaction/rarefaction.png  (Figure 4)

Run from the repository root:
  python KG-Usage-analysis/rarefaction_size_control.py
"""
import os
import csv
import numpy as np
from math import lgamma
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
GEN = os.path.join(ROOT, "generated-usage-metadata")
RARE = os.path.join(ROOT, "analysis-results", "rarefaction")

# (label, organic_csv, robotic_csv, total_schema_elements_TSE)
PAIRS = [
    ("Bio2RDF 2019",
     os.path.join(GEN, "Bio2RDF organic log2019_kg2024_combined_schema_elements.csv"),
     os.path.join(GEN, "Bio2RDF robotic log2019_kg2024_combined_schema_elements.csv"),
     541),     # 350 types + 191 predicates
    ("Wikidata 2017",
     os.path.join(RARE, "wd_organic_int1_2017_used.csv"),
     os.path.join(RARE, "wd_robotic_int1_2017_used.csv"),
     104286),  # 103,355 types + 931 predicates
]


def load_counts(path):
    """Occurrence counts (second column) of all elements with a positive count."""
    counts = []
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        next(r)  # header
        for row in r:
            if len(row) < 2:
                continue
            try:
                c = int(float(row[1]))
            except ValueError:
                continue
            if c > 0:
                counts.append(c)
    return np.array(counts, dtype=np.int64)


def hurlbert_expected_richness(counts, n):
    """Expected number of distinct elements in a subsample of n occurrences
    drawn without replacement (Hurlbert 1971)."""
    N = int(counts.sum())
    if n >= N:
        return float(len(counts))
    lgN = lgamma(N + 1)
    lg_Nn = lgamma(N - n + 1)
    exp_absent = 0.0
    for Ni in counts:
        rem = N - int(Ni)
        if rem < n:           # element is present in every n-subsample
            continue
        # P(absent) = C(N-Ni, n) / C(N, n)
        exp_absent += np.exp(lgamma(rem + 1) + lg_Nn - lgN - lgamma(rem - n + 1))
    return float(len(counts)) - exp_absent


def chao1(counts):
    S_obs = len(counts)
    f1 = int((counts == 1).sum())
    f2 = int((counts == 2).sum())
    if f2 > 0:
        return S_obs + (f1 * f1) / (2.0 * f2)
    return S_obs + f1 * (f1 - 1) / 2.0  # bias-corrected when f2 == 0


def curve(counts, common_n, npts=40):
    """Log-spaced sampling efforts (the axes are log-scaled), plus the common effort."""
    N = int(counts.sum())
    xs = np.unique(np.geomspace(1, N, npts).astype(int))
    if 1 <= common_n <= N:
        xs = np.unique(np.append(xs, common_n))
    return xs, np.array([hurlbert_expected_richness(counts, int(x)) for x in xs])


if __name__ == "__main__":
    print(f"{'Dataset':<24}{'Sobs':>8}{'N(occ.)':>12}{'Chao1':>10}"
          f"{'E[S] @common n':>16}{'Cov@common n':>14}")
    fig, axes = plt.subplots(1, len(PAIRS), figsize=(11, 4.2))
    for ax, (label, org_f, rob_f, TSE) in zip(np.atleast_1d(axes), PAIRS):
        org = load_counts(org_f)
        rob = load_counts(rob_f)
        N_org, N_rob = int(org.sum()), int(rob.sum())
        S_org, S_rob = len(org), len(rob)
        common_n = min(N_org, N_rob)
        rob_at = hurlbert_expected_richness(rob, common_n)

        for nm, cnt, N, S in [("organic", org, N_org, S_org), ("robotic", rob, N_rob, S_rob)]:
            es = rob_at if nm == "robotic" else S
            print(f"{label + ' ' + nm:<24}{S:>8,}{N:>12,}{chao1(cnt):>10,.0f}"
                  f"{es:>16,.1f}{100.0 * es / TSE:>13.2f}%")
        print(f"  observed coverage: organic {100.0 * S_org / TSE:.2f}%, "
              f"robotic {100.0 * S_rob / TSE:.2f}%")
        print(f"  at equal effort (n={common_n:,} occurrences): robotic {rob_at:,.1f} "
              f"vs. organic {S_org:,} elements (coverage {100.0 * rob_at / TSE:.2f}% vs. "
              f"{100.0 * S_org / TSE:.2f}%), ratio {rob_at / S_org:.4f}\n")

        xo, yo = curve(org, common_n)
        xr, yr = curve(rob, common_n)
        ax.plot(xr, yr, "-", color="#c0392b", label="robotic")
        ax.plot(xo, yo, "-", color="#27ae60", label="organic")
        ax.axvline(common_n, ls=":", color="gray", lw=1)
        ax.set_title(label)
        ax.set_xlabel("schema-element occurrences sampled")
        ax.set_ylabel("expected distinct schema elements")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.legend(frameon=False, fontsize=9)

    plt.tight_layout()
    out = os.path.join(RARE, "rarefaction.png")
    plt.savefig(out, dpi=300, bbox_inches="tight")
    print("figure ->", os.path.relpath(out, ROOT))
