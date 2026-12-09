from pathlib import Path
import sqlite3

import pandas as pd


DATA = Path(__file__).resolve().parents[1] / "Data"
STATES = """
AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO
MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY
""".split()
MEASURES = ["Data_Value", "Sample_Size", "Low_Confidence_Limit", "High_Confidence_Limit"]


def main():
    raw = pd.read_csv(DATA / "Nutrition_Physical_Activity_Obesity.csv", dtype="string")
    raw.columns = raw.columns.str.strip()
    for column in ["LocationAbbr", "LocationDesc", "QuestionID", "StratificationCategory1"]:
        raw[column] = raw[column].str.strip()

    # Match Code/b: compare statewide totals for the same two survey questions.
    keys = ["LocationAbbr", "LocationDesc", "YearStart", "QuestionID"]
    selected = raw.loc[
        raw["LocationAbbr"].isin(STATES)
        & raw["QuestionID"].isin(["Q036", "Q047"])
        & raw["StratificationCategory1"].eq("Total"),
        keys + MEASURES,
    ].copy()
    selected["YearStart"] = pd.to_numeric(selected["YearStart"]).astype("Int64")
    if selected.empty or selected[keys].isna().any().any():
        raise ValueError("Check the state, year and question identifiers in the source.")
    if selected.duplicated(["LocationAbbr", "YearStart", "QuestionID"]).any():
        raise ValueError("More than one statewide estimate for a state, year and question.")

    for column in MEASURES:
        values = selected[column].str.strip().replace("", pd.NA)
        selected[column] = pd.to_numeric(values.str.replace(",", "", regex=False))
    for column in ["Data_Value", "Low_Confidence_Limit", "High_Confidence_Limit"]:
        if (~selected[column].dropna().between(0, 100)).any():
            raise ValueError(f"Percentage outside 0–100 in {column}")
    selected["Sample_Size"] = selected["Sample_Size"].astype("Int64")

    before = selected.groupby("QuestionID")["Data_Value"].describe()
    print("Statewide estimates before joining")
    print(before.round(2).to_string())

    # Create one slot for each state and survey year, including missing estimates.
    states = selected[["LocationAbbr", "LocationDesc"]].drop_duplicates()
    if set(states["LocationAbbr"]) != set(STATES) or states["LocationAbbr"].duplicated().any():
        raise ValueError("Expected one state name for each of the 50 state codes.")
    with sqlite3.connect(":memory:") as db:
        selected.to_sql("estimates", db, index=False)
        states.to_sql("states", db, index=False)
        cleaned = pd.read_sql_query("""
            SELECT s.LocationAbbr, s.LocationDesc, y.YearStart,
                   o.Data_Value AS Data_Value_Obesity,
                   o.Sample_Size AS Sample_Size_Obesity,
                   o.Low_Confidence_Limit AS Low_Confidence_Limit_Obesity,
                   o.High_Confidence_Limit AS High_Confidence_Limit_Obesity,
                   (o.Data_Value IS NULL) AS Suppressed_Obesity,
                   i.Data_Value AS Data_Value_Inactivity,
                   i.Sample_Size AS Sample_Size_Inactivity,
                   i.Low_Confidence_Limit AS Low_Confidence_Limit_Inactivity,
                   i.High_Confidence_Limit AS High_Confidence_Limit_Inactivity,
                   (i.Data_Value IS NULL) AS Suppressed_Inactivity,
                   (o.Data_Value IS NOT NULL AND i.Data_Value IS NOT NULL) AS complete_pair
            FROM states AS s
            CROSS JOIN (SELECT DISTINCT YearStart FROM estimates) AS y
            LEFT JOIN estimates AS o ON o.LocationAbbr = s.LocationAbbr
                AND o.YearStart = y.YearStart AND o.QuestionID = 'Q036'
            LEFT JOIN estimates AS i ON i.LocationAbbr = s.LocationAbbr
                AND i.YearStart = y.YearStart AND i.QuestionID = 'Q047'
            ORDER BY y.YearStart, s.LocationAbbr
        """, db)

    # Keep incomplete rows in the export. Use complete pairs for this summary only.
    complete = cleaned.loc[cleaned["complete_pair"].eq(1)]
    print("\nComplete pairs after joining")
    print(complete[["Data_Value_Obesity", "Data_Value_Inactivity"]].describe().round(2))
    output = DATA / "python_sql_cleaned_obesity_inactivity.csv"
    cleaned.to_csv(output, index=False)
    print(f"\n{len(raw):,} raw rows -> {len(cleaned)} state-years, "
          f"{len(complete)} complete pairs. Saved {output.name}")


if __name__ == "__main__":
    main()