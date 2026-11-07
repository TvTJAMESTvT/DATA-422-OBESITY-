import pandas as pd

df = pd.read_csv(
    "Data/Nutrition_Physical_Activity_Obesity.csv",
    low_memory=False
)


# 1. Dataset dimensions
print("Dataset shape:")
print(df.shape)

# 2. Column names and data types
print("\nDataset information:")
df.info()

# 3. Missing values
print("\nMissing values:")
print(df.isnull().sum())

# 4. Duplicate records
print("\nDuplicate rows:")
print(df.duplicated().sum())

# 5. Available health indicators
print("\nHealth indicators:")
print(df[["QuestionID", "Question"]].drop_duplicates())