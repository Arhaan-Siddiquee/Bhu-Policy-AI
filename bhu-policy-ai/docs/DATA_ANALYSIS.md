# BhuPolicy AI — Deterministic Data Analysis Engine

## 1. Core Principle: Zero Hallucination in Statistics
Unlike general chatbot architectures that attempt to guess or hallucinate numerical values in tabular datasets, BhuPolicy AI decouples natural language understanding from mathematical computation:

1. **Query Planning**: Natural language questions are parsed into safe, structured analytical operations (`top_n`, `bottom_n`, `rate_calculation`, `group_by_mean`, `group_by_sum`, `summary`).
2. **Deterministic Execution**: Calculations are executed using Pandas and NumPy directly over verified tabular rows.
3. **Synthesis & Provenance**: The resulting numbers, formula steps, and data limitations are explained transparently to the user alongside downloadable result tables and interactive charts.

---

## 2. Supported Mathematical & Statistical Operations
- **Digitization / Completion Rates**:
  $$\text{Rate} = \left(\frac{\text{Digitized Records}}{\text{Total Records}}\right) \times 100$$
- **Top / Bottom Ranking**: Exact sorting on numerical indicators with specified limits.
- **Group Aggregations**: Sum, Mean, Median, Min, Max grouped by administrative region.
- **Year-over-Year (YoY) Change**:
  $$\Delta\% = \left(\frac{V_{\text{current}} - V_{\text{baseline}}}{V_{\text{baseline}}}\right) \times 100$$
- **Descriptive Statistics**: Count, Mean, Standard Deviation, Quartiles (25%, 50%, 75%).

