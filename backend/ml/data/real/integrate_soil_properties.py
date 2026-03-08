"""
Integrate soil type-based properties with existing soil health data
Priority: Use actual soil health data where available, fill gaps with soil type estimates
"""
import pandas as pd
import numpy as np

print("=" * 80)
print("SOIL PROPERTY INTEGRATION")
print("=" * 80)

# ============================================================================
# STEP 1: LOAD DATA
# ============================================================================

print("\n" + "=" * 80)
print("STEP 1: LOADING DATA")
print("=" * 80)

# Load merged features (has actual soil health data for some districts)
merged_df = pd.read_csv('backend/ml/data/processed/merged_features.csv')
print(f"✅ Loaded merged features: {len(merged_df)} records")
print(f"   Districts: {merged_df['district'].nunique()}")

# Load soil type-based estimates
soil_estimates = pd.read_csv('backend/ml/data/processed/soil_properties_from_types.csv')
print(f"✅ Loaded soil type estimates: {len(soil_estimates)} districts")

# ============================================================================
# STEP 2: ANALYZE CURRENT SOIL DATA COVERAGE
# ============================================================================

print("\n" + "=" * 80)
print("STEP 2: CURRENT SOIL DATA COVERAGE")
print("=" * 80)

soil_cols = ['soil_ph', 'soil_oc', 'soil_ec']
for col in soil_cols:
    if col in merged_df.columns:
        missing = merged_df[col].isna().sum()
        pct = (missing / len(merged_df)) * 100
        print(f"   {col}: {missing}/{len(merged_df)} missing ({pct:.1f}%)")

# ============================================================================
# STEP 3: MERGE SOIL TYPE ESTIMATES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 3: MERGING SOIL TYPE ESTIMATES")
print("=" * 80)

# Merge on district
merged_with_estimates = merged_df.merge(
    soil_estimates[['district', 'soil_ph_estimated', 'soil_oc_estimated', 
                   'soil_ec_estimated', 'soil_sand_pct', 'soil_silt_pct', 'soil_clay_pct']],
    on='district',
    how='left'
)

print(f"✅ Merged soil type estimates")

# ============================================================================
# STEP 4: FILL MISSING VALUES WITH ESTIMATES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 4: FILLING MISSING VALUES")
print("=" * 80)

# Fill missing soil_ph with estimates
if 'soil_ph' in merged_with_estimates.columns:
    before = merged_with_estimates['soil_ph'].isna().sum()
    merged_with_estimates['soil_ph'] = merged_with_estimates['soil_ph'].fillna(
        merged_with_estimates['soil_ph_estimated']
    )
    after = merged_with_estimates['soil_ph'].isna().sum()
    filled = before - after
    print(f"   soil_ph: Filled {filled} missing values with soil type estimates")

# Fill missing soil_oc with estimates
if 'soil_oc' in merged_with_estimates.columns:
    before = merged_with_estimates['soil_oc'].isna().sum()
    merged_with_estimates['soil_oc'] = merged_with_estimates['soil_oc'].fillna(
        merged_with_estimates['soil_oc_estimated']
    )
    after = merged_with_estimates['soil_oc'].isna().sum()
    filled = before - after
    print(f"   soil_oc: Filled {filled} missing values with soil type estimates")

# Fill missing soil_ec with estimates
if 'soil_ec' in merged_with_estimates.columns:
    before = merged_with_estimates['soil_ec'].isna().sum()
    merged_with_estimates['soil_ec'] = merged_with_estimates['soil_ec'].fillna(
        merged_with_estimates['soil_ec_estimated']
    )
    after = merged_with_estimates['soil_ec'].isna().sum()
    filled = before - after
    print(f"   soil_ec: Filled {filled} missing values with soil type estimates")

# Add soil texture columns (new features for ML model)
merged_with_estimates['soil_sand'] = merged_with_estimates['soil_sand_pct']
merged_with_estimates['soil_silt'] = merged_with_estimates['soil_silt_pct']
merged_with_estimates['soil_clay'] = merged_with_estimates['soil_clay_pct']

print(f"   ✅ Added soil texture columns (sand, silt, clay)")

# ============================================================================
# STEP 5: VALIDATE SOIL PROPERTIES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 5: VALIDATING SOIL PROPERTIES")
print("=" * 80)

# Check remaining missing values
print("\nRemaining missing values:")
for col in ['soil_ph', 'soil_oc', 'soil_ec', 'soil_sand', 'soil_silt', 'soil_clay']:
    if col in merged_with_estimates.columns:
        missing = merged_with_estimates[col].isna().sum()
        pct = (missing / len(merged_with_estimates)) * 100
        if missing > 0:
            print(f"   {col}: {missing}/{len(merged_with_estimates)} ({pct:.1f}%)")
        else:
            print(f"   {col}: ✅ Complete (0 missing)")

# Validate ranges
print("\nValidating property ranges:")

# pH should be 4.5-9.5
if 'soil_ph' in merged_with_estimates.columns:
    invalid_ph = ((merged_with_estimates['soil_ph'] < 4.5) | 
                  (merged_with_estimates['soil_ph'] > 9.5)).sum()
    if invalid_ph > 0:
        print(f"   ⚠️ soil_ph: {invalid_ph} values outside 4.5-9.5 range")
        # Clip to valid range
        merged_with_estimates['soil_ph'] = merged_with_estimates['soil_ph'].clip(4.5, 9.5)
        print(f"      Clipped to valid range")
    else:
        print(f"   ✅ soil_ph: All values in valid range (4.5-9.5)")

# OC should be 0.1-3.0%
if 'soil_oc' in merged_with_estimates.columns:
    invalid_oc = ((merged_with_estimates['soil_oc'] < 0.1) | 
                  (merged_with_estimates['soil_oc'] > 3.0)).sum()
    if invalid_oc > 0:
        print(f"   ⚠️ soil_oc: {invalid_oc} values outside 0.1-3.0 range")
        merged_with_estimates['soil_oc'] = merged_with_estimates['soil_oc'].clip(0.1, 3.0)
        print(f"      Clipped to valid range")
    else:
        print(f"   ✅ soil_oc: All values in valid range (0.1-3.0)")

# Texture should sum to 100%
if all(col in merged_with_estimates.columns for col in ['soil_sand', 'soil_silt', 'soil_clay']):
    texture_sum = (merged_with_estimates['soil_sand'] + 
                   merged_with_estimates['soil_silt'] + 
                   merged_with_estimates['soil_clay'])
    invalid_texture = ((texture_sum < 99) | (texture_sum > 101)).sum()
    if invalid_texture > 0:
        print(f"   ⚠️ Soil texture: {invalid_texture} records don't sum to 100%")
        # Normalize to 100%
        for col in ['soil_sand', 'soil_silt', 'soil_clay']:
            merged_with_estimates[col] = (merged_with_estimates[col] / texture_sum * 100).round(1)
        print(f"      Normalized to 100%")
    else:
        print(f"   ✅ Soil texture: All records sum to ~100%")

# ============================================================================
# STEP 6: SAVE ENHANCED DATASET
# ============================================================================

print("\n" + "=" * 80)
print("STEP 6: SAVING ENHANCED DATASET")
print("=" * 80)

# Drop temporary estimate columns
cols_to_drop = ['soil_ph_estimated', 'soil_oc_estimated', 'soil_ec_estimated',
                'soil_sand_pct', 'soil_silt_pct', 'soil_clay_pct']
merged_with_estimates = merged_with_estimates.drop(columns=[c for c in cols_to_drop if c in merged_with_estimates.columns])

# Save
merged_with_estimates.to_csv('backend/ml/data/processed/merged_features_enhanced.csv', index=False)
print(f"✅ Saved: backend/ml/data/processed/merged_features_enhanced.csv")
print(f"   {len(merged_with_estimates)} records")
print(f"   {len(merged_with_estimates.columns)} features")

# ============================================================================
# STEP 7: SUMMARY STATISTICS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 7: SUMMARY STATISTICS")
print("=" * 80)

soil_feature_cols = ['soil_ph', 'soil_oc', 'soil_ec', 'soil_sand', 'soil_silt', 'soil_clay']
available_cols = [c for c in soil_feature_cols if c in merged_with_estimates.columns]

print("\nSoil Property Statistics:")
print(merged_with_estimates[available_cols].describe())

print("\n" + "=" * 80)
print("SOIL PROPERTY INTEGRATION COMPLETE!")
print("=" * 80)
print("\nNext steps:")
print("  1. Run calculate_derived_features.py on enhanced dataset")
print("  2. Run create_training_dataset.py to generate final training data")
print("  3. Train ML model with complete soil features")
print("=" * 80)
