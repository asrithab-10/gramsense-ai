"""
Inspect wind speed, groundwater, and runoff data
"""
import pandas as pd

print("=" * 80)
print("WIND SPEED DATA")
print("=" * 80)

df_wind = pd.read_excel('backend/ml/data/raw/wind-speed.xlsx', skiprows=6)
print(f"Shape: {df_wind.shape}")
print(f"\nColumns: {list(df_wind.columns)}")
print(f"\nFirst 10 rows:")
print(df_wind.head(10))
print(f"\nData types:")
print(df_wind.dtypes)

print("\n" + "=" * 80)
print("GROUNDWATER DATA")
print("=" * 80)

df_gw = pd.read_excel('backend/ml/data/raw/groundwater.xlsx', skiprows=6)
print(f"Shape: {df_gw.shape}")
print(f"\nColumns: {list(df_gw.columns)}")
print(f"\nFirst 10 rows:")
print(df_gw.head(10))

print("\n" + "=" * 80)
print("RUNOFF DATA")
print("=" * 80)

df_runoff = pd.read_excel('backend/ml/data/raw/runoff.xlsx', skiprows=6)
print(f"Shape: {df_runoff.shape}")
print(f"\nColumns: {list(df_runoff.columns)}")
print(f"\nFirst 10 rows:")
print(df_runoff.head(10))

print("\n" + "=" * 80)
print("SUMMARY")
print("=" * 80)
print(f"Wind Speed: {df_wind.shape[0]} records")
print(f"Groundwater: {df_gw.shape[0]} records")
print(f"Runoff: {df_runoff.shape[0]} records")
