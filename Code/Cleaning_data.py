import pandas as pd

df = pd.read_csv(
    "Data/Nutrition_Physical_Activity_Obesity.csv"
)

print(df.head())
print(df.shape)