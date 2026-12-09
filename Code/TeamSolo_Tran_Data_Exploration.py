import warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
np.random.seed(42)
plt.rcParams.update({"figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False})

# Load ONLY the CSV exported by SQL
df = pd.read_csv("Data/sql_cleaned_obesity_inactivity.csv")
comp = df[df["complete_pair"] == 1].copy()

# Correlation and simple linear regression (742 complete state-year pairs)
r_val, p_val = stats.pearsonr(comp["Data_Value_Inactivity"], comp["Data_Value_Obesity"])
rho_val, rho_p = stats.spearmanr(comp["Data_Value_Inactivity"], comp["Data_Value_Obesity"])
slope, intercept, _, _, _ = stats.linregress(comp["Data_Value_Inactivity"], comp["Data_Value_Obesity"])

print(f"Total rows: {len(df)} | Complete pairs: {len(comp)}")
print(f"Pearson r = {r_val:.3f} (p = {p_val:.2e}), Spearman rho = {rho_val:.3f} (p = {rho_p:.2e})")
print(f"OLS fit: Obesity = {intercept:.2f} + {slope:.3f} * Inactivity (R^2 = {r_val**2:.3f})")

# State-level aggregation & K-means clustering (50 U.S. states)
state_rows = []
for abbr, grp in comp.groupby("LocationAbbr"):
    g = grp.sort_values("YearStart")
    state_rows.append({
        "LocationAbbr": abbr,
        "LocationDesc": g["LocationDesc"].iloc[0],
        "n_years": len(g),
        "obesity_mean": g["Data_Value_Obesity"].mean(),
        "inactivity_mean": g["Data_Value_Inactivity"].mean(),
        "obesity_change_pp": g["Data_Value_Obesity"].iloc[-1] - g["Data_Value_Obesity"].iloc[0],
    })

state_df = pd.DataFrame(state_rows).set_index("LocationAbbr")
X_scaled = StandardScaler().fit_transform(state_df[["obesity_mean", "inactivity_mean", "obesity_change_pp"]])
raw_labels = KMeans(n_clusters=3, n_init=20, random_state=42).fit_predict(X_scaled)

order = (
    pd.Series(raw_labels, index=state_df.index)
    .groupby(lambda idx: raw_labels[state_df.index.get_loc(idx)])
    .apply(lambda s: state_df.loc[s.index, "obesity_mean"].mean())
    .sort_values()
    .index.tolist()
)
cmap = {
    order[0]: "Cluster 1: Lower burden",
    order[1]: "Cluster 2: Moderate / rising",
    order[2]: "Cluster 3: High burden",
}
state_df["cluster"] = pd.Series(raw_labels, index=state_df.index).map(cmap)

cluster_tbl = (
    state_df.groupby("cluster")
    .agg(
        states=("LocationDesc", "count"),
        obesity_pct=("obesity_mean", "mean"),
        inactivity_pct=("inactivity_mean", "mean"),
        change_pp=("obesity_change_pp", "mean"),
    )
    .round(2)
)
print("\nState K-Means Clusters:")
print(cluster_tbl.to_string())

fig, ax = plt.subplots(figsize=(8.0, 3.5))
cluster_tbl[["obesity_pct", "inactivity_pct", "change_pp"]].plot(kind="barh", ax=ax)
ax.set(title="State clusters from SQL-exported dataset", xlabel="Percentage / percentage points", ylabel="")
ax.legend(["Mean Obesity (%)", "Mean Inactivity (%)", "Obesity Change (pp)"], frameon=False)
plt.tight_layout()
plt.savefig("Data/p3_sql_export_clusters.png", bbox_inches="tight")
plt.show()