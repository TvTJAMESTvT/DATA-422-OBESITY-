import pandas as pd
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import RepeatedKFold, cross_validate

OBESITY_COL = "Data_Value_Obesity"
INACTIVITY_COL = "Data_Value_Inactivity"
FEATURES = ["Obesity", "Overweight", "Inactivity"]


def regression_model(df): 
    """Return the simple fit and validation table, or None for insufficient data."""
    d = df.dropna(subset=[OBESITY_COL, INACTIVITY_COL]).sort_values("LocationAbbr")
    if d["YearStart"].nunique() > 1 or d["LocationAbbr"].duplicated().any():
        raise ValueError("Select one survey year and one row per state.")
    if len(d) < 6 or d[INACTIVITY_COL].nunique() < 2 or d[OBESITY_COL].nunique() < 2:
        return None
    x = d[[INACTIVITY_COL]].to_numpy()
    y = d[OBESITY_COL].to_numpy()
    fit = LinearRegression().fit(x, y)
    lr = stats.linregress(x[:, 0], y)
    cv = RepeatedKFold(n_splits=5, n_repeats=10, random_state=42)
    splits = list(cv.split(x))
    scoring = {"rmse": "neg_root_mean_squared_error", "mae": "neg_mean_absolute_error"}
    models = [
        ("Training mean", DummyRegressor(), [INACTIVITY_COL]),
        ("Inactivity", LinearRegression(), [INACTIVITY_COL]),
    ]
    if "Overweight" in d and d["Overweight"].notna().all():
        models.append(
            ("Inactivity + overweight", LinearRegression(), [INACTIVITY_COL, "Overweight"])
        )
    rows = []
    for name, model, predictors in models:
        scores = cross_validate(model, d[predictors], y, cv=splits, scoring=scoring)
        rows.append([name, -scores["test_mae"].mean(), -scores["test_rmse"].mean()])
    errors = pd.DataFrame(rows, columns=["Model", "MAE (pp)", "RMSE (pp)"])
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
        errors=errors,
    )


def _state_rates(df, year):
    """Keep one complete three-indicator profile per state for this year."""
    rows = df.loc[df["YearStart"] == year].set_index("LocationAbbr", verify_integrity=True)
    return rows.rename(columns={OBESITY_COL: "Obesity", INACTIVITY_COL: "Inactivity"})[FEATURES].dropna().sort_index()


def clustering_model(df):
    """Return 2022 state rates, labels by k, silhouette scores, best k and refit agreement."""
    states = _state_rates(df, 2022)
    if len(states.drop_duplicates()) < 6:
        raise ValueError("Clustering needs at least six distinct complete 2022 profiles.")
    scaled = StandardScaler().fit_transform(states[FEATURES])
    solutions = {}
    separation = {}
    for k in range(2, 6):
        labels = KMeans(n_clusters=k, n_init=30, random_state=42).fit_predict(scaled)
        solutions[k] = labels
        separation[k] = silhouette_score(scaled, labels)
    best_k = max(separation, key=separation.get)
    labels = solutions[best_k]
    agreement = []
    for omitted in states.index:
        keep = states.index != omitted
        subset = StandardScaler().fit_transform(states.loc[keep, FEATURES])
        refit = KMeans(n_clusters=best_k, n_init=30, random_state=42).fit_predict(subset)
        agreement.append(adjusted_rand_score(labels[keep], refit))
    return states, solutions, separation, best_k, agreement


def pca_model(df):
    """Return PC1 results and aligned component directions for matched states."""
    rates = {year: _state_rates(df, year) for year in (2021, 2022)}
    paired = rates[2022].index.intersection(rates[2021].index)
    if len(paired) < 2:
        raise ValueError("PCA needs at least two complete states in both years.")
    axes = []
    pca_rows = []
    for year in [2021, 2022]:
        subset = rates[year].loc[paired]
        if subset.drop_duplicates().shape[0] < 2:
            raise ValueError(f"PCA needs variation across states in {year}.")
        z = StandardScaler().fit_transform(subset)
        pca = PCA().fit(z)
        axis = pca.components_[0].copy()
        if axis[0] < 0:
            axis *= -1
        axes.append(axis)
        pca_rows.append([year, len(subset), 100 * pca.explained_variance_ratio_[0], *axis])
    comparison = pd.DataFrame(
        pca_rows, columns=["Year", "States", "PC1 (%)", *FEATURES]
    ).set_index("Year")
    return comparison, axes