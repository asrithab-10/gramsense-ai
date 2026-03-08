"""
Calculate derived features from merged dataset
- rainfall_cv (coefficient of variation)
- avg_temperature_c (average of max and min)
- historical_yield_3yr (3-year rolling average)
- price_trend_3yr (3-year price trend)
- fertilizer_kg_per_ha (fertilizer per hectare)
"""
import pandas as pd
import numpy as np
from datetime import datetime

print("=" * 80)
print("GRAMSENSE AI - CALCULATE DERIVED FEATURES")
print("=" * 80)
print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Configuration
PROCESSED_DIR = 'backend/ml/data/processed'
OUTPUT_DIR = 'backend/ml/data/processed'

# ============================================================================
# STEP 1: LOAD MERGED DATASET
# ============================================================================

print("\n" + "=" * 80)
print("STEP 1: LOADING MERGED DATASET")
print("=" * 80)

# Try to load enhanced version first, fall back to regular if not available
try:
    merged = pd.read_csv(f'{PROCESSED_DIR}/merged_features_enhanced.csv')
    print(f"✅ Loaded enhanced dataset with soil type properties")
except FileNotFoundError:
    merged = pd.read_csv(f'{PROCESSED_DIR}/merged_features.csv')
    print(f"⚠️ Using regular dataset (enhanced version not found)")

print(f"Loaded {len(merged)} records")
print(f"Columns: {list(merged.columns)}")

# ============================================================================
# STEP 2: CALCULATE DERIVED FEATURES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 2: CALCULATING DERIVED FEATURES")
print("=" * 80)

# 2.1 Average Temperature
print("\n2.1 Calculating average temperature...")
if 'temp_max_c' in merged.columns and 'temp_min_c' in merged.columns:
    merged['avg_temperature_c'] = (merged['temp_max_c'] + merged['temp_min_c']) / 2
    print(f"   ✅ avg_temperature_c calculated")
    print(f"   Range: {merged['avg_temperature_c'].min():.1f}°C to {merged['avg_temperature_c'].max():.1f}°C")
else:
    print("   ⚠️ Temperature columns not found")

# 2.2 Rainfall Coefficient of Variation (CV)
print("\n2.2 Calculating rainfall CV...")
# Load monthly rainfall data
rainfall_monthly = pd.read_csv(f'{PROCESSED_DIR}/rainfall_filtered.csv')

# Standardize column names
if 'Dist Name' in rainfall_monthly.columns:
    rainfall_monthly = rainfall_monthly.rename(columns={'Dist Name': 'district'})
if 'Year' in rainfall_monthly.columns:
    rainfall_monthly = rainfall_monthly.rename(columns={'Year': 'year'})

# Calculate CV from monthly data
month_cols = [col for col in rainfall_monthly.columns if 'RAINFALL' in col and 'ANNUAL' not in col]

if month_cols:
    # Calculate mean and std for each district-year
    rainfall_monthly['rainfall_mean'] = rainfall_monthly[month_cols].mean(axis=1)
    rainfall_monthly['rainfall_std'] = rainfall_monthly[month_cols].std(axis=1)
    rainfall_monthly['rainfall_cv'] = rainfall_monthly['rainfall_std'] / rainfall_monthly['rainfall_mean']
    
    # Replace inf and nan with 0
    rainfall_monthly['rainfall_cv'] = rainfall_monthly['rainfall_cv'].replace([np.inf, -np.inf], np.nan).fillna(0)
    
    # Clip CV to reasonable range (0-2)
    rainfall_monthly['rainfall_cv'] = np.clip(rainfall_monthly['rainfall_cv'], 0, 2)
    
    # Merge with main dataset
    merged = pd.merge(
        merged,
        rainfall_monthly[['district', 'year', 'rainfall_cv']],
        on=['district', 'year'],
        how='left'
    )
    print(f"   ✅ rainfall_cv calculated")
    print(f"   Range: {merged['rainfall_cv'].min():.3f} to {merged['rainfall_cv'].max():.3f}")
else:
    print("   ⚠️ Monthly rainfall columns not found")

# 2.3 Historical Yield (3-year rolling average) - Skip for now
print("\n2.3 Calculating historical yield (3-year rolling average)...")
print("   ⚠️ Skipped - data structure is district-year level, not crop-level")
# Note: This would require reshaping the data to long format with crop as a column

# 2.4 Fertilizer per Hectare - Skip for now
print("\n2.4 Calculating fertilizer per hectare...")
print("   ⚠️ Skipped - fertilizer is total district-level, not crop-specific")
# Note: Would need crop-specific area and fertilizer data

# 2.5 Price Trend (3-year rolling trend) - Skip for now
print("\n2.5 Calculating price trend (3-year rolling)...")
print("   ⚠️ Skipped - data structure is district-year level with crop-specific price columns")
# Note: This would require reshaping the data to long format with crop as a column

# ============================================================================
# STEP 3: SAVE DATASET WITH DERIVED FEATURES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 3: SAVING DATASET WITH DERIVED FEATURES")
print("=" * 80)

# Save dataset
output_file = f'{OUTPUT_DIR}/features_with_derived.csv'
merged.to_csv(output_file, index=False)
print(f"\n✅ Saved: {output_file}")
print(f"   Records: {len(merged)}")
print(f"   Columns: {len(merged.columns)}")

# Print new columns
print("\nNew Derived Features:")
derived_features = ['avg_temperature_c', 'rainfall_cv']
for feat in derived_features:
    if feat in merged.columns:
        non_null = merged[feat].notna().sum()
        pct = (non_null / len(merged)) * 100
        print(f"   {feat}: {non_null}/{len(merged)} ({pct:.1f}%)")

print("\n" + "=" * 80)
print("DERIVED FEATURES COMPLETE!")
print("=" * 80)
print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("\nNext step:")
print("  Run create_training_dataset.py to prepare final dataset")
print("=" * 80)
