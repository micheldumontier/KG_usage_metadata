"""Frequency-distribution figure (fig:l6) with native
log-scaled axes (addresses reviewer comment R2-3g: label log axes rather than plotting the
value of the logarithm on a linear axis). Input: generated-usage-metadata/*_combined_schema_elements.csv.
Output: analysis-results/frequency-distribution/frequency_distribution.png
Run from the repository root: python KG-Usage-analysis/regenerate_figures.py"""
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

D = "generated-usage-metadata"
OUT = "analysis-results/frequency-distribution"
# (panel, file, duration_months, color, title)
GREEN, RED, BLUE = "#27ae60", "#c0392b", "#2c63b8"
PANELS = [
 ("A", "Bio2RDF All log2013_kg2024_combined_schema_elements.csv",            16.82, BLUE,  "Bio2RDF all 2013"),
 ("B", "Bio2RDF All log2019_kg2024_combined_schema_elements.csv",            29.96, BLUE,  "Bio2RDF all 2019"),
 ("C", "Bio2RDF robotic log2019_kg2024_combined_schema_elements.csv",   29.96, RED,   "Bio2RDF robotic 2019"),
 ("D", "Bio2RDF organic log2019_kg2024_combined_schema_elements.csv",    29.96, GREEN, "Bio2RDF organic 2019"),
 ("E", "Wikidata organic-full log2017_kg2017_combined_schema_elements.csv",            9.46, GREEN, "WD organic 2017 (KG2017)"),
 ("F", "Wikidata organic-full log2017_kg2018_combined_schema_elements.csv",            9.46, GREEN, "WD organic 2017 (KG2018)"),
 ("G", "Wikidata robotic-int1 log2017_kg2017_combined_schema_elements.csv",   0.92, RED,   "WD robotic 2017"),
 ("H", "Wikidata organic-int1 log2017_kg2017_combined_schema_elements.csv",0.92,GREEN,"WD organic 2017 (int1)"),
 ("L", "Wikidata robotic-int7 log2018_kg2018_combined_schema_elements.csv",   0.92, RED,   "WD robotic 2018"),
 ("M", "Wikidata organic-int7 log2018_kg2018_combined_schema_elements.csv",0.92,GREEN,"WD organic 2018 (int7)"),
]
def load(f):
    df = pd.read_csv(os.path.join(D, f))
    df.rename(columns={df.columns[0]: "element", df.columns[1]: "count"}, inplace=True)
    df["count"] = pd.to_numeric(df["count"], errors="coerce")
    return df.dropna()

# ---------- Fig 6: frequency distribution (rank vs normalized monthly count, log y) ----------
# Axis limits are shared within each KG (comment #9, review round 4): panels were previously
# independently auto-scaled, which let panels differing by orders of magnitude in true rate
# (e.g. Bio2RDF robotic vs. organic) look like they had similar vertical extent. Bio2RDF and
# Wikidata keep separate scales from each other, since their usage frequencies differ
# substantially and are not meant to be visually compared panel-for-panel across KGs.
BIO2RDF_PANELS = {"A", "B", "C", "D"}
WIKIDATA_PANELS = {"E", "F", "G", "H", "L", "M"}
series = {}
for p, f, dur, col, title in PANELS:
    df = load(f); y = sorted(df["count"]/dur, reverse=True); x = list(range(1, len(y)+1))
    series[p] = (x, y, col, title)

def group_limits(panels):
    xs_max = max(len(series[p][0]) for p in panels)
    ys_all = [v for p in panels for v in series[p][1]]
    return (1, xs_max), (min(ys_all), max(ys_all))

xlim_bio, ylim_bio = group_limits(BIO2RDF_PANELS)
xlim_wd, ylim_wd = group_limits(WIKIDATA_PANELS)

fig, axes = plt.subplots(2, 5, figsize=(18, 7)); axes = axes.ravel()
for ax, (p, f, dur, col, title) in zip(axes, PANELS):
    x, y, col, title = series[p]
    ax.plot(x, y, color=col, lw=1.2)
    ax.set_yscale("log"); ax.set_xscale("log")
    xlim, ylim = (xlim_bio, ylim_bio) if p in BIO2RDF_PANELS else (xlim_wd, ylim_wd)
    ax.set_xlim(xlim); ax.set_ylim(ylim)
    ax.set_title(p, fontsize=11, fontweight="bold")
    ax.set_xlabel("schema element rank", fontsize=8)
    ax.set_ylabel("uses / month", fontsize=8)
    ax.tick_params(labelsize=7)
fig.suptitle("Frequency distribution of schema-element usage (log-scaled axes, "
             "shared within each KG)", fontsize=12)
fig.tight_layout(rect=[0,0,1,0.97]); os.makedirs(OUT, exist_ok=True); fig.savefig(os.path.join(OUT,"frequency_distribution.png"), dpi=200); plt.close(fig)
print("wrote", os.path.join(OUT, "frequency_distribution.png"))
