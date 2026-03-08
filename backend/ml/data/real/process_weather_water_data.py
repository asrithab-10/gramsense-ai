"""
Process weather and water data for water consumption predictor
- Load wind-speed.xlsx, groundwater.xlsx, runoff.xlsx
- Clean and reshape to district-year format
- Calculate annual/seasonal aggregates
- Output: weather_water_features.csv
"""
import pandas as pd
import numpy as np
from datetime import datetime

print("=" * 80)
print("GRAMSENSE AI - PROCESS WEATHER/WATER DATA")
print("=" * 80)
print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Configuration
RAW_DIR = 'backend/ml/data/raw'
OUTPUT_DIR = 'backend/ml/data/processed'

# ============================================================================
# STEP 1: LOAD WIND SPEED DATA
# ============================================================================

print("\n" + "=" * 80)
print("STEP 1: LOADING WIND SPEED DATA")
print("=" * 80)

try:
    wind_df = pd.read_excel(f'{RAW_DIR}/wind-speed.xlsx', skiprows=8)
    print(f"✅ Loaded wind-speed.xlsx: {len(wind_df)} records")
    print(f"   Columns: {list(wind_df.columns[:10])}...")
    
    # Columns are: State code, State name, District code, District name, Year, Jan-Dec
    # Rename for clarity
    wind_df.columns = ['state_code', 'state_name', 'district_code', 'district_name', 'year'] + list(wind_df.columns[5:])
    
    # Get month columns
    month_cols = wind_df.columns[5:17]
    
    print(f"   District column: district_name")
    print(f"   Year column: year")
    print(f"   Month columns: {len(month_cols)} columns")
    
    # Calculate annual average wind speed
    wind_df['wind_speed_ms'] = wind_df[month_cols].apply(pd.to_numeric, errors='coerce').mean(axis=1)
    
    # Select relevant columns
    wind_processed = wind_df[['district_name', 'year', 'wind_speed_ms']].copy()
    wind_processed.columns = ['district', 'year', 'wind_speed_ms']
    
    # Remove rows with missing data
    wind_processed = wind_processed.dropna()
    
    # Convert year to int
    wind_processed['year'] = wind_processed['year'].astype(int)
    
    print(f"✅ Processed wind speed data: {len(wind_processed)} records")
    print(f"   Mean wind speed: {wind_processed['wind_speed_ms'].mean():.2f} m/s")
    
except Exception as e:
    print(f"❌ Error loading wind-speed.xlsx: {e}")
    wind_processed = pd.DataFrame(columns=['district', 'year', 'wind_speed_ms'])

# ============================================================================
# STEP 2: LOAD GROUNDWATER DATA
# ============================================================================

print("\n" + "=" * 80)
print("STEP 2: LOADING GROUNDWATER DATA")
print("=" * 80)

try:
    gw_df = pd.read_excel(f'{RAW_DIR}/groundwater.xlsx', skiprows=8)
    print(f"✅ Loaded groundwater.xlsx: {len(gw_df)} records")
    print(f"   Columns: {list(gw_df.columns[:10])}...")
    
    # Columns are: State code, State name, District code, District name, Year, then seasonal data
    # Rename for clarity
    gw_df.columns = ['state_code', 'state_name', 'district_code', 'district_name', 'year'] + list(gw_df.columns[5:])
    
    # Get first 4 seasonal columns (Bore Well data for 4 seasons)
    season_cols = gw_df.columns[5:9]
    
    print(f"   District column: district_name")
    print(f"   Year column: year")
    print(f"   Season columns: {len(season_cols)} columns")
    
    # Calculate annual average groundwater level
    gw_df['groundwater_level_m'] = gw_df[season_cols].apply(pd.to_numeric, errors='coerce').mean(axis=1)
    
    # Select relevant columns
    gw_processed = gw_df[['district_name', 'year', 'groundwater_level_m']].copy()
    gw_processed.columns = ['district', 'year', 'groundwater_level_m']
    
    # Remove rows with missing data
    gw_processed = gw_processed.dropna()
    
    # Convert year to int
    gw_processed['year'] = gw_processed['year'].astype(int)
    
    print(f"✅ Processed groundwater data: {len(gw_processed)} records")
    print(f"   Mean groundwater level: {gw_processed['groundwater_level_m'].mean():.2f} m")
    
except Exception as e:
    print(f"❌ Error loading groundwater.xlsx: {e}")
    gw_processed = pd.DataFrame(columns=['district', 'year', 'groundwater_level_m'])

# ============================================================================
# STEP 3: LOAD RUNOFF DATA
# ============================================================================

print("\n" + "=" * 80)
print("STEP 3: LOADING RUNOFF DATA")
print("=" * 80)

try:
    runoff_df = pd.read_excel(f'{RAW_DIR}/runoff.xlsx', skiprows=8)
    print(f"✅ Loaded runoff.xlsx: {len(runoff_df)} records")
    print(f"   Columns: {list(runoff_df.columns[:10])}...")
    
    # Columns are: State code, State name, District code, District name, Year, Jan-Dec
    # Rename for clarity
    runoff_df.columns = ['state_code', 'state_name', 'district_code', 'district_name', 'year'] + list(runoff_df.columns[5:])
    
    # Get month columns
    month_cols = runoff_df.columns[5:17]
    
    print(f"   District column: district_name")
    print(f"   Year column: year")
    print(f"   Month columns: {len(month_cols)} columns")
    
    # Calculate annual total runoff
    runoff_df['runoff_mm'] = runoff_df[month_cols].apply(pd.to_numeric, errors='coerce').sum(axis=1)
    
    # Select relevant columns
    runoff_processed = runoff_df[['district_name', 'year', 'runoff_mm']].copy()
    runoff_processed.columns = ['district', 'year', 'runoff_mm']
    
    # Remove rows with missing data
    runoff_processed = runoff_processed.dropna()
    
    # Convert year to int
    runoff_processed['year'] = runoff_processed['year'].astype(int)
    
    print(f"✅ Processed runoff data: {len(runoff_processed)} records")
    print(f"   Mean annual runoff: {runoff_processed['runoff_mm'].mean():.2f} mm")
    
except Exception as e:
    print(f"❌ Error loading runoff.xlsx: {e}")
    runoff_processed = pd.DataFrame(columns=['district', 'year', 'runoff_mm'])

# ============================================================================
# STEP 4: MERGE ALL WEATHER/WATER DATA
# ============================================================================

print("\n" + "=" * 80)
print("STEP 4: MERGING ALL WEATHER/WATER DATA")
print("=" * 80)

# Start with wind speed data
merged_df = wind_processed.copy()
print(f"Starting with wind speed: {len(merged_df)} records")

# Merge groundwater data
if len(gw_processed) > 0:
    merged_df = merged_df.merge(gw_processed, on=['district', 'year'], how='outer')
    print(f"After merging groundwater: {len(merged_df)} records")

# Merge runoff data
if len(runoff_processed) > 0:
    merged_df = merged_df.merge(runoff_processed, on=['district', 'year'], how='outer')
    print(f"After merging runoff: {len(merged_df)} records")

# ============================================================================
# STEP 5: DATA QUALITY CHECKS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 5: DATA QUALITY CHECKS")
print("=" * 80)

print(f"\nMissing values:")
print(merged_df.isnull().sum())

print(f"\nData ranges:")
if 'wind_speed_ms' in merged_df.columns:
    print(f"   Wind speed: {merged_df['wind_speed_ms'].min():.2f} - {merged_df['wind_speed_ms'].max():.2f} m/s")
if 'groundwater_level_m' in merged_df.columns:
    print(f"   Groundwater level: {merged_df['groundwater_level_m'].min():.2f} - {merged_df['groundwater_level_m'].max():.2f} m")
if 'runoff_mm' in merged_df.columns:
    print(f"   Runoff: {merged_df['runoff_mm'].min():.2f} - {merged_df['runoff_mm'].max():.2f} mm")

# ============================================================================
# STEP 6: SAVE PROCESSED DATA
# ============================================================================

print("\n" + "=" * 80)
print("STEP 6: SAVING PROCESSED DATA")
print("=" * 80)

# Save to CSV
output_path = f'{OUTPUT_DIR}/weather_water_features.csv'
merged_df.to_csv(output_path, index=False)
print(f"✅ Saved: {output_path}")
print(f"   Records: {len(merged_df)}")
print(f"   Columns: {list(merged_df.columns)}")

# ============================================================================
# STEP 7: SUMMARY STATISTICS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 7: SUMMARY STATISTICS")
print("=" * 80)

print(f"\nDataset Overview:")
print(f"   Total records: {len(merged_df)}")
print(f"   Unique districts: {merged_df['district'].nunique()}")
print(f"   Year range: {int(merged_df['year'].min())} - {int(merged_df['year'].max())}")

print(f"\nFeature Statistics:")
for col in merged_df.columns:
    if col not in ['district', 'year']:
        print(f"   {col}:")
        print(f"      Mean: {merged_df[col].mean():.2f}")
        print(f"      Median: {merged_df[col].median():.2f}")
        print(f"      Std: {merged_df[col].std():.2f}")
        print(f"      Missing: {merged_df[col].isnull().sum()} ({merged_df[col].isnull().sum() / len(merged_df) * 100:.1f}%)")

print(f"\nSample data:")
print(merged_df.head(10))

print("\n" + "=" * 80)
print("WEATHER/WATER DATA PROCESSING COMPLETE!")
print("=" * 80)
print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("\nNext steps:")
print("  1. Review weather_water_features.csv")
print("  2. Integrate with merged_features_enhanced.csv")
print("  3. Create water consumption training dataset")
print("=" * 80)
