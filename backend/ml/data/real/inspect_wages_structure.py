"""
Inspect wages.xlsx structure to understand the data format
"""
import pandas as pd
import numpy as np

print("=" * 80)
print("WAGES DATA STRUCTURE INSPECTION")
print("=" * 80)

# Load wages data
df = pd.read_excel('backend/ml/data/raw/wages.xlsx')

print(f"\nShape: {df.shape}")
print(f"Rows: {df.shape[0]}, Columns: {df.shape[1]}")

print("\n" + "=" * 80)
print("COLUMNS")
print("=" * 80)
for i, col in enumerate(df.columns, 1):
    print(f"{i}. {col}")

print("\n" + "=" * 80)
print("FIRST 15 ROWS")
print("=" * 80)
print(df.head(15))

print("\n" + "=" * 80)
print("DATA TYPES")
print("=" * 80)
print(df.dtypes)

print("\n" + "=" * 80)
print("UNIQUE VALUES IN KEY COLUMNS")
print("=" * 80)

# Check for state columns
state_cols = [col for col in df.columns if 'state' in col.lower()]
if state_cols:
    print(f"\nState column: {state_cols[0]}")
    print(f"Unique states: {df[state_cols[0]].nunique()}")
    # Convert to string and drop NaN before sorting
    states = df[state_cols[0]].dropna().astype(str).unique()
    print(f"States (first 10): {list(states)[:10]}")

# Check for year columns
year_cols = [col for col in df.columns if 'year' in col.lower()]
if year_cols:
    print(f"\nYear column: {year_cols[0]}")
    try:
        years = pd.to_numeric(df[year_cols[0]], errors='coerce').dropna().astype(int).unique()
        print(f"Years: {list(years)}")
    except:
        print(f"Years (raw): {df[year_cols[0]].unique()[:10]}")

# Check for gender/male/female columns
gender_cols = [col for col in df.columns if any(x in col.lower() for x in ['male', 'female', 'gender', 'men', 'women'])]
if gender_cols:
    print(f"\nGender-related columns ({len(gender_cols)} found):")
    for col in gender_cols:
        print(f"  - {col}")

# Check for wage columns
wage_cols = [col for col in df.columns if any(x in col.lower() for x in ['wage', 'salary', 'pay', 'earning'])]
if wage_cols:
    print(f"\nWage-related columns ({len(wage_cols)} found):")
    for col in wage_cols[:5]:  # Show first 5 only
        print(f"  - {col}")
        try:
            numeric_vals = pd.to_numeric(df[col], errors='coerce').dropna()
            if len(numeric_vals) > 0:
                print(f"    Range: {numeric_vals.min():.2f} - {numeric_vals.max():.2f}")
                print(f"    Mean: {numeric_vals.mean():.2f}")
        except:
            print(f"    (non-numeric data)")

print("\n" + "=" * 80)
print("SAMPLE DATA BY STATE (if available)")
print("=" * 80)
if state_cols:
    unique_states = df[state_cols[0]].dropna().unique()
    for state in list(unique_states)[:3]:
        print(f"\n{state}:")
        sample = df[df[state_cols[0]] == state].head(3)
        print(sample.to_string())

print("\n" + "=" * 80)
print("INSPECTION COMPLETE")
print("=" * 80)
