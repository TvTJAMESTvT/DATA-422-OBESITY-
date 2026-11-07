# Project Readme: State-Level Adult Obesity and Inactivity Analysis

## 1. Overview & Research Question

This project investigates whether U.S. states with higher percentages of adults reporting **no leisure-time physical activity (Q047)** also exhibit a higher prevalence of **adult obesity (Q036)**, and how this relationship has evolved over time (2011–2025).

## 2. Data Source

- **Source:** Centers for Disease Control and Prevention (CDC), Division of Nutrition, Physical Activity, and Obesity (DNPAO).
- **Dataset:** _Nutrition, Physical Activity, and Obesity - Behavioral Risk Factor Surveillance System (BRFSS)_.
- **Official Data Catalog Link:** [Data.gov CDC Dataset](https://catalog.data.gov/dataset/nutrition-physical-activity-and-obesity-behavioral-risk-factor-surveillance-system)[cite: 11]
- **API Endpoint:** [CDC Socrata API](https://data.cdc.gov/api/views/hn4x-zwk7)

## 3. Dataset Scale & Special Properties

- **Total Volume:** 118,580 rows and 33 columns spanning survey years 2011 through 2025.
- **Geographic Scope:** 50 U.S. states, Washington D.C., Puerto Rico, Guam, U.S. Virgin Islands, and a U.S. national aggregate. Our primary analysis restricts scope to the 50 U.S. states.
- **Data Properties:** Contains self-reported estimates with sample sizes, 95% confidence intervals (`Low_Confidence_Limit`, `High_Confidence_Limit`), and demographic stratifications (Age, Education, Sex, Income, Race/Ethnicity, and Total).
- **Missing Data Notes:** Certain state-year pairs have suppressed or unavailable estimates (e.g., 2024 Tennessee; 2025 California, Mississippi, and Nevada). Missing records are treated as `NaN` and are never imputed with zeros.

## 4. Proposed Data Wrangling & Integration Techniques

- **Filtering:** Isolate `QuestionID == 'Q036'` (Obesity: BMI $\ge 30$) and `QuestionID == 'Q047'` (No leisure-time physical activity).
- **Aggregation & Subsetting:** Filter `StratificationCategory1 == 'Total'` to extract statewide aggregate percentages for each year.
- **Joining Strategy:** Create two clean secondary lookup tables (`Obesity_Table` and `Inactivity_Table`) keyed on composite primary keys `(LocationAbbr, YearStart)` and merge them into a single analytical data frame (`Merged_Obesity_Inactivity`).
- **Storage:** Cleaned tables are exported to SQLite (`obesity_project.db`) and CSV format (`Team1_Tran_Cleaned_Data.csv`) stored in the `Documentation/` folder on GitHub.
