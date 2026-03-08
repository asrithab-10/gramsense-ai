"""
Create final training dataset for GramSense AI models
- Reshapes wide-format data to long format (one row per district-year-crop)
- Maps ICRISAT columns to model feature names
- Handles missing values
- Creates train/validation/test splits
- Validates data quality
"""
import pandas as pd
import numpy as np
from datetime import datetime
from sklearn.model_selection import train_test_split

print("=" * 80)
print("GRAMSENSE AI - CREATE TRAINING DATASET")
print("=" * 80)
print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Configuration
PROCESSED_DIR = 'backend/ml/data/processed'
OUTPUT_DIR = 'backend/ml/data/processed'

# ============================================================================
# STEP 1: LOAD DATASET WITH DERIVED FEATURES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 1: LOADING DATASET")
print("=" * 80)

df = pd.read_csv(f'{PROCESSED_DIR}/features_with_derived.csv')
print(f"Loaded {len(df)} records (district-year level)")
print(f"Columns: {len(df.columns)}")

# ============================================================================
# STEP 2: RESHAPE DATA TO LONG FORMAT (DISTRICT-YEAR-CROP LEVEL)
# ============================================================================

print("\n" + "=" * 80)
print("STEP 2: RESHAPING DATA TO LONG FORMAT")
print("=" * 80)

# Define crops to extract
crops = ['RICE', 'WHEAT', 'MAIZE', 'SORGHUM', 'COTTON', 'GROUNDNUT', 
         'CHICKPEA', 'PIGEONPEA', 'SUGARCANE']

# Base columns to keep
base_cols = ['district', 'year', 'State Name', 'soil_ph', 'soil_oc', 'soil_ec',
             'soil_sand', 'soil_silt', 'soil_clay',
             'rainfall_mm', 'temp_max_c', 'temp_min_c', 'avg_temperature_c', 
             'rainfall_cv', 'fertilizer_tonnes', 'road_length_km', 'total_markets',
             'marginal_farmers', 'small_farmers', 'large_farmers', 
             'agricultural_laborers', 'total_population']

# Create long format dataset
long_data = []

for crop in crops:
    # Find columns for this crop
    area_col = f'{crop} AREA (1000 ha)'
    prod_col = f'{crop} PRODUCTION (1000 tons)'
    yield_col = f'{crop} YIELD (Kg per ha)'
    
    if area_col in df.columns and yield_col in df.columns:
        # Create subset for this crop
        crop_df = df[base_cols].copy()
        crop_df['crop_type'] = crop
        crop_df['area_1000_ha'] = df[area_col]
        crop_df['production_1000_tons'] = df[prod_col] if prod_col in df.columns else np.nan
        crop_df['yield_kg_per_ha'] = df[yield_col]
        
        # Only keep rows where area > 0 (crop is grown)
        crop_df = crop_df[crop_df['area_1000_ha'] > 0]
        
        long_data.append(crop_df)
        print(f"   ✅ {crop}: {len(crop_df)} records")

# Combine all crops
training_data = pd.concat(long_data, ignore_index=True)
print(f"\n✅ Reshaped to long format: {len(training_data)} records")

# ============================================================================
# STEP 3: CALCULATE DERIVED FEATURES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 3: CALCULATING CROP-SPECIFIC FEATURES")
print("=" * 80)

# Convert yield from kg/ha to tons/ha
training_data['yield_tons_per_ha'] = training_data['yield_kg_per_ha'] / 1000
print(f"✅ Converted yield to tons/ha")

# Calculate fertilizer per hectare (approximate - district level)
training_data['fertilizer_kg_per_ha'] = (training_data['fertilizer_tonnes'] * 1000) / (training_data['area_1000_ha'] * 1000)
training_data['fertilizer_kg_per_ha'] = np.clip(training_data['fertilizer_kg_per_ha'], 0, 500)
print(f"✅ Calculated fertilizer_kg_per_ha")

# ============================================================================
# STEP 4: ADD SEASON INFORMATION
# ============================================================================

print("\n" + "=" * 80)
print("STEP 4: ADDING SEASON INFORMATION")
print("=" * 80)

# Map crops to typical seasons
crop_season_mapping = {
    'RICE': 'kharif',
    'WHEAT': 'rabi',
    'SUGARCANE': 'kharif',
    'COTTON': 'kharif',
    'MAIZE': 'kharif',
    'SORGHUM': 'kharif',
    'GROUNDNUT': 'kharif',
    'CHICKPEA': 'rabi',
    'PIGEONPEA': 'kharif',
}

training_data['season'] = training_data['crop_type'].map(crop_season_mapping)
training_data['season'] = training_data['season'].fillna('kharif')

print(f"✅ Added season information")
print(f"   Kharif: {(training_data['season'] == 'kharif').sum()}")
print(f"   Rabi: {(training_data['season'] == 'rabi').sum()}")

# ============================================================================
# STEP 5: ADD IRRIGATION AVAILABILITY (SIMPLIFIED)
# ============================================================================

print("\n" + "=" * 80)
print("STEP 5: ADDING IRRIGATION AVAILABILITY")
print("=" * 80)

# For now, use a simple heuristic: if rainfall < 800mm, assume irrigation needed
training_data['irrigation_available'] = (training_data['rainfall_mm'] < 800).astype(int)
print(f"✅ Added irrigation_available (heuristic based on rainfall)")
print(f"   Irrigated: {(training_data['irrigation_available'] == 1).sum()}")
print(f"   Not irrigated: {(training_data['irrigation_available'] == 0).sum()}")

# ============================================================================
# STEP 6: HANDLE MISSING VALUES WITH INTELLIGENT IMPUTATION
# ============================================================================

print("\n" + "=" * 80)
print("STEP 6: HANDLING MISSING VALUES")
print("=" * 80)

print("\nMissing values before handling:")
for col in training_data.columns:
    missing = training_data[col].isna().sum()
    zeros = (training_data[col] == 0).sum() if col in ['marginal_farmers', 'small_farmers', 'large_farmers', 'agricultural_laborers', 'total_population'] else 0
    if missing > 0 or zeros > 0:
        pct = (missing / len(training_data)) * 100
        zero_pct = (zeros / len(training_data)) * 100
        if zeros > 0:
            print(f"   {col}: {missing} NaN ({pct:.1f}%), {zeros} zeros ({zero_pct:.1f}%)")
        else:
            print(f"   {col}: {missing} ({pct:.1f}%)")

# Strategy 1: Fill soil properties with median (stable over time)
soil_cols = ['soil_ph', 'soil_oc', 'soil_ec']
for col in soil_cols:
    if col in training_data.columns:
        before = training_data[col].isna().sum()
        if before > 0:
            median_val = training_data[col].median()
            training_data[col] = training_data[col].fillna(median_val)
            print(f"   ✓ {col}: Filled {before} with median ({median_val:.2f})")

# Strategy 2: Fill weather with median (reasonable default)
if 'rainfall_cv' in training_data.columns:
    before = training_data['rainfall_cv'].isna().sum()
    if before > 0:
        training_data['rainfall_cv'] = training_data['rainfall_cv'].fillna(0.3)
        print(f"   ✓ rainfall_cv: Filled {before} with 0.3")

# Strategy 3: Fill fertilizer with district-crop median
if 'fertilizer_kg_per_ha' in training_data.columns:
    before = training_data['fertilizer_kg_per_ha'].isna().sum()
    if before > 0:
        training_data['fertilizer_kg_per_ha'] = training_data.groupby(['district', 'crop_type'])['fertilizer_kg_per_ha'].transform(
            lambda x: x.fillna(x.median()) if x.median() > 0 else 100
        )
        print(f"   ✓ fertilizer_kg_per_ha: Filled {before} with district-crop median")

# Strategy 4: Fill infrastructure with district median
infra_cols = ['road_length_km', 'total_markets']
for col in infra_cols:
    if col in training_data.columns:
        before = training_data[col].isna().sum()
        if before > 0:
            training_data[col] = training_data.groupby('district')[col].transform(
                lambda x: x.fillna(x.median())
            )
            # If still NaN, use global median
            training_data[col] = training_data[col].fillna(training_data[col].median())
            print(f"   ✓ {col}: Filled {before} with district median")

# Strategy 5: Interpolate demographic data (time series)
# For holdings and population, use forward/backward fill within each district
demographic_cols = ['marginal_farmers', 'small_farmers', 'large_farmers', 
                   'agricultural_laborers', 'total_population']

print("\n   Interpolating demographic data (time series)...")
for col in demographic_cols:
    if col in training_data.columns:
        # Replace 0 with NaN for proper interpolation
        zeros_before = (training_data[col] == 0).sum()
        training_data.loc[training_data[col] == 0, col] = np.nan
        
        # Sort by district and year for time series interpolation
        training_data = training_data.sort_values(['district', 'year'])
        
        # Interpolate within each district
        training_data[col] = training_data.groupby('district')[col].transform(
            lambda x: x.interpolate(method='linear', limit_direction='both')
        )
        
        # If still NaN (entire district is missing), use district-level median from other districts
        if training_data[col].isna().any():
            global_median = training_data[col].median()
            training_data[col] = training_data[col].fillna(global_median)
        
        zeros_after = (training_data[col] == 0).sum()
        print(f"   ✓ {col}: Interpolated {zeros_before} zeros → {zeros_after} remaining")

# Drop rows with missing target variable
before_len = len(training_data)
training_data = training_data.dropna(subset=['yield_tons_per_ha'])
after_len = len(training_data)
if before_len != after_len:
    print(f"\n   Dropped {before_len - after_len} rows with missing yield")

print(f"\n✅ Missing values handled with intelligent imputation")
print(f"   Final dataset: {len(training_data)} records")

# ============================================================================
# STEP 7: DATA QUALITY VALIDATION
# ============================================================================

print("\n" + "=" * 80)
print("STEP 7: DATA QUALITY VALIDATION")
print("=" * 80)

print("\nValidating data ranges...")

# Yield should be positive and reasonable
invalid_yield = (training_data['yield_tons_per_ha'] <= 0) | (training_data['yield_tons_per_ha'] > 100)
if invalid_yield.sum() > 0:
    print(f"   ⚠️ Found {invalid_yield.sum()} records with invalid yield, removing...")
    training_data = training_data[~invalid_yield]

# Soil pH should be 4.5-9.5
invalid_ph = (training_data['soil_ph'] < 4.5) | (training_data['soil_ph'] > 9.5)
if invalid_ph.sum() > 0:
    print(f"   ⚠️ Found {invalid_ph.sum()} records with invalid pH, correcting...")
    training_data.loc[invalid_ph, 'soil_ph'] = 7.0

# Temperature should be 10-45°C
if 'avg_temperature_c' in training_data.columns:
    invalid_temp = (training_data['avg_temperature_c'] < 10) | (training_data['avg_temperature_c'] > 45)
    if invalid_temp.sum() > 0:
        print(f"   ⚠️ Found {invalid_temp.sum()} records with invalid temperature, removing...")
        training_data = training_data[~invalid_temp]

# Rainfall should be positive
if 'rainfall_mm' in training_data.columns:
    invalid_rain = training_data['rainfall_mm'] < 0
    if invalid_rain.sum() > 0:
        print(f"   ⚠️ Found {invalid_rain.sum()} records with negative rainfall, removing...")
        training_data = training_data[~invalid_rain]

print(f"\n✅ Data validation complete")
print(f"   Final dataset: {len(training_data)} records")

# ============================================================================
# STEP 8: CREATE TRAIN/VAL/TEST SPLITS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 8: CREATING TRAIN/VAL/TEST SPLITS")
print("=" * 80)

# Split by year (temporal split)
train_data = training_data[training_data['year'] <= 2005]
val_data = training_data[(training_data['year'] > 2005) & (training_data['year'] <= 2008)]
test_data = training_data[training_data['year'] > 2008]

print(f"\nTemporal split:")
print(f"   Train: {len(train_data)} records (≤2005)")
print(f"   Validation: {len(val_data)} records (2006-2008)")
print(f"   Test: {len(test_data)} records (>2008)")

# ============================================================================
# STEP 9: SAVE DATASETS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 9: SAVING DATASETS")
print("=" * 80)

# Save full dataset
training_data.to_csv(f'{OUTPUT_DIR}/training_dataset_full.csv', index=False)
print(f"✅ Saved: {OUTPUT_DIR}/training_dataset_full.csv ({len(training_data)} records)")

# Save splits
train_data.to_csv(f'{OUTPUT_DIR}/training_dataset_train.csv', index=False)
print(f"✅ Saved: {OUTPUT_DIR}/training_dataset_train.csv ({len(train_data)} records)")

val_data.to_csv(f'{OUTPUT_DIR}/training_dataset_val.csv', index=False)
print(f"✅ Saved: {OUTPUT_DIR}/training_dataset_val.csv ({len(val_data)} records)")

test_data.to_csv(f'{OUTPUT_DIR}/training_dataset_test.csv', index=False)
print(f"✅ Saved: {OUTPUT_DIR}/training_dataset_test.csv ({len(test_data)} records)")

# ============================================================================
# STEP 10: GENERATE SUMMARY STATISTICS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 10: SUMMARY STATISTICS")
print("=" * 80)

print(f"\nDataset Summary:")
print(f"   Total records: {len(training_data)}")
print(f"   Years: {training_data['year'].min()}-{training_data['year'].max()}")
print(f"   Districts: {training_data['district'].nunique()}")
print(f"   Crops: {training_data['crop_type'].nunique()}")
print(f"   Features: {len(training_data.columns)}")

print(f"\nCrop Distribution:")
crop_counts = training_data['crop_type'].value_counts()
for crop, count in crop_counts.items():
    print(f"   {crop}: {count}")

print(f"\nYield Statistics:")
print(f"   Mean: {training_data['yield_tons_per_ha'].mean():.2f} tons/ha")
print(f"   Median: {training_data['yield_tons_per_ha'].median():.2f} tons/ha")
print(f"   Std: {training_data['yield_tons_per_ha'].std():.2f} tons/ha")
print(f"   Min: {training_data['yield_tons_per_ha'].min():.2f} tons/ha")
print(f"   Max: {training_data['yield_tons_per_ha'].max():.2f} tons/ha")

print("\n" + "=" * 80)
print("TRAINING DATASET CREATION COMPLETE!")
print("=" * 80)
print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("\nNext steps:")
print("  1. Train yield predictor model with training_dataset_train.csv")
print("  2. Validate on training_dataset_val.csv")
print("  3. Test on training_dataset_test.csv")
print("  4. Deploy to production!")
print("=" * 80)
