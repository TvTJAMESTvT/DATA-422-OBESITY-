from pathlib import Path

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Create workbook for Data Dictionary
wb = openpyxl.Workbook()

# Setup styles
header_fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
title_font = Font(name="Calibri", size=14, bold=True, color="1F497D")
section_font = Font(name="Calibri", size=11, bold=True, color="1F497D")
regular_font = Font(name="Calibri", size=10)
thin_border = Border(
    left=Side(style='thin', color='D9D9D9'),
    right=Side(style='thin', color='D9D9D9'),
    top=Side(style='thin', color='D9D9D9'),
    bottom=Side(style='thin', color='D9D9D9')
)

# ----------------------------------------------------
# TAB 1: Dataset_Metadata
# ----------------------------------------------------
ws_meta = wb.active
ws_meta.title = "Dataset_Metadata"
ws_meta.views.sheetView[0].showGridLines = True

meta_data = [
    ["Metadata Field", "Value / Description"],
    ["Dataset Name", "Nutrition, Physical Activity, and Obesity - Behavioral Risk Factor Surveillance System"],
    ["Data Source Organization", "Centers for Disease Control and Prevention (CDC) / DNPAO"],
    ["Data Catalog URL", "https://catalog.data.gov/dataset/nutrition-physical-activity-and-obesity-behavioral-risk-factor-surveillance-system"],
    ["Socrata API Endpoint", "https://data.cdc.gov/api/views/hn4x-zwk7"],
    ["Temporal Coverage", "2011 – 2025"],
    ["Geographic Scope", "50 U.S. States, Washington D.C., Puerto Rico, Guam, U.S. Virgin Islands, U.S. Aggregate"],
    ["Primary Analysis Scope", "50 U.S. States (Excluding territories and national aggregates)"],
    ["Raw Row / Column Count", "118,580 rows, 33 columns"],
    ["Cleaned Matched Scope", "750 State-Year observations (742 complete pairs after listwise missingness drop)"],
    ["Primary Indicators Isolate", "Q036 (Adult Obesity BMI >= 30) & Q047 (No Leisure-Time Physical Activity)"],
    ["Primary Stratification", "Total (Statewide Aggregate)"]
]

ws_meta.cell(row=1, column=1, value="PROJECT DATASET METADATA & ARCHITECTURE OVERVIEW").font = title_font
ws_meta.row_dimensions[1].height = 25

for r_idx, row in enumerate(meta_data, start=3):
    for c_idx, val in enumerate(row, start=1):
        cell = ws_meta.cell(row=r_idx, column=c_idx, value=val)
        cell.font = header_font if r_idx == 3 else regular_font
        cell.border = thin_border
        if r_idx == 3:
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")
        else:
            cell.alignment = Alignment(horizontal="left", vertical="center")
    ws_meta.row_dimensions[r_idx].height = 20

# ----------------------------------------------------
# TAB 2: Obesity_Table (Q036)
# ----------------------------------------------------
ws_q36 = wb.create_sheet(title="Obesity_Table_Q036")
ws_q36.views.sheetView[0].showGridLines = True

q36_headers = ["Column Name", "Data Type", "Key Type", "Description / Definition", "Allowed Values / Range", "Example Value"]
q36_rows = [
    ["LocationAbbr", "String", "Primary Key (Composite Pt 1)", "Two-letter state postal abbreviation", "50 U.S. State Codes (e.g. AL, WY)", "WA"],
    ["YearStart", "Integer", "Primary Key (Composite Pt 2)", "Survey collection start year", "2011 to 2025", "2023"],
    ["LocationDesc", "String", "Attribute", "Full name of U.S. State", "50 State Names", "Washington"],
    ["Data_Value_Obesity", "Float", "Metric (Response Variable Y)", "Prevalence percentage of adults with BMI >= 30", "20.0 to 45.0 (%)", "34.2"],
    ["Sample_Size_Obesity", "Integer", "Attribute", "Number of respondents surveyed for cohort", "500 to 25,000+", "4210"],
    ["Low_Confidence_Limit_Obesity", "Float", "Attribute", "Lower bound of 95% Confidence Interval", "18.0 to 43.0 (%)", "32.1"],
    ["High_Confidence_Limit_Obesity", "Float", "Attribute", "Upper bound of 95% Confidence Interval", "22.0 to 47.0 (%)", "36.4"]
]

ws_q36.cell(row=1, column=1, value="TABLE: Obesity_Table (CDC BRFSS Question Q036)").font = title_font
for c_idx, val in enumerate(q36_headers, start=1):
    cell = ws_q36.cell(row=3, column=c_idx, value=val)
    cell.font = header_font
    cell.fill = header_fill
    cell.alignment = Alignment(horizontal="center", vertical="center")
    cell.border = thin_border

for r_idx, row in enumerate(q36_rows, start=4):
    for c_idx, val in enumerate(row, start=1):
        cell = ws_q36.cell(row=r_idx, column=c_idx, value=val)
        cell.font = regular_font
        cell.border = thin_border
        cell.alignment = Alignment(horizontal="left", vertical="center")

# ----------------------------------------------------
# TAB 3: Inactivity_Table (Q047)
# ----------------------------------------------------
ws_q47 = wb.create_sheet(title="Inactivity_Table_Q047")
ws_q47.views.sheetView[0].showGridLines = True

q47_headers = ["Column Name", "Data Type", "Key Type", "Description / Definition", "Allowed Values / Range", "Example Value"]
q47_rows = [
    ["LocationAbbr", "String", "Primary Key (Composite Pt 1)", "Two-letter state postal abbreviation", "50 U.S. State Codes", "WA"],
    ["YearStart", "Integer", "Primary Key (Composite Pt 2)", "Survey collection start year", "2011 to 2025", "2023"],
    ["LocationDesc", "String", "Attribute", "Full name of U.S. State", "50 State Names", "Washington"],
    ["Data_Value_Inactivity", "Float", "Metric (Predictor Variable X)", "Prevalence % of adults reporting no leisure-time activity", "15.0 to 40.0 (%)", "21.5"],
    ["Sample_Size_Inactivity", "Integer", "Attribute", "Number of respondents surveyed for cohort", "500 to 25,000+", "4205"],
    ["Low_Confidence_Limit_Inactivity", "Float", "Attribute", "Lower bound of 95% Confidence Interval", "13.0 to 38.0 (%)", "19.8"],
    ["High_Confidence_Limit_Inactivity", "Float", "Attribute", "Upper bound of 95% Confidence Interval", "17.0 to 42.0 (%)", "23.2"]
]

ws_q47.cell(row=1, column=1, value="TABLE: Inactivity_Table (CDC BRFSS Question Q047)").font = title_font
for c_idx, val in enumerate(q47_headers, start=1):
    cell = ws_q47.cell(row=3, column=c_idx, value=val)
    cell.font = header_font
    cell.fill = header_fill
    cell.alignment = Alignment(horizontal="center", vertical="center")
    cell.border = thin_border

for r_idx, row in enumerate(q47_rows, start=4):
    for c_idx, val in enumerate(row, start=1):
        cell = ws_q47.cell(row=r_idx, column=c_idx, value=val)
        cell.font = regular_font
        cell.border = thin_border
        cell.alignment = Alignment(horizontal="left", vertical="center")

# Auto-adjust column widths for all sheets
for sheet in wb.worksheets:
    for col in sheet.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        sheet.column_dimensions[col_letter].width = max(max_len + 3, 12)

output_path = Path(__file__).resolve().parent.parent / "Data" / "Team1_Tran_Data_Dictionary.xlsx"
wb.save(output_path)
print(f"Saved {output_path} successfully!")