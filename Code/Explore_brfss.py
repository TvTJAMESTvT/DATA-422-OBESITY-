import pandas as pd
import numpy as np

# Load raw dataset
df = pd.read_csv('Nutrition_Physical_Activity_Obesity.csv', low_memory=False)

# 50 US States filter
fifty_states = [
    'AL', 'AK', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'FL', 'GA',
    'HI', 'ID', 'IL', 'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MD',
    'MA', 'MI', 'MN', 'MS', 'MO', 'MT', 'NE', 'NV', 'NH', 'NJ',
    'NM', 'NY', 'NC', 'ND', 'OH', 'OK', 'OR', 'PA', 'RI', 'SC',
    'SD', 'TN', 'TX', 'UT', 'VT', 'VA', 'WA', 'WV', 'WI', 'WY'
]

# 1. Inspect raw response variable (Q036 - Obesity, all stratifications across 50 states)
q36_raw = df[(df['QuestionID'] == 'Q036') & (df['LocationAbbr'].isin(fifty_states))]

# 2. Isolate 'Total' (Statewide aggregate) for Q036 & Q047
q36_total = df[(df['QuestionID'] == 'Q036') & (df['StratificationCategory1'] == 'Total') & (df['LocationAbbr'].isin(fifty_states))].copy()
q47_total = df[(df['QuestionID'] == 'Q047') & (df['StratificationCategory1'] == 'Total') & (df['LocationAbbr'].isin(fifty_states))].copy()

# Rename columns before merge
q36_sub = q36_total[['LocationAbbr', 'LocationDesc', 'YearStart', 'Data_Value', 'Sample_Size', 'Low_Confidence_Limit', 'High_Confidence_Limit ']].rename(
    columns={'Data_Value': 'Obesity_Rate', 'Sample_Size': 'Obesity_Sample', 'Low_Confidence_Limit': 'Obesity_LCL', 'High_Confidence_Limit ': 'Obesity_UCL'}
)

q47_sub = q47_total[['LocationAbbr', 'LocationDesc', 'YearStart', 'Data_Value', 'Sample_Size', 'Low_Confidence_Limit', 'High_Confidence_Limit ']].rename(
    columns={'Data_Value': 'Inactivity_Rate', 'Sample_Size': 'Inactivity_Sample', 'Low_Confidence_Limit': 'Inactivity_LCL', 'High_Confidence_Limit ': 'Inactivity_UCL'}
)

# Merge
merged_pre = pd.merge(q36_sub, q47_sub, on=['LocationAbbr', 'LocationDesc', 'YearStart'], how='outer')
merged_clean = merged_pre.dropna(subset=['Obesity_Rate', 'Inactivity_Rate']).copy()

# Print Descriptive Statistics Tables (Before Join / Raw Subsets vs After Join Cleaned)
def get_stats(series, name):
    return {
        'Metric': name,
        'Count': int(series.count()),
        'Mean': round(series.mean(), 2),
        'Std Dev': round(series.std(), 2),
        'Min': round(series.min(), 2),
        '25% (Q1)': round(series.quantile(0.25), 2),
        'Median': round(series.median(), 2),
        '75% (Q3)': round(series.quantile(0.75), 2),
        'Max': round(series.max(), 2),
        'IQR': round(series.quantile(0.75) - series.quantile(0.25), 2)
    }

print("--- TABLE 1: PRE-JOIN / UNWRANGLED DESCRIPTIVES ---")
stats_pre_q36_raw = get_stats(q36_raw['Data_Value'].dropna(), "Raw Q036 (All Stratifications)")
stats_pre_q36_tot = get_stats(q36_sub['Obesity_Rate'].dropna(), "Unjoined Q036 Total Aggregate")
stats_pre_q47_tot = get_stats(q47_sub['Inactivity_Rate'].dropna(), "Unjoined Q047 Total Aggregate")

df_table1 = pd.DataFrame([stats_pre_q36_raw, stats_pre_q36_tot, stats_pre_q47_tot])
print(df_table1.to_string(index=False))

print("\n--- TABLE 2: POST-JOIN / CLEANED DESCRIPTIVES ---")
stats_post_q36 = get_stats(merged_clean['Obesity_Rate'], "Cleaned Joined Obesity (Q036)")
stats_post_q47 = get_stats(merged_clean['Inactivity_Rate'], "Cleaned Joined Inactivity (Q047)")
stats_post_n = get_stats(merged_clean['Obesity_Sample'], "Sample Size per State-Year Cohort")

df_table2 = pd.DataFrame([stats_post_q36, stats_post_q47, stats_post_n])
print(df_table2.to_string(index=False))