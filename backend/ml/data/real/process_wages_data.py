"""
Process wages data for income and livelihood models
- Load wages.xlsx (state-wise, year-wise, male/female workers)
- Clean and standardize wage data
- Calculate average wages
- Output: wages_processed.csv
"""
import pandas as pd
import numpy as np
from datetime import datetime

print("=" * 80)
print("GRAMSENSE AI - PROCESS WAGES DATA")
print("=" * 80)
print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Configuration
RAW_DIR = 'backend/ml/data/raw'
OUTPUT_DIR = 'backend/ml/data/processed'

# ============================================================================
# STEP 1: LOAD WAGES DATA
# ============================================================================

print("\n" + "=" * 80)
print("STEP 1: LOADING WAGES DATA")
print("=" * 80)

# Load with skiprows=3 to get the actual header row
wages_df = pd.read_excel(f'{RAW_DIR}/wages.xlsx', skiprows=3)
print(f"✅ Loaded wages.xlsx: {wages_df.shape[0]} rows, {wages_df.shape[1]} columns")
print(f"   Columns: {list(wages_df.columns)}")

# ============================================================================
# STEP 2: CLEAN AND RESHAPE DATA
# ============================================================================

print("\n" + "=" * 80)
print("STEP 2: CLEANING AND RESHAPING DATA")
print("=" * 80)

# Rename columns to standard names
wages_df.columns = ['St_code', 'State', 'Year', 'Female', 'Male']
print(f"✅ Renamed columns: {list(wages_df.columns)}")

# Convert to numeric, handling errors
wages_df['St_code'] = pd.to_numeric(wages_df['St_code'], errors='coerce')
wages_df['Year'] = pd.to_numeric(wages_df['Year'], errors='coerce')
wages_df['Female'] = pd.to_numeric(wages_df['Female'], errors='coerce')
wages_df['Male'] = pd.to_numeric(wages_df['Male'], errors='coerce')

# Drop rows with missing critical data
wages_df = wages_df.dropna(subset=['State', 'Year'])
print(f"✅ After cleaning: {len(wages_df)} records")

# Filter to valid years (2010-2020)
wages_df = wages_df[(wages_df['Year'] >= 2010) & (wages_df['Year'] <= 2020)]
print(f"✅ Filtered to 2010-2020: {len(wages_df)} records")

# ============================================================================
# STEP 3: CALCULATE AVERAGE WAGES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 3: CALCULATING AVERAGE WAGES")
print("=" * 80)

# Calculate average of male and female wages
wages_df['daily_wage_inr'] = wages_df[['Female', 'Male']].mean(axis=1)
print(f"✅ Calculated average daily wage (male + female) / 2")

# Handle missing values
missing_wages = wages_df['daily_wage_inr'].isnull().sum()
if missing_wages > 0:
    print(f"⚠️ Found {missing_wages} missing wage values")
    # Use state-year median for missing values
    wages_df['daily_wage_inr'] = wages_df.groupby('State')['daily_wage_inr'].transform(
        lambda x: x.fillna(x.median())
    )
    print(f"   Filled with state median")

# ============================================================================
# STEP 4: CALCULATE WAGE TRENDS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 4: CALCULATING WAGE TRENDS")
print("=" * 80)

# Sort by state and year
wages_df = wages_df.sort_values(['State', 'Year'])

# Calculate year-over-year wage change
wages_df['wage_trend_pct'] = wages_df.groupby('State')['daily_wage_inr'].pct_change() * 100
wages_df['wage_trend_pct'] = wages_df['wage_trend_pct'].fillna(0)

print(f"✅ Calculated wage trends")
print(f"   Average wage growth: {wages_df['wage_trend_pct'].mean():.2f}% per year")

# ============================================================================
# STEP 5: DATA QUALITY VALIDATION
# ============================================================================

print("\n" + "=" * 80)
print("STEP 5: DATA QUALITY VALIDATION")
print("=" * 80)

# Validate wage ranges (typical agricultural wages: ₹150-900/day)
print(f"Wage range: ₹{wages_df['daily_wage_inr'].min():.2f} - ₹{wages_df['daily_wage_inr'].max():.2f}")
print(f"Mean wage: ₹{wages_df['daily_wage_inr'].mean():.2f}")
print(f"Median wage: ₹{wages_df['daily_wage_inr'].median():.2f}")

# Check for outliers
invalid_wages = (wages_df['daily_wage_inr'] < 100) | (wages_df['daily_wage_inr'] > 1500)
if invalid_wages.sum() > 0:
    print(f"⚠️ Found {invalid_wages.sum()} records with unusual wages")
    # Clip to reasonable range
    wages_df.loc[wages_df['daily_wage_inr'] < 100, 'daily_wage_inr'] = 150
    wages_df.loc[wages_df['daily_wage_inr'] > 1500, 'daily_wage_inr'] = 900
    print(f"   Clipped to reasonable range: ₹150-900")

print(f"\n✅ Data validation complete")

# ============================================================================
# STEP 6: SAVE PROCESSED DATA
# ============================================================================

print("\n" + "=" * 80)
print("STEP 6: SAVING PROCESSED DATA")
print("=" * 80)

# Select final columns
output_df = wages_df[['State', 'Year', 'Female', 'Male', 'daily_wage_inr', 'wage_trend_pct']].copy()

# Rename for consistency
output_df = output_df.rename(columns={
    'State': 'state',
    'Year': 'year',
    'Female': 'female_wage_inr',
    'Male': 'male_wage_inr'
})

# Save to CSV
output_path = f'{OUTPUT_DIR}/wages_processed.csv'
output_df.to_csv(output_path, index=False)
print(f"✅ Saved: {output_path}")
print(f"   Records: {len(output_df)}")
print(f"   Columns: {list(output_df.columns)}")

# ============================================================================
# STEP 7: SUMMARY STATISTICS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 7: SUMMARY STATISTICS")
print("=" * 80)

print(f"\nWage Statistics:")
print(f"   Mean daily wage: ₹{output_df['daily_wage_inr'].mean():.2f}")
print(f"   Median daily wage: ₹{output_df['daily_wage_inr'].median():.2f}")
print(f"   Std deviation: ₹{output_df['daily_wage_inr'].std():.2f}")
print(f"   Min: ₹{output_df['daily_wage_inr'].min():.2f}")
print(f"   Max: ₹{output_df['daily_wage_inr'].max():.2f}")

print(f"\nGender Wage Gap:")
print(f"   Female mean: ₹{output_df['female_wage_inr'].mean():.2f}")
print(f"   Male mean: ₹{output_df['male_wage_inr'].mean():.2f}")
print(f"   Gap: {((output_df['male_wage_inr'].mean() - output_df['female_wage_inr'].mean()) / output_df['female_wage_inr'].mean() * 100):.1f}%")

print(f"\nState Coverage:")
print(f"   Unique states: {output_df['state'].nunique()}")
print(f"   States: {sorted(output_df['state'].unique())}")

print(f"\nTemporal Coverage:")
print(f"   Years: {int(output_df['year'].min())} - {int(output_df['year'].max())}")
print(f"   Total years: {output_df['year'].nunique()}")

print(f"\nSample data:")
print(output_df.head(10))

print("\n" + "=" * 80)
print("WAGES DATA PROCESSING COMPLETE!")
print("=" * 80)
print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("\nNext steps:")
print("  1. Review wages_processed.csv")
print("  2. Process recent price data (2022-2025)")
print("  3. Process weather/water data (wind-speed, groundwater, runoff)")
print("  4. Integrate all data sources into training datasets")
print("=" * 80)
