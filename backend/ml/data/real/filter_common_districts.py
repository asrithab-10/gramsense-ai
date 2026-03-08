"""
Filter all processed data to retain only common districts
- Identify districts present in all key datasets
- Filter each dataset to common districts only
- Save filtered versions
"""
import pandas as pd
import numpy as np
from datetime import datetime

print("=" * 80)
print("GRAMSENSE AI - FILTER TO COMMON DISTRICTS")
print("=" * 80)
print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Configuration
PROCESSED_DIR = 'backend/ml/data/processed'

# ============================================================================
# STEP 1: LOAD ALL DATASETS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 1: LOADING ALL DATASETS")
print("=" * 80)

# Load main datasets
merged_features = pd.read_csv(f'{PROCESSED_DIR}/merged_features_enhanced.csv')
print(f"✅ Loaded merged_features_enhanced.csv: {len(merged_features)} records")
print(f"   Unique districts: {merged_features['district'].nunique()}")

wages = pd.read_csv(f'{PROCESSED_DIR}/wages_processed.csv')
print(f"✅ Loaded wages_processed.csv: {len(wages)} records")
print(f"   Unique states: {wages['state'].nunique()}")

prices = pd.read_csv(f'{PROCESSED_DIR}/prices_2022_2025.csv')
print(f"✅ Loaded prices_2022_2025.csv: {len(prices)} records")
print(f"   Unique states: {prices['state'].nunique()}")

weather_water = pd.read_csv(f'{PROCESSED_DIR}/weather_water_features.csv')
print(f"✅ Loaded weather_water_features.csv: {len(weather_water)} records")
print(f"   Unique districts: {weather_water['district'].nunique()}")

# ============================================================================
# STEP 2: IDENTIFY COMMON DISTRICTS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 2: IDENTIFYING COMMON DISTRICTS")
print("=" * 80)

# Get district sets
merged_districts = set(merged_features['district'].str.upper().str.strip().unique())
weather_districts = set(weather_water['district'].str.upper().str.strip().unique())

print(f"\nDistrict counts:")
print(f"   Merged features: {len(merged_districts)} districts")
print(f"   Weather/water: {len(weather_districts)} districts")

# Find common districts
common_districts = merged_districts.intersection(weather_districts)
print(f"\n✅ Common districts: {len(common_districts)} districts")

if len(common_districts) == 0:
    print("\n⚠️ No common districts found!")
    print("\nSample districts from merged_features:")
    print(list(merged_features['district'].unique())[:10])
    print("\nSample districts from weather_water:")
    print(list(weather_water['district'].unique())[:10])
    
    # Try fuzzy matching
    print("\n" + "=" * 80)
    print("ATTEMPTING FUZZY MATCHING")
    print("=" * 80)
    
    # Create mapping for common variations
    district_mapping = {}
    
    for mf_dist in merged_districts:
        for ww_dist in weather_districts:
            # Check if one contains the other
            if mf_dist in ww_dist or ww_dist in mf_dist:
                district_mapping[ww_dist] = mf_dist
                print(f"   Matched: {ww_dist} -> {mf_dist}")
                break
    
    if len(district_mapping) > 0:
        print(f"\n✅ Found {len(district_mapping)} fuzzy matches")
        
        # Apply mapping to weather_water
        weather_water['district_original'] = weather_water['district']
        weather_water['district'] = weather_water['district'].str.upper().str.strip().map(
            lambda x: district_mapping.get(x, x)
        )
        
        # Recalculate common districts
        weather_districts = set(weather_water['district'].unique())
        common_districts = merged_districts.intersection(weather_districts)
        print(f"✅ After fuzzy matching: {len(common_districts)} common districts")
    else:
        print("\n❌ No fuzzy matches found")
        print("\nProceeding with merged_features districts only...")
        common_districts = merged_districts

# Convert to sorted list
common_districts_list = sorted(list(common_districts))
print(f"\nCommon districts (first 20):")
for i, dist in enumerate(common_districts_list[:20], 1):
    print(f"   {i}. {dist}")

# ============================================================================
# STEP 3: FILTER MERGED FEATURES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 3: FILTERING MERGED FEATURES")
print("=" * 80)

merged_features['DISTRICT_UPPER'] = merged_features['district'].str.upper().str.strip()
merged_filtered = merged_features[merged_features['DISTRICT_UPPER'].isin(common_districts)].copy()
merged_filtered = merged_filtered.drop(columns=['DISTRICT_UPPER'])

print(f"Before: {len(merged_features)} records")
print(f"After: {len(merged_filtered)} records")
print(f"Removed: {len(merged_features) - len(merged_filtered)} records")

# Save
output_path = f'{PROCESSED_DIR}/merged_features_enhanced.csv'
merged_filtered.to_csv(output_path, index=False)
print(f"✅ Saved: {output_path}")

# ============================================================================
# STEP 4: FILTER WEATHER/WATER DATA
# ============================================================================

print("\n" + "=" * 80)
print("STEP 4: FILTERING WEATHER/WATER DATA")
print("=" * 80)

weather_water['district_upper'] = weather_water['district'].str.upper().str.strip()
weather_filtered = weather_water[weather_water['district_upper'].isin(common_districts)].copy()
weather_filtered = weather_filtered.drop(columns=['district_upper'])

print(f"Before: {len(weather_water)} records")
print(f"After: {len(weather_filtered)} records")
print(f"Removed: {len(weather_water) - len(weather_filtered)} records")

# Save
output_path = f'{PROCESSED_DIR}/weather_water_features.csv'
weather_filtered.to_csv(output_path, index=False)
print(f"✅ Saved: {output_path}")

# ============================================================================
# STEP 5: FILTER TRAINING DATASETS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 5: FILTERING TRAINING DATASETS")
print("=" * 80)

# Filter training datasets
for dataset_name in ['training_dataset_full', 'training_dataset_train', 'training_dataset_val', 'training_dataset_test']:
    try:
        df = pd.read_csv(f'{PROCESSED_DIR}/{dataset_name}.csv')
        print(f"\n{dataset_name}.csv:")
        print(f"   Before: {len(df)} records")
        
        df['district_upper'] = df['district'].str.upper().str.strip()
        df_filtered = df[df['district_upper'].isin(common_districts)].copy()
        df_filtered = df_filtered.drop(columns=['district_upper'])
        
        print(f"   After: {len(df_filtered)} records")
        print(f"   Removed: {len(df) - len(df_filtered)} records")
        
        # Save
        output_path = f'{PROCESSED_DIR}/{dataset_name}.csv'
        df_filtered.to_csv(output_path, index=False)
        print(f"   ✅ Saved: {output_path}")
        
    except Exception as e:
        print(f"   ⚠️ Error processing {dataset_name}: {e}")

# ============================================================================
# STEP 6: STATE-LEVEL DATA (NO FILTERING NEEDED)
# ============================================================================

print("\n" + "=" * 80)
print("STEP 6: STATE-LEVEL DATA (NO FILTERING)")
print("=" * 80)

print("\nWages data is state-level (not district-level) - no filtering needed")
print(f"   States: {sorted(wages['state'].unique())}")

print("\nPrice data is state-level (not district-level) - no filtering needed")
print(f"   States: {sorted(prices['state'].unique())}")

# ============================================================================
# STEP 7: SUMMARY
# ============================================================================

print("\n" + "=" * 80)
print("STEP 7: SUMMARY")
print("=" * 80)

print(f"\n✅ Filtered all datasets to {len(common_districts)} common districts")

print(f"\nFiltered datasets:")
print(f"   - merged_features_enhanced.csv: {len(merged_filtered)} records")
print(f"   - weather_water_features.csv: {len(weather_filtered)} records")

print(f"\nState-level datasets (not filtered):")
print(f"   - wages_processed.csv: {len(wages)} records")
print(f"   - prices_2022_2025.csv: {len(prices)} records")

print(f"\nCommon districts ({len(common_districts)}):")
for i, dist in enumerate(common_districts_list, 1):
    print(f"   {i}. {dist}")

print("\n" + "=" * 80)
print("FILTERING COMPLETE!")
print("=" * 80)
print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("\nNext steps:")
print("  1. Review filtered datasets")
print("  2. Create training datasets for each model (yield, water, income)")
print("  3. Train models with enhanced data")
print("=" * 80)
