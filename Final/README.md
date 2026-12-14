# Adult obesity and physical inactivity across U.S. states

**DATA 422 · Final project · Team Solo · Tran**

How closely does the percentage of adults reporting no leisure-time physical activity track adult obesity prevalence across states? This Shiny for Python app explores CDC Behavioral Risk Factor Surveillance System (BRFSS) estimates for 2011–2025.

## Run locally

Download or clone the full repository. From its root, use Python 3.12 and run the following commands in a terminal.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r Final/requirements.txt
python -m shiny run --launch-browser Final/TeamSolo_Tran_Final.py
```

On Windows, use `py -3.12 -m venv .venv` and activate with `.venv\Scripts\Activate.ps1` in PowerShell. The app reads the [cleaned CSV](../Data/sql_cleaned_obesity_inactivity.csv) relative to the script. The repository already includes the data.

## Explore the results

- **Overview** shows coverage and unweighted means. Select a year range or one or more states. Clear the state selector to restore all 50.
- **Visualizations** shows trends, the association between rates, state rankings and a histogram. Switch the measure, change the number of states or bins, or toggle the fitted line.
- **Model** uses the selected states and a separate survey year. In 2022, inactivity reduced mean absolute error from 3.22 to 2.18 percentage points compared with predicting the training-state mean. The app refits the regression and repeats five-fold validation ten times on identical splits for both models. Select at least six states with complete, varying estimates.
- **Data Explorer** lets you sort and filter the original state-year estimates, including incomplete records.

## Reading the data

The [CDC BRFSS dataset](https://data.cdc.gov/d/hn4x-zwk7) supplies statewide adult obesity (Q036) and no leisure-time physical activity (Q047). Of 750 state-years, 742 have both estimates. Charts and models use complete pairs. Coverage can change by year. The results describe associations across states and cannot establish individual causation. Validation measures same-year prediction across held-out states.
