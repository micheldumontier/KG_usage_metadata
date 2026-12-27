"""Top-10 frequent schema types per log (Tables tab:top10bio / tab:top10wd) and the top-50
type overlaps between paired logs (Section 4.8.3).

Counts are the unique-query counts of the released per-element files; ranking within a
single log is unaffected by time normalization, so no durations are needed here.
Types with equal counts are ordered alphabetically by IRI and share a rank; in the LaTeX rows
a type tied with the one above it is marked with "=". Ties across the top-10 / top-50
cutoff are reported (LaTeX comment line / "ties at rank 50" in top50_overlap.txt).

Usage:  python KG-Usage-analysis/top_types_tables.py
Writes: analysis-results/usage-patterns/{top10_bio2rdf.tex, top10_wikidata.tex, top50_overlap.txt}"""
import os, re, csv
import pandas as pd

G = "generated-usage-metadata"
OUT = "analysis-results/usage-patterns"
LOGS = {
 "A": "Bio2RDF All log2013_kg2024_combined_schema_elements.csv",
 "B": "Bio2RDF All log2019_kg2024_combined_schema_elements.csv",
 "C": "Bio2RDF robotic log2019_kg2024_combined_schema_elements.csv",
 "D": "Bio2RDF organic log2019_kg2024_combined_schema_elements.csv",
 "E": "Wikidata organic-full log2017_kg2017_combined_schema_elements.csv",
 "F": "Wikidata organic-full log2017_kg2018_combined_schema_elements.csv",
 "G": "Wikidata robotic-int1 log2017_kg2017_combined_schema_elements.csv",
 "H": "Wikidata organic-int1 log2017_kg2017_combined_schema_elements.csv",
 "L": "Wikidata robotic-int7 log2018_kg2018_combined_schema_elements.csv",
 "M": "Wikidata organic-int7 log2018_kg2018_combined_schema_elements.csv",
}
VOC = re.compile(r'_vocabulary:(.+)$'); QID = re.compile(r'/entity/(Q\d+)$')

# Bio2RDF type/predicate membership from the released schema (not guessed from capitalization)
KIND = {}
with open(os.path.join(G, "bio2rdf-schema", "schema_elements_26subgraphs.csv")) as f:
    r = csv.reader(f); next(r)
    for row in r:
        if len(row) > 1: KIND[row[0].strip()] = row[1].strip()
LABEL = {}
for line in open(os.path.join(G, "wikidata-schema", "qid_labels_en.tsv"), encoding="utf-8"):
    if "\t" in line:
        q, l = line.rstrip("\n").split("\t", 1); LABEL[q] = l
# Types in the top-10 tables that are missing from the 2017 label file (current English label).
LABEL.setdefault("Q19887878", "Wikimedia infobox template")

def is_type(e):
    if VOC.search(e): return KIND.get(e) == "type"
    return bool(QID.search(e))
def name(e):
    if "bio2rdf.org/" in e:
        return e.split("bio2rdf.org/")[1].replace("_vocabulary:", ":").replace("_", r"\_")
    q = QID.search(e).group(1)
    return f"{LABEL[q]} ({q})" if q in LABEL else q
def top(p, k):
    d = pd.read_csv(os.path.join(G, LOGS[p]))
    d.columns = ["element", "count"]
    d = d[d["element"].map(is_type)].sort_values(["count", "element"], ascending=[False, True])
    return list(zip(d["element"], d["count"].astype(int)))[:k]

def boundary_tie(p, k):
    """Types outside the top k that have the same count as the k-th type."""
    t = top(p, 10**9)
    return [e for e, n in t[k:] if n == t[k - 1][1]] if len(t) > k else []

def latex_rows(cols, pairs):
    T = {p: top(p, 10) for p in cols}; shared = {}
    for a, b in pairs:
        c = {e for e, _ in T[a]} & {e for e, _ in T[b]}; shared[a] = shared[b] = c
    # Ties: types with equal counts share a rank (listed alphabetically by IRI); a type tied
    # with the one above it is marked with "=" in the table.
    rows = []
    for i in range(10):
        cells = []
        for p in cols:
            e, n = T[p][i]; t = name(e)
            t = r"\textbf{%s}" % t if e in shared[p] else t
            if i > 0 and T[p][i - 1][1] == n:
                t = "=" + t
            cells.append(t + f" ({n:,})")
        rows.append(f"{i + 1} & " + " & ".join(cells) + r" \\")
    for p in cols:
        extra = boundary_tie(p, 10)
        if extra:
            msg = f"% {LOGS[p]}: {len(extra)} more type(s) outside the top 10 with the same count as rank 10"
            rows.append(msg); print(msg)
    return "\n".join(rows) + "\n"

os.makedirs(OUT, exist_ok=True)
open(f"{OUT}/top10_bio2rdf.tex", "w", encoding="utf-8").write(latex_rows("ABCD", [("A", "B"), ("C", "D")]))
open(f"{OUT}/top10_wikidata.tex", "w", encoding="utf-8").write(latex_rows("GHLM", [("G", "H"), ("L", "M")]))

PAIRS = [("A", "B", "Bio2RDF all 2013 vs 2019"), ("C", "D", "Bio2RDF robotic vs organic 2019"),
         ("G", "H", "Wikidata robotic vs organic 2017 (int1)"), ("L", "M", "Wikidata robotic vs organic 2018 (int7)"),
         ("H", "M", "Wikidata organic 2017 vs 2018 (int1 vs int7)"), ("G", "L", "Wikidata robotic 2017 vs 2018 (int1 vs int7)")]
lines = []
for a, b, lab in PAIRS:
    sa, sb = {e for e, _ in top(a, 50)}, {e for e, _ in top(b, 50)}
    ties = f"  (ties at rank 50: {len(boundary_tie(a, 50))} / {len(boundary_tie(b, 50))} more types)"
    lines.append(f"{lab:46s} common {len(sa & sb):2d}/50 = {100 * len(sa & sb) / len(sa):.0f}%{ties}")
# Count ranges inside and outside the top 50 (method section's example, organic-int1 2017 log)
allt = top("H", 10**9); c = [n for _, n in allt]
lines.append(f"\nWikidata organic-int1 log2017_kg2017: {len(c):,} used types; top 50 counts {c[0]:,} to {c[49]:,}; "
             f"ranks 51 to {len(c):,} counts {c[50]:,} to {c[-1]:,}")
open(f"{OUT}/top50_overlap.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
