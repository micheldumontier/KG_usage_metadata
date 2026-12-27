# Schema coverage at equal sampling effort (Table 6, Figure 4)

Purpose: compares organic and robotic schema coverage at equal sampling effort. Each reference to
a schema element in a unique query is one occurrence. The robotic log is rarefied (Hurlbert 1971)
to the number of occurrences in the organic log of the same collection period, and 400 random
subsamples without replacement (seed 20260612) give a 95% sampling interval for the
robotic-to-organic ratio.

Compared pairs:
- Bio2RDF log2019\_kg2024: organic vs. robotic
- Wikidata log2017\_kg2017: organic-int1 vs. robotic-int1 (both the 28-day interval 1)

Run (from the repository root):
```
python KG-Usage-analysis/rarefaction_size_control.py > analysis-results/rarefaction/table6_point_estimates.txt
python KG-Usage-analysis/rarefaction_ci.py           > analysis-results/rarefaction/bootstrap_ci.txt
```

Input:
- `generated-usage-metadata/Bio2RDF organic log2019_kg2024_combined_schema_elements.csv`
- `generated-usage-metadata/Bio2RDF robotic log2019_kg2024_combined_schema_elements.csv`
- `wd_organic_int1_2017_used.csv`: Wikidata organic-int1 log2017\_kg2017, element counts from
  `KG-Usage-analysis/wd_coverage.py organic2017`
- `wd_robotic_int1_2017_used.csv`: Wikidata robotic-int1 log2017\_kg2017, element counts from
  `KG-Usage-analysis/wd_coverage.py robotic2017`

Output:
- `table6_point_estimates.txt`: observed and rarefied counts and coverage, Chao1 (Table 6)
- `bootstrap_ci.txt`: median ratio and 95% sampling interval
- `rarefaction.png`: rarefaction curves (Figure 4); copy to
  `manuscript/texsupport.iospress-sw-master/rarefaction.png`

Note: the sampling interval depends on numpy's `Generator.choice` algorithm, which differs across
numpy versions; the files here were produced with numpy 2.2.1.
