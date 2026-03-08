"""
Inspect weather/water data structure
"""
import pandas as pd

print("=" * 80)
print("INSPECTING WEATHER/WATER DATA STRUCTURE")
print("=" * 80)

# Wind speed
print("\n" + "=" * 80)
print("WIND SPEED DATA")
print("=" * 80)
wind_df = pd.read_excel('backend/ml/data/raw/wind-speed.xlsx', skiprows=6, nrows=20)
print(f"Shape: {wind_df.shape}")
print(f"\nColumns: {list(wind_df.columns)}")
print(f"\nFirst 10 rows:")
print(wind_df.head(10))

# Groundwater
print("\n" + "=" * 80)
print("GROUNDWATER DATA")
print("=" * 80)
gw_df = pd.read_excel('backend/ml/data/raw/groundwater.xlsx', skiprows=6, nrows=20)
print(f"Shape: {gw_df.shape}")
print(f"\nColumns: {list(gw_df.columns)}")
print(f"\nFirst 10 rows:")
print(gw_df.head(10))

# Runoff
print("\n" + "=" * 80)
print("RUNOFF DATA")
print("=" * 80)
runoff_df = pd.read_excel('backend/ml/data/raw/runoff.xlsx', skiprows=6, nrows=20)
print(f"Shape: {runoff_df.shape}")
print(f"\nColumns: {list(runoff_df.columns)}")
print(f"\nFirst 10 rows:")
print(runoff_df.head(10))

print("\n" + "=" * 80)
print("INSPECTION COMPLETE")
print("=" * 80)
