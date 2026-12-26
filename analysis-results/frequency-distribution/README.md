# Frequency distribution of schema-element usage (Figure `fig:l6`)

Purpose: plots, for each dataset (panels A–M), the usage count of every used schema element per
month of log, against its rank (most to least used). Both axes are log-scaled; panels of the same
KG share axis limits.

Run (from the repository root):
```
python KG-Usage-analysis/regenerate_figures.py
```

Input: `generated-usage-metadata/*_combined_schema_elements.csv` (one file per panel; durations in
months are set in the script).

Output: `frequency_distribution.png`; copy to
`manuscript/texsupport.iospress-sw-master/frequency_distribution.png` (and Overleaf).
