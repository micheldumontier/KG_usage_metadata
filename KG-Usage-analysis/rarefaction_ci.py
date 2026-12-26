"""
Monte Carlo sampling interval for the equal-effort comparison (Section on schema coverage
at equal sampling effort; Table 6 text).

At the common sampling effort n (= number of occurrences in the organic log), the robotic
occurrences are subsampled R = 400 times without replacement (seed 20260612), and the number
of distinct schema elements in each subsample is counted. Reported: the median and the 2.5th
and 97.5th percentiles of the robotic count, and of the robotic-to-organic ratio.

Same pairs and inputs as rarefaction_size_control.py (Wikidata: organic-int1 vs.
robotic-int1, log2017_kg2017). Console output is saved as
analysis-results/rarefaction/bootstrap_ci.txt.

Note: numpy.random.Generator.choice(replace=False) has changed its algorithm across numpy
versions, so the interval bounds can differ slightly between numpy versions despite the
fixed seed (see REPRODUCIBILITY.md).

Run from the repository root:
  python KG-Usage-analysis/rarefaction_ci.py
"""
import numpy as np
from rarefaction_size_control import PAIRS, load_counts

R = 400
SEED = 20260612


def mc_rarefy(counts, n, R=R, seed=SEED):
    """Distinct elements in R subsamples of n occurrences drawn without replacement."""
    N = int(counts.sum())
    if n >= N:
        return np.full(R, float(len(counts)))
    occ = np.repeat(np.arange(len(counts)), counts)   # element id per occurrence
    rng = np.random.default_rng(seed)
    out = np.empty(R)
    for b in range(R):
        idx = rng.choice(N, size=n, replace=False)
        out[b] = np.unique(occ[idx]).size
    return out


if __name__ == "__main__":
    print(f"numpy {np.__version__}; R = {R}; seed = {SEED}")
    for label, org_f, rob_f, TSE in PAIRS:
        org = load_counts(org_f)
        rob = load_counts(rob_f)
        n = min(int(org.sum()), int(rob.sum()))
        So, Sr = len(org), len(rob)
        lo, med, hi = np.percentile(mc_rarefy(rob, n), [2.5, 50, 97.5])
        print(f"\n[{label}]  equal effort n = {n:,} occurrences (= organic total)")
        print(f"  organic observed:       {So:,} distinct ({100 * So / TSE:.2f}% of TSE)")
        print(f"  robotic full log:       {Sr:,} distinct ({100 * Sr / TSE:.2f}%)")
        print(f"  robotic subsampled:     median {med:,.1f}  95% interval [{lo:,.1f}, {hi:,.1f}]  "
              f"({100 * med / TSE:.2f}% [{100 * lo / TSE:.2f}, {100 * hi / TSE:.2f}])")
        verdict = ("interval above 1" if lo > So else
                   "interval below 1" if hi < So else "interval includes 1")
        print(f"  robotic/organic ratio:  median {med / So:.4f}  95% interval "
              f"[{lo / So:.4f}, {hi / So:.4f}]  -> {verdict}")
