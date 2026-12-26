# Concentration of usage and singletons (concentration table, singletons table)

Purpose:
- Concentration table: Gini coefficient, Pielou evenness, top-10 share, and P80 of the used-element
  usage-frequency vectors, both among used elements and over the full schema (unused elements as zeros).
- Singletons table (`tab:singletons`): number and share of used elements referenced in exactly one
  unique query, and schema coverage with and without them.

Run (from the repository root):
```
python KG-Usage-analysis/concentration_metrics.py
python KG-Usage-analysis/singletons.py > analysis-results/concentration/table_singletons.txt
```

Input: `generated-usage-metadata/*_combined_schema_elements.csv`

Output:
- `table12_concentration.txt`, `concentration_metrics.csv`: concentration table
- `table_singletons.txt`: singletons table
