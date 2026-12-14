from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
from Model_building import (
    OBESITY_COL,
    INACTIVITY_COL,
    FEATURES,
    regression_model,
    clustering_model,
    pca_model,
)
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

DF = pd.read_csv(DATA_PATH)
for col in [OBESITY_COL, INACTIVITY_COL, "YearStart"]:
    DF[col] = pd.to_numeric(DF[col], errors="coerce")
DF = DF.dropna(subset=["YearStart"]).copy()
DF["YearStart"] = DF["YearStart"].astype(int)
overweight = pd.read_csv(ROOT / "overweight_2021_2022.csv")
DF = DF.merge(
    overweight, on=["YearStart", "LocationAbbr"], how="left", validate="one_to_one"
)
YEARS = sorted(DF.YearStart.unique().tolist())
STATES = dict(
    DF[["LocationAbbr", "LocationDesc"]]
    .drop_duplicates()
    .sort_values("LocationDesc")
    .itertuples(index=False, name=None)
)
METRICS = {OBESITY_COL: "Adult obesity", INACTIVITY_COL: "Physical inactivity"}
TEAL, BLUE, GOLD = "#087f8c", "#58589c", "#bd601e"


def complete(d):
    return d.dropna(subset=[OBESITY_COL, INACTIVITY_COL])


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


states, solutions, separation, best_k, agreement = clustering_model(DF)
comparison, axes = pca_model(DF)


def summary_table(frame):
    return ui.div(
        ui.HTML(
            frame.to_html(index=False, border=0, classes="table table-striped table-sm")
        ),
        class_="table-responsive",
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
                "metric", "Measure for ranking & distribution", METRICS, selected=OBESITY_COL
            ),
            ui.input_slider("top_n", "Number of ranked states", 5, 25, 10, step=5),
            ui.input_slider("bins", "Histogram bins", 5, 30, 15, step=5),
            ui.input_switch("show_fit", "Show fitted line in scatterplot", True),
            ui.hr(),
            ui.p(
                "Year range affects the overview, charts and data table. Regression uses the selected states and its own year. Clustering and PCA use the original Part 2 samples.",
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
                    "What changed when INACTIVITY_COL added overweight prevalence?",
                    ui.p(
                        "In 2022, adding overweight prevalence reduced average validation error from 2.18 to 1.99 percentage points. Compare models in Regression, explore state profiles in Clustering, or check whether the pattern held across years in PCA."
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
                "Regression",
                panel(
                    "Cross-sectional linear regression",
                    ui.input_select(
                        "model_year",
                        "Model survey year",
                        choices={str(y): str(y) for y in YEARS},
                        selected=str(2022 if 2022 in YEARS else YEARS[-1]),
                    ),
                    ui.p(
                        "Predict obesity prevalence from inactivity prevalence in the selected year. The fit uses the selected states with both estimates available. INACTIVITY_COL repeat five-fold validation ten times, comparing regression with the mean obesity rate in each training fold. Errors are in percentage points (pp)."
                    ),
                ),
                ui.layout_columns(
                    panel(
                        "Inactivity-only fit",
                        ui.output_plot("model_plot", height="370px"),
                    ),
                    panel("Inactivity-only summary", ui.output_ui("model_summary")),
                    col_widths=[7, 5],
                ),
                panel(
                    "Validation errors · lower is better",
                    ui.output_table("validation"),
                    ui.p(
                        "The Part 2 extract includes overweight estimates for 2021 and 2022. All models in a comparison use the same states and folds.",
                        class_="note",
                    ),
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
                "Clustering",
                panel(
                    "State profiles in 2022",
                    ui.p(
                        "INACTIVITY_COL standardized obesity, overweight and inactivity rates for all 50 states. Compare groups using their average rates. The plot shows two of the three measures."
                    ),
                    ui.input_radio_buttons(
                        "groups",
                        "Number of clusters",
                        [str(k) for k in solutions],
                        selected=str(best_k),
                        inline=True,
                    ),
                    ui.output_plot("cluster_plot", height="345px"),
                    ui.output_table("profile_table"),
                    ui.output_text("stability"),
                ),
            ),
            ui.nav_panel(
                "PCA",
                panel(
                    "Did the same pattern appear in both years?",
                    ui.p(
                        "INACTIVITY_COL compared the 49 states with complete estimates in both years. Florida lacked 2021 estimates. INACTIVITY_COL standardized the three measures within each year and oriented the first component toward higher obesity."
                    ),
                    ui.output_plot("pca_plot", height="280px"),
                    ui.p(
                        "First component weights and percentage of variation explained"
                    ),
                    ui.output_table("pca_table"),
                    ui.p(
                        f"The first component captured about 73% of the variation in both years. Higher scores corresponded to higher obesity and inactivity and a lower share in the separate overweight category. The two component directions were nearly identical (cosine similarity {np.dot(*axes):.4f})."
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
                        "Click headers to sort or use the column filters. Complete pairs require obesity and inactivity. The supplemental overweight data cover 2021 and 2022 only.",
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
            card("Mean obesity", pct(OBESITY_COL)),
            card("Mean inactivity", pct(INACTIVITY_COL)),
            col_widths=[3, 3, 3, 3],
        )

    def trend_chart():
        d = paired()
        if d.empty:
            return empty_plot()
        a = (
            d.groupby("YearStart")[[OBESITY_COL, INACTIVITY_COL]]
            .mean()
            .reindex(range(int(input.years()[0]), int(input.years()[1]) + 1))
        )
        fig, ax = figure("Survey year", "Mean prevalence (%)")
        ax.plot(a.index, a[OBESITY_COL], color=TEAL, marker="o", label="Obesity")
        ax.plot(a.index, a[INACTIVITY_COL], color=BLUE, marker="o", label="Inactivity")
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
        ax.scatter(d[INACTIVITY_COL], d[OBESITY_COL], color=TEAL, alpha=0.55, s=24, edgecolors="none")
        if input.show_fit() and d[INACTIVITY_COL].nunique() > 1 and d[OBESITY_COL].nunique() > 1:
            lr = stats.linregress(d[INACTIVITY_COL], d[OBESITY_COL])
            x = np.linspace(d[INACTIVITY_COL].min(), d[INACTIVITY_COL].max(), 100)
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
        ax.barh(a.index, a.values, color=TEAL if m == OBESITY_COL else BLUE)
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
            color=TEAL if m == OBESITY_COL else BLUE,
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
        return regression_model(d[d.YearStart == int(input.model_year())])

    @render.plot
    def model_plot():
        m = model()
        if m is None:
            return empty_plot(
                "Select at least six states with complete, varying estimates."
            )
        d = m["data"]
        fig, ax = figure("Physical inactivity (%)", "Adult obesity (%)")
        ax.scatter(d[INACTIVITY_COL], d[OBESITY_COL], color=TEAL, alpha=0.8, s=30)
        x = np.linspace(d[INACTIVITY_COL].min(), d[INACTIVITY_COL].max(), 100)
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
        best = m["errors"].sort_values("RMSE (pp)").iloc[0]
        return (
            f"In {input.model_year()}, one percentage point higher inactivity was associated with "
            f"{abs(m['slope']):.2f} percentage points {direction} obesity prevalence. "
            f"The simple regression explained {m['r2']:.1%} of the variation across these states. "
            f"The lowest validation RMSE was {best['RMSE (pp)']:.2f} percentage points ({best['Model']})."
        )

    @render.ui
    def validation():
        if model() is not None:
            return summary_table(model()["errors"].round(2))

    @reactive.calc
    def grouped():
        return states.assign(Group=solutions[int(input.groups())] + 1)

    @render.ui
    def profile_table():
        groups = grouped().groupby("Group")
        profiles = groups[FEATURES].mean().round(2).add_suffix(" (%)")
        profiles.insert(0, "States", groups.size())
        return summary_table(profiles.reset_index())

    @render.plot
    def cluster_plot():
        fig, ax = figure("Physical inactivity (%)", "Adult obesity (%)")
        for group, rows in grouped().groupby("Group"):
            ax.scatter(rows.Inactivity, rows.Obesity, label=f"Group {group}", s=34)
        ax.legend(frameon=False, ncol=2, fontsize=8)
        return fig

    @render.text
    def stability():
        k = int(input.groups())
        return (
            f"Silhouette score for {k} groups: {separation[k]:.3f}. "
            f"Among 2–5 groups, {best_k} had the highest score ({separation[best_k]:.3f}). "
            f"For that solution, the minimum adjusted Rand index across 50 leave-one-state-out refits was {min(agreement):.2f}. "
            "Group membership was stable even though the profiles overlap."
        )

    @render.plot
    def pca_plot():
        fig, ax = figure("First component weights")
        comparison[FEATURES].T.plot.barh(ax=ax, color=[TEAL, BLUE])
        ax.axvline(0, color="#526777", linewidth=0.8)
        ax.legend(frameon=False)
        return fig

    @render.ui
    def pca_table():
        return summary_table(comparison.reset_index().round(3))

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
                OBESITY_COL,
                INACTIVITY_COL,
                "Overweight",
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
                OBESITY_COL: "Obesity (%)",
                INACTIVITY_COL: "Inactivity (%)",
                "Overweight": "Overweight (%)",
                "Sample_Size_Obesity": "Obesity sample",
                "Sample_Size_Inactivity": "Inactivity sample",
                "complete_pair": "Complete pair",
            }
        )
        return render.DataGrid(d, filters=True, height="520px")


app = App(app_ui, server)

if __name__ == "__main__":
    app.run(launch_browser=True)