"""DATA 422 final — interactive exploration of CDC BRFSS state estimates."""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import RepeatedKFold, cross_validate
from shiny import App, reactive, render, ui

ROOT = Path(__file__).resolve().parent
DATA_PATH = next(
    (
        p
        for p in (
            ROOT.parent / "Data" / "sql_cleaned_obesity_inactivity.csv",
            ROOT / "sql_cleaned_obesity_inactivity.csv",
            ROOT / "Data" / "sql_cleaned_obesity_inactivity.csv",
        )
        if p.is_file()
    ),
    None,
)
if DATA_PATH is None:
    raise FileNotFoundError(
        "Place this app in the Final directory of the repository, next to the Data directory."
    )

O, I = "Data_Value_Obesity", "Data_Value_Inactivity"
DF = pd.read_csv(DATA_PATH)
for col in [O, I, "YearStart"]:
    DF[col] = pd.to_numeric(DF[col], errors="coerce")
DF = DF.dropna(subset=["YearStart"]).copy()
DF["YearStart"] = DF["YearStart"].astype(int)
YEARS = sorted(DF.YearStart.unique().tolist())
STATES = dict(
    DF[["LocationAbbr", "LocationDesc"]]
    .drop_duplicates()
    .sort_values("LocationDesc")
    .itertuples(index=False, name=None)
)
METRICS = {O: "Adult obesity", I: "Physical inactivity"}
TEAL, BLUE, GOLD = "#087f8c", "#58589c", "#bd601e"


def complete(d):
    return d.dropna(subset=[O, I])


def figure(xlabel="", ylabel=""):
    fig, ax = plt.subplots(layout="tight")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=0.18)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    return fig, ax


def empty_plot(message="No observations for this selection."):
    fig, ax = figure()
    ax.text(
        0.5, 0.5, message, ha="center", va="center", transform=ax.transAxes, wrap=True
    )
    ax.set_axis_off()
    return fig


def model_results(d):
    """One survey year, one observation per state; no pooled state-year inference."""
    d = complete(d).sort_values("LocationAbbr")
    if len(d) < 6 or d[I].nunique() < 2 or d[O].nunique() < 2:
        return None
    x = d[[I]].to_numpy()
    y = d[O].to_numpy()
    fit = LinearRegression().fit(x, y)
    lr = stats.linregress(x[:, 0], y)
    cv = RepeatedKFold(n_splits=5, n_repeats=10, random_state=42)
    splits = list(cv.split(x))
    scoring = {"rmse": "neg_root_mean_squared_error", "mae": "neg_mean_absolute_error"}
    scores = cross_validate(LinearRegression(), x, y, cv=splits, scoring=scoring)
    baseline = cross_validate(
        DummyRegressor(strategy="mean"), x, y, cv=splits, scoring=scoring
    )
    margin = stats.t.ppf(0.975, len(y) - 2) * lr.stderr
    return dict(
        data=d,
        fit=fit,
        n=len(y),
        slope=lr.slope,
        intercept=lr.intercept,
        r2=fit.score(x, y),
        p=lr.pvalue,
        low=lr.slope - margin,
        high=lr.slope + margin,
        rmse=-scores["test_rmse"].mean(),
        mae=-scores["test_mae"].mean(),
        base_rmse=-baseline["test_rmse"].mean(),
        base_mae=-baseline["test_mae"].mean(),
    )


def panel(title, *body):
    return ui.card(ui.card_header(title), *body, full_screen=True)


app_ui = ui.page_fluid(
    ui.tags.style("""
    :root {--bs-body-bg: #f4f7fa; --bs-body-color: #183247; --bs-primary: #087f8c;}
    .container-fluid {max-width: 1560px; padding: 24px;}
    .hero {background: #183247; color: white; border-radius: 12px; padding: 24px 30px; margin-bottom: 18px;}
    .hero h1 {font-size: clamp(1.5rem,3vw,2.3rem); margin-bottom: 8px; font-weight: 700;}
    .hero p {margin:0;color:#dbe9f0;}
    .card {border: 1px solid #d9e4eb; box-shadow: 0 2px 6px #1832470a; margin-bottom: 12px;}
    .card-header {font-weight: 650; background:#fff; color:#183247;}
    .stat {background:white; border:1px solid #d9e4eb; border-top:4px solid #087f8c; border-radius:9px;padding:16px; height:100%;}
    .stat strong {display:block; font-size:1.8rem; color:#087f8c;}
    .stat span {font-size:.86rem;color:#40596b;}
    .note {font-size:.88rem;color:#526777;}
    .nav-tabs {margin-bottom:16px; --bs-nav-link-color:#28475b;}
    .nav-tabs .nav-link.active {font-weight:650; color:#07666f; border-bottom:3px solid #087f8c;}
    .bslib-sidebar-layout {background:white;}
    .main {background:#f4f7fa;}
    #kpis {margin-bottom:16px;}
    @media(max-width:700px){.container-fluid{padding:8px}.hero{padding:16px}.stat{padding:8px}.stat strong{font-size:1.3rem}}
    """),
    ui.div(
        ui.h1("Adult obesity & physical inactivity"),
        ui.p("DATA 422   •   Team Solo Tran   /   CDC BRFSS   /   2011–2025"),
        class_="hero",
    ),
    ui.layout_sidebar(
        ui.sidebar(
            ui.h4("Filters"),
            ui.input_slider(
                "years",
                "Survey year range",
                min(YEARS),
                max(YEARS),
                (min(YEARS), max(YEARS)),
                step=1,
                sep="",
            ),
            ui.input_selectize(
                "states",
                "States (blank selects all 50)",
                choices=STATES,
                selected=[],
                multiple=True,
            ),
            ui.input_radio_buttons(
                "metric", "Measure for ranking & distribution", METRICS, selected=O
            ),
            ui.input_slider("top_n", "Number of ranked states", 5, 25, 10, step=5),
            ui.input_slider("bins", "Histogram bins", 5, 30, 15, step=5),
            ui.input_switch("show_fit", "Show fitted line in scatterplot", True),
            ui.hr(),
            ui.p(
                "Year range affects the overview, charts and data table. The model uses its own survey-year selector and the same state filter.",
                class_="note",
            ),
            width=285,
        ),
        ui.navset_tab(
            ui.nav_panel(
                "Overview",
                ui.output_ui("kpis"),
                panel(
                    "Average prevalence by survey year",
                    ui.output_plot("overview_trend", height="285px"),
                    ui.p(
                        "Each state with both measures gets equal weight. Gaps indicate missing estimates.",
                        class_="note",
                    ),
                ),
                panel(
                    "Research questions",
                    ui.h5(
                        "How are adult obesity and physical inactivity related across U.S. states?"
                    ),
                    ui.p(
                        "Explore how both measures change over time, how state profiles differ, and whether inactivity helps predict statewide obesity prevalence."
                    ),
                    ui.h5("Data and scope"),
                    ui.p(
                        "Source: CDC Behavioral Risk Factor Surveillance System (BRFSS), Nutrition, Physical Activity and Obesity. The cleaned SQL export contains statewide total estimates for 50 states."
                    ),
                    ui.tags.ul(
                        ui.tags.li("Q036: adults with BMI of 30 or more."),
                        ui.tags.li(
                            "Q047: adults reporting no leisure-time physical activity."
                        ),
                        ui.tags.li(
                            "One row per state and survey year; values are percentages. Missing or suppressed estimates remain missing."
                        ),
                    ),
                    ui.a(
                        "CDC source dataset",
                        href="https://data.cdc.gov/dataset/Nutrition-Physical-Activity-and-Obesity-Behavioral/hn4x-zwk7",
                        target="_blank",
                    ),
                    ui.p(
                        "Averages are unweighted across available state-years, not national population estimates. State-level associations do not establish individual-level causality.",
                        class_="note",
                    ),
                ),
                panel(
                    "How to use this dashboard",
                    ui.p(
                        "Use the sidebar to select years or states. Compare charts in Visualizations, inspect a single-year regression and validation results in Model, and sort or filter the underlying rows in Data Explorer."
                    ),
                ),
            ),
            ui.nav_panel(
                "Visualizations",
                ui.layout_columns(
                    panel(
                        "Annual trends",
                        ui.output_plot("trend", height="350px"),
                        ui.p(
                            "Unweighted means using complete state-year pairs; changing coverage may affect trends.",
                            class_="note",
                        ),
                    ),
                    panel(
                        "Obesity versus inactivity",
                        ui.output_plot("scatter", height="350px"),
                        ui.p(
                            "Each point is a complete state-year pair; pooled fit is descriptive only.",
                            class_="note",
                        ),
                    ),
                    col_widths=[6, 6],
                ),
                ui.layout_columns(
                    panel(
                        "Highest state averages",
                        ui.output_plot("ranking", height="390px"),
                        ui.p(
                            "Average across selected years, using complete pairs.",
                            class_="note",
                        ),
                    ),
                    panel(
                        "Distribution of rates",
                        ui.output_plot("histogram", height="390px"),
                        ui.p(
                            "Each observation is a state-year, not an individual respondent.",
                            class_="note",
                        ),
                    ),
                    col_widths=[6, 6],
                ),
            ),
            ui.nav_panel(
                "Model",
                panel(
                    "Cross-sectional linear regression",
                    ui.input_select(
                        "model_year",
                        "Model survey year",
                        choices={str(y): str(y) for y in YEARS},
                        selected=str(2022 if 2022 in YEARS else YEARS[-1]),
                    ),
                    ui.p(
                        "Predict obesity prevalence from inactivity prevalence in the selected year. The fit uses the selected states with both estimates available. I repeat five-fold validation ten times, comparing regression with the mean obesity rate in each training fold. Errors are in percentage points (pp)."
                    ),
                ),
                ui.layout_columns(
                    panel("Fitted model", ui.output_plot("model_plot", height="370px")),
                    panel("Model summary", ui.output_ui("model_summary")),
                    col_widths=[7, 5],
                ),
                panel(
                    "Interpretation and limitations",
                    ui.output_text("interpretation"),
                    ui.p(
                        "The coefficient is an association in percentage points. Conventional OLS uncertainty assumes independent, homoscedastic errors; geographic dependence, survey uncertainty and omitted factors are not modeled. Cross-validation is internal validation, not a forecast of future years. No causal claims are made.",
                        class_="note",
                    ),
                ),
            ),
            ui.nav_panel(
                "Data Explorer",
                panel(
                    "Underlying state-year estimates",
                    ui.output_text("table_count"),
                    ui.output_data_frame("data_table"),
                    ui.p(
                        "Sort by clicking column headings or use the grid filters. Missing values are retained here, even when excluded from complete-pair analyses.",
                        class_="note",
                    ),
                ),
            ),
        ),
    ),
    ui.p("Source: CDC BRFSS | DATA 422 • Team Solo Tran", class_="note"),
)


def server(input, output, session):
    @reactive.calc
    def selected_states():
        selected = input.states()
        return DF[DF.LocationAbbr.isin(selected)] if selected else DF

    @reactive.calc
    def filtered():
        start, end = input.years()
        d = selected_states()
        return d[d.YearStart.between(start, end)].copy()

    @reactive.calc
    def paired():
        return complete(filtered())

    @render.ui
    def kpis():
        d, p = filtered(), paired()

        def card(label, value):
            return ui.div(ui.strong(value), ui.span(label), class_="stat")

        def pct(col):
            return f"{p[col].mean():.1f}%" if not p.empty else "—"

        return ui.layout_columns(
            card("States with complete pairs", f"{p.LocationAbbr.nunique()}"),
            card("Complete / total state-years", f"{len(p)} / {len(d)}"),
            card("Mean obesity", pct(O)),
            card("Mean inactivity", pct(I)),
            col_widths=[3, 3, 3, 3],
        )

    def trend_chart():
        d = paired()
        if d.empty:
            return empty_plot()
        a = (
            d.groupby("YearStart")[[O, I]]
            .mean()
            .reindex(range(int(input.years()[0]), int(input.years()[1]) + 1))
        )
        fig, ax = figure("Survey year", "Mean prevalence (%)")
        ax.plot(a.index, a[O], color=TEAL, marker="o", label="Obesity")
        ax.plot(a.index, a[I], color=BLUE, marker="o", label="Inactivity")
        ax.legend(frameon=False, loc="upper left", ncol=2)
        ax.margins(y=0.23)
        ax.ticklabel_format(axis="x", style="plain", useOffset=False)
        ax.set_xticks(a.index[:: max(1, (len(a) + 7) // 8)])
        return fig

    @render.plot
    def overview_trend():
        return trend_chart()

    @render.plot
    def trend():
        return trend_chart()

    @render.plot
    def scatter():
        d = paired()
        if d.empty:
            return empty_plot()
        fig, ax = figure("Physical inactivity (%)", "Adult obesity (%)")
        ax.scatter(d[I], d[O], color=TEAL, alpha=0.55, s=24, edgecolors="none")
        if input.show_fit() and d[I].nunique() > 1 and d[O].nunique() > 1:
            lr = stats.linregress(d[I], d[O])
            x = np.linspace(d[I].min(), d[I].max(), 100)
            ax.plot(
                x,
                lr.intercept + lr.slope * x,
                color=GOLD,
                lw=2,
                label=f"Descriptive fit; r = {lr.rvalue:.2f}",
            )
            ax.legend(frameon=False)
        return fig

    @render.plot
    def ranking():
        d = paired()
        m = input.metric()
        if d.empty:
            return empty_plot()
        a = (
            d.groupby("LocationDesc")[m]
            .mean()
            .nlargest(int(input.top_n()))
            .sort_values()
        )
        fig, ax = plt.subplots(layout="tight")
        ax.barh(a.index, a.values, color=TEAL if m == O else BLUE)
        ax.set_xlabel(f"{METRICS[m]} (%)")
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(axis="y", labelsize=8)
        ax.set_xlim(0, max(a.max() * 1.12, 1))
        return fig

    @render.plot
    def histogram():
        d = paired()
        m = input.metric()
        if d.empty:
            return empty_plot()
        fig, ax = figure(f"{METRICS[m]} (%)", "State-year count")
        ax.hist(
            d[m],
            bins=int(input.bins()),
            color=TEAL if m == O else BLUE,
            edgecolor="white",
        )
        ax.axvline(
            d[m].mean(), color=GOLD, ls="--", lw=2, label=f"Mean {d[m].mean():.1f}%"
        )
        ax.legend(frameon=False)
        return fig

    @reactive.calc
    def model():
        d = selected_states()
        return model_results(d[d.YearStart == int(input.model_year())])

    @render.plot
    def model_plot():
        m = model()
        if m is None:
            return empty_plot(
                "Select at least six states with complete, varying estimates."
            )
        d = m["data"]
        fig, ax = figure("Physical inactivity (%)", "Adult obesity (%)")
        ax.scatter(d[I], d[O], color=TEAL, alpha=0.8, s=30)
        x = np.linspace(d[I].min(), d[I].max(), 100)
        ax.plot(
            x, m["intercept"] + m["slope"] * x, color=GOLD, lw=2, label="OLS regression"
        )
        ax.legend(frameon=False)
        ax.set_title(f'{input.model_year()} | {m["n"]} states', loc="left", fontsize=11)
        return fig

    @render.ui
    def model_summary():
        m = model()
        if m is None:
            return ui.p(
                "Not enough complete, varying state estimates to fit and validate the model."
            )
        rows = [
            ("States", str(m["n"])),
            ("Intercept", f"{m['intercept']:.3f}"),
            ("Inactivity slope", f"{m['slope']:.3f}"),
            ("Slope 95% CI", f"{m['low']:.3f} to {m['high']:.3f}"),
            ("Slope p-value", f"{m['p']:.3g}"),
            ("In-sample R²", f"{m['r2']:.3f}"),
            ("5-fold CV RMSE (pp)", f"{m['rmse']:.2f}"),
            ("Baseline CV RMSE (pp)", f"{m['base_rmse']:.2f}"),
            ("5-fold CV MAE (pp)", f"{m['mae']:.2f}"),
            ("Baseline CV MAE (pp)", f"{m['base_mae']:.2f}"),
        ]
        return ui.tags.table(
            ui.tags.tbody(
                *[
                    ui.tags.tr(ui.tags.th(k, scope="row"), ui.tags.td(v))
                    for k, v in rows
                ]
            ),
            class_="table table-sm table-striped",
        )

    @render.text
    def interpretation():
        m = model()
        if m is None:
            return "Select more states to estimate a model."
        direction = "higher" if m["slope"] >= 0 else "lower"
        comparison = "lower" if m["rmse"] < m["base_rmse"] else "no lower"
        return f"For the selected states in {input.model_year()}, a one-percentage-point higher inactivity rate is associated with {abs(m['slope']):.2f} percentage points {direction} obesity prevalence. The model explains {m['r2']:.1%} of the observed variation in this sample. Its mean validation RMSE is {comparison} than the baseline's ({m['rmse']:.2f} vs. {m['base_rmse']:.2f} percentage points)."

    @render.text
    def table_count():
        d = filtered()
        return f"{len(d)} state-year records, {len(complete(d))} complete pairs before grid-level filters."

    @render.data_frame
    def data_table():
        d = filtered()[
            [
                "LocationAbbr",
                "LocationDesc",
                "YearStart",
                O,
                I,
                "Sample_Size_Obesity",
                "Sample_Size_Inactivity",
                "complete_pair",
            ]
        ].copy()
        d = d.rename(
            columns={
                "LocationAbbr": "State code",
                "LocationDesc": "State",
                "YearStart": "Year",
                O: "Obesity (%)",
                I: "Inactivity (%)",
                "Sample_Size_Obesity": "Obesity sample",
                "Sample_Size_Inactivity": "Inactivity sample",
                "complete_pair": "Complete pair",
            }
        )
        return render.DataGrid(d, filters=True, height="520px")


app = App(app_ui, server)
