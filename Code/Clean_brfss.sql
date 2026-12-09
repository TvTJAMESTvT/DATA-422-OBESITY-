-- clean_join_export.sql


PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS Raw_BRFSS;
DROP TABLE IF EXISTS Location_State;
DROP TABLE IF EXISTS Obesity_Table;
DROP TABLE IF EXISTS Inactivity_Table;
DROP TABLE IF EXISTS Merged_Obesity_Inactivity;

CREATE TABLE Raw_BRFSS (
    YearStart TEXT,
    YearEnd TEXT,
    LocationAbbr TEXT,
    LocationDesc TEXT,
    Datasource TEXT,
    Class TEXT,
    Topic TEXT,
    Question TEXT,
    Data_Value_Unit TEXT,
    Data_Value_Type TEXT,
    Data_Value TEXT,
    Data_Value_Alt TEXT,
    Data_Value_Footnote_Symbol TEXT,
    Data_Value_Footnote TEXT,
    Low_Confidence_Limit TEXT,
    High_Confidence_Limit TEXT,
    Sample_Size TEXT,
    Total TEXT,
    Age_Years TEXT,
    Education TEXT,
    Sex TEXT,
    Income TEXT,
    Race_Ethnicity TEXT,
    GeoLocation TEXT,
    ClassID TEXT,
    TopicID TEXT,
    QuestionID TEXT,
    DataValueTypeID TEXT,
    LocationID TEXT,
    StratificationCategory1 TEXT,
    Stratification1 TEXT,
    StratificationCategoryId1 TEXT,
    StratificationID1 TEXT
);

.mode csv
.headers on
.import --skip 1 ../Data/Nutrition_Physical_Activity_Obesity.csv Raw_BRFSS

-- 1. State lookup table (50 U.S. states)
CREATE TABLE Location_State (
    LocationAbbr TEXT PRIMARY KEY,
    LocationDesc TEXT NOT NULL
);

INSERT OR IGNORE INTO Location_State (LocationAbbr, LocationDesc)
SELECT DISTINCT
    TRIM(LocationAbbr),
    TRIM(LocationDesc)
FROM Raw_BRFSS
WHERE TRIM(StratificationCategory1) = 'Total'
  AND TRIM(QuestionID) IN ('Q036', 'Q047')
  AND TRIM(LocationAbbr) NOT IN ('US', 'DC', 'GU', 'PR', 'VI')
ORDER BY TRIM(LocationAbbr);

-- 2. Obesity table (Q036: BMI >= 30)
CREATE TABLE Obesity_Table (
    LocationAbbr TEXT NOT NULL,
    YearStart INTEGER NOT NULL,
    Data_Value_Obesity REAL,
    Sample_Size_Obesity INTEGER,
    Low_Confidence_Limit_Obesity REAL,
    High_Confidence_Limit_Obesity REAL,
    Suppressed_Obesity INTEGER NOT NULL,
    PRIMARY KEY (LocationAbbr, YearStart),
    FOREIGN KEY (LocationAbbr) REFERENCES Location_State(LocationAbbr)
);

INSERT OR REPLACE INTO Obesity_Table (
    LocationAbbr, YearStart, Data_Value_Obesity, Sample_Size_Obesity,
    Low_Confidence_Limit_Obesity, High_Confidence_Limit_Obesity, Suppressed_Obesity
)
SELECT
    TRIM(LocationAbbr),
    CAST(TRIM(YearStart) AS INTEGER),
    CASE
        WHEN TRIM(COALESCE(Data_Value, '')) = '' THEN NULL
        WHEN CAST(REPLACE(TRIM(Data_Value), ',', '') AS REAL) BETWEEN 0.0 AND 100.0
            THEN CAST(REPLACE(TRIM(Data_Value), ',', '') AS REAL)
        ELSE NULL
    END,
    CASE
        WHEN TRIM(COALESCE(Sample_Size, '')) = '' THEN NULL
        ELSE CAST(REPLACE(TRIM(Sample_Size), ',', '') AS INTEGER)
    END,
    CASE
        WHEN TRIM(COALESCE(Low_Confidence_Limit, '')) = '' THEN NULL
        ELSE CAST(REPLACE(TRIM(Low_Confidence_Limit), ',', '') AS REAL)
    END,
    CASE
        WHEN TRIM(COALESCE(High_Confidence_Limit, '')) = '' THEN NULL
        ELSE CAST(REPLACE(TRIM(High_Confidence_Limit), ',', '') AS REAL)
    END,
    CASE WHEN TRIM(COALESCE(Data_Value, '')) = '' THEN 1 ELSE 0 END
FROM Raw_BRFSS
WHERE TRIM(StratificationCategory1) = 'Total'
  AND TRIM(QuestionID) = 'Q036'
  AND TRIM(LocationAbbr) NOT IN ('US', 'DC', 'GU', 'PR', 'VI');

-- 3. Physical inactivity table (Q047: No leisure-time physical activity)
CREATE TABLE Inactivity_Table (
    LocationAbbr TEXT NOT NULL,
    YearStart INTEGER NOT NULL,
    Data_Value_Inactivity REAL,
    Sample_Size_Inactivity INTEGER,
    Low_Confidence_Limit_Inactivity REAL,
    High_Confidence_Limit_Inactivity REAL,
    Suppressed_Inactivity INTEGER NOT NULL,
    PRIMARY KEY (LocationAbbr, YearStart),
    FOREIGN KEY (LocationAbbr) REFERENCES Location_State(LocationAbbr)
);

INSERT OR REPLACE INTO Inactivity_Table (
    LocationAbbr, YearStart, Data_Value_Inactivity, Sample_Size_Inactivity,
    Low_Confidence_Limit_Inactivity, High_Confidence_Limit_Inactivity, Suppressed_Inactivity
)
SELECT
    TRIM(LocationAbbr),
    CAST(TRIM(YearStart) AS INTEGER),
    CASE
        WHEN TRIM(COALESCE(Data_Value, '')) = '' THEN NULL
        WHEN CAST(REPLACE(TRIM(Data_Value), ',', '') AS REAL) BETWEEN 0.0 AND 100.0
            THEN CAST(REPLACE(TRIM(Data_Value), ',', '') AS REAL)
        ELSE NULL
    END,
    CASE
        WHEN TRIM(COALESCE(Sample_Size, '')) = '' THEN NULL
        ELSE CAST(REPLACE(TRIM(Sample_Size), ',', '') AS INTEGER)
    END,
    CASE
        WHEN TRIM(COALESCE(Low_Confidence_Limit, '')) = '' THEN NULL
        ELSE CAST(REPLACE(TRIM(Low_Confidence_Limit), ',', '') AS REAL)
    END,
    CASE
        WHEN TRIM(COALESCE(High_Confidence_Limit, '')) = '' THEN NULL
        ELSE CAST(REPLACE(TRIM(High_Confidence_Limit), ',', '') AS REAL)
    END,
    CASE WHEN TRIM(COALESCE(Data_Value, '')) = '' THEN 1 ELSE 0 END
FROM Raw_BRFSS
WHERE TRIM(StratificationCategory1) = 'Total'
  AND TRIM(QuestionID) = 'Q047'
  AND TRIM(LocationAbbr) NOT IN ('US', 'DC', 'GU', 'PR', 'VI');

-- 4. Join on composite key (LocationAbbr, YearStart)
CREATE TABLE Merged_Obesity_Inactivity AS
SELECT
    s.LocationAbbr,
    s.LocationDesc,
    o.YearStart,
    o.Data_Value_Obesity,
    o.Sample_Size_Obesity,
    o.Low_Confidence_Limit_Obesity,
    o.High_Confidence_Limit_Obesity,
    o.Suppressed_Obesity,
    i.Data_Value_Inactivity,
    i.Sample_Size_Inactivity,
    i.Low_Confidence_Limit_Inactivity,
    i.High_Confidence_Limit_Inactivity,
    i.Suppressed_Inactivity,
    CASE
        WHEN o.Data_Value_Obesity IS NOT NULL
         AND i.Data_Value_Inactivity IS NOT NULL THEN 1
        ELSE 0
    END AS complete_pair
FROM Obesity_Table o
INNER JOIN Inactivity_Table i
    ON o.LocationAbbr = i.LocationAbbr
   AND o.YearStart = i.YearStart
INNER JOIN Location_State s
    ON o.LocationAbbr = s.LocationAbbr
ORDER BY o.YearStart, s.LocationAbbr;

-- 5. Export joined table to CSV
.headers on
.mode csv
.output ../Data/sql_cleaned_obesity_inactivity.csv
SELECT * FROM Merged_Obesity_Inactivity;
.output stdout