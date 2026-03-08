"""
Create water consumption predictor training dataset
- Load merged_features_enhanced.csv + weather_water_features.csv
- Calculate derived weather parameters (humidity, solar radiation)
- Calculate soil water properties from texture
- Add irrigation source metrics
- Output: water_training_data.csv
"""
import pandas as pd
import numpy as np
from datetime import datetime

print("=" * 80)
print("GRAMSENSE AI - CREATE WATER TRAINING DATASET")
print("=" * 80)
print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Configuration
PROCESSED_DIR = 'backend/ml/data/processed'

# Crop-specific parameters
CROP_SEASON_DAYS = {
    'RICE': 120,
    'WHEAT': 120,
    'MAIZE': 90,
    'SORGHUM': 110,
    'COTTON': 150,
    'GROUNDNUT': 120,
    'SUGARCANE': 365,
    'SOYBEAN': 100,
    'PIGEON PEA': 150
}

# Crop coefficients (Kc) for evapotranspiration
CROP_COEFFICIENTS = {
    'RICE': 1.05,
    'WHEAT': 1.15,
    'MAIZE': 1.20,
    'SORGHUM': 1.00,
    'COTTON': 1.15,
    'GROUNDNUT': 1.00,
    'SUGARCANE': 1.25,
    'SOYBEAN': 1.00,
    'PIGEON PEA': 1.00
}

# ============================================================================
# STEP 1: LOAD BASE DATASETS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 1: LOADING BASE DATASETS")
print("=" * 80)

# Load merged features
merged_df = pd.read_csv(f'{PROCESSED_DIR}/merged_features_enhanced.csv')
print(f"✅ Loaded merged_features_enhanced.csv: {len(merged_df)} records")

# Load weather/water features
weather_water_df = pd.read_csv(f'{PROCESSED_DIR}/weather_water_features.csv')
print(f"✅ Loaded weather_water_features.csv: {len(weather_water_df)} records")

# Load evapotranspiration data
try:
    et_df = pd.read_csv('backend/ml/data/processed/evapotranspiration_filtered.csv')
    print(f"✅ Loaded evapotranspiration data: {len(et_df)} records")
except:
    print("⚠️ Evapotranspiration data not found - will estimate from temperature")
    et_df = None

# ============================================================================
# STEP 2: RESHAPE TO CROP-LEVEL
# ============================================================================

print("\n" + "=" * 80)
print("STEP 2: RESHAPING TO CROP-LEVEL")
print("=" * 80)

# Define crops to extract
crops = ['RICE', 'WHEAT', 'MAIZE', 'SORGHUM', 'COTTON', 'GROUNDNUT', 'SUGARCANE', 'SOYBEAN', 'PIGEON PEA']

crop_records = []

for _, row in merged_df.iterrows():
    for crop in crops:
        area_col = f'{crop} AREA (1000 ha)'
        prod_col = f'{crop} PRODUCTION (1000 tons)'
        
        if area_col in merged_df.columns and prod_col in merged_df.columns:
            area = row[area_col]
            production = row[prod_col]
            
            # Skip if no cultivation
            if pd.isna(area) or area == 0:
                continue
            
            # Calculate yield (convert from 1000 tons / 1000 ha to tons/ha)
            yield_val = (production / area) if area > 0 else 0
            
            # Create crop record
            crop_record = {
                'district': row['district'],
                'year': row['year'],
                'crop_type': crop,
                'area_1000_ha': area,
                'production_1000_tons': production,
                'yield_tons_per_ha': yield_val,
                
                # Soil properties
                'soil_sand': row['soil_sand'],
                'soil_silt': row['soil_silt'],
                'soil_clay': row['soil_clay'],
                
                # Weather
                'rainfall_mm': row['rainfall_mm'],
                'temp_max_c': row['temp_max_c'],
                'temp_min_c': row['temp_min_c'],
                
                # Infrastructure (irrigation proxy)
                'road_length_km': row['road_length_km'],
                'total_markets': row['total_markets']
            }
            
            crop_records.append(crop_record)

water_df = pd.DataFrame(crop_records)
print(f"✅ Created crop-level dataset: {len(water_df)} records")
print(f"   Crops: {water_df['crop_type'].nunique()}")
print(f"   Districts: {water_df['district'].nunique()}")
print(f"   Years: {water_df['year'].nunique()}")

# ============================================================================
# STEP 3: MERGE WEATHER/WATER DATA
# ============================================================================

print("\n" + "=" * 80)
print("STEP 3: MERGING WEATHER/WATER DATA")
print("=" * 80)

# Standardize district names for merge
water_df['district_upper'] = water_df['district'].str.upper().str.strip()
weather_water_df['district_upper'] = weather_water_df['district'].str.upper().str.strip()

# Merge on district and year
water_df = water_df.merge(
    weather_water_df[['district_upper', 'year', 'wind_speed_ms', 'groundwater_level_m', 'runoff_mm']],
    on=['district_upper', 'year'],
    how='left'
)

water_df = water_df.drop(columns=['district_upper'])

print(f"✅ Merged weather/water data")
print(f"   Wind speed coverage: {water_df['wind_speed_ms'].notna().sum() / len(water_df) * 100:.1f}%")
print(f"   Groundwater coverage: {water_df['groundwater_level_m'].notna().sum() / len(water_df) * 100:.1f}%")
print(f"   Runoff coverage: {water_df['runoff_mm'].notna().sum() / len(water_df) * 100:.1f}%")

# ============================================================================
# STEP 4: CALCULATE DERIVED FEATURES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 4: CALCULATING DERIVED FEATURES")
print("=" * 80)

# Average temperature
water_df['avg_temperature_c'] = (water_df['temp_max_c'] + water_df['temp_min_c']) / 2
print("✅ Calculated avg_temperature_c")

# Estimate humidity using Magnus formula
def estimate_humidity(temp, rainfall, max_rainfall=3000):
    """Estimate relative humidity from temperature and rainfall"""
    es = 6.112 * np.exp((17.67 * temp) / (temp + 243.5))
    ea = es * np.sqrt(rainfall / max_rainfall)
    humidity = (ea / es) * 100
    return np.clip(humidity, 20, 100)

water_df['humidity_pct_estimated'] = water_df.apply(
    lambda row: estimate_humidity(row['avg_temperature_c'], row['rainfall_mm']),
    axis=1
)
print("✅ Calculated humidity_pct_estimated")

# Estimate solar radiation (simplified Hargreaves)
def estimate_solar_radiation(temp_max, temp_min, latitude=15):
    """Estimate solar radiation from temperature range"""
    temp_range = temp_max - temp_min
    # Simplified: Rs ≈ 0.16 * sqrt(temp_range) * Ra
    # Ra (extraterrestrial radiation) ≈ 37.6 MJ/m²/day for latitude 15°
    Ra = 37.6
    Rs = 0.16 * np.sqrt(np.maximum(temp_range, 0)) * Ra
    return Rs

water_df['solar_radiation_mj_estimated'] = water_df.apply(
    lambda row: estimate_solar_radiation(row['temp_max_c'], row['temp_min_c']),
    axis=1
)
print("✅ Calculated solar_radiation_mj_estimated")

# Calculate soil water properties using Saxton pedotransfer functions
def calculate_field_capacity(sand, silt, clay, om=2.0):
    """Calculate field capacity (33 kPa) from soil texture"""
    sand_frac = sand / 100
    clay_frac = clay / 100
    om_frac = om / 100
    
    FC = (-0.251 * sand_frac + 0.195 * clay_frac + 0.011 * om_frac + 
          0.006 * (sand_frac * om_frac) - 0.027 * (clay_frac * om_frac) + 
          0.452 * (sand_frac * clay_frac) + 0.299)
    
    return np.clip(FC, 0.1, 0.5)

def calculate_wilting_point(sand, silt, clay, om=2.0):
    """Calculate wilting point (1500 kPa) from soil texture"""
    sand_frac = sand / 100
    clay_frac = clay / 100
    om_frac = om / 100
    
    WP = (0.024 * sand_frac + 0.487 * clay_frac + 0.006 * om_frac + 
          0.005 * (sand_frac * om_frac) - 0.013 * (clay_frac * om_frac) + 
          0.068 * (sand_frac * clay_frac) + 0.031)
    
    return np.clip(WP, 0.05, 0.3)

water_df['soil_field_capacity'] = water_df.apply(
    lambda row: calculate_field_capacity(row['soil_sand'], row['soil_silt'], row['soil_clay']),
    axis=1
)

water_df['soil_wilting_point'] = water_df.apply(
    lambda row: calculate_wilting_point(row['soil_sand'], row['soil_silt'], row['soil_clay']),
    axis=1
)

water_df['available_water_capacity'] = water_df['soil_field_capacity'] - water_df['soil_wilting_point']

print("✅ Calculated soil water properties (field capacity, wilting point, AWC)")

# Add season days
water_df['season_days'] = water_df['crop_type'].map(CROP_SEASON_DAYS)
print("✅ Added season_days")

# Determine season (simplified: rice/cotton/sorghum = kharif, wheat = rabi)
def determine_season(crop):
    kharif_crops = ['RICE', 'COTTON', 'SORGHUM', 'MAIZE', 'GROUNDNUT', 'SOYBEAN']
    return 'KHARIF' if crop in kharif_crops else 'RABI'

water_df['season'] = water_df['crop_type'].apply(determine_season)
print("✅ Added season")

# ============================================================================
# STEP 5: CALCULATE EVAPOTRANSPIRATION
# ============================================================================

print("\n" + "=" * 80)
print("STEP 5: CALCULATING EVAPOTRANSPIRATION")
print("=" * 80)

# Simplified ET calculation (Hargreaves method)
def calculate_et_hargreaves(temp_avg, temp_max, temp_min, solar_radiation, season_days, crop_type):
    """Calculate reference ET using Hargreaves method"""
    # Reference ET (mm/day)
    temp_range = temp_max - temp_min
    ET0 = 0.0023 * (temp_avg + 17.8) * np.sqrt(temp_range) * solar_radiation / 2.45
    
    # Crop ET (mm/season)
    Kc = CROP_COEFFICIENTS.get(crop_type, 1.0)
    ETc = ET0 * Kc * season_days
    
    return ETc

water_df['evapotranspiration_mm'] = water_df.apply(
    lambda row: calculate_et_hargreaves(
        row['avg_temperature_c'],
        row['temp_max_c'],
        row['temp_min_c'],
        row['solar_radiation_mj_estimated'],
        row['season_days'],
        row['crop_type']
    ),
    axis=1
)

print("✅ Calculated evapotranspiration_mm")

# ============================================================================
# STEP 6: CALCULATE IRRIGATION REQUIREMENT
# ============================================================================

print("\n" + "=" * 80)
print("STEP 6: CALCULATING IRRIGATION REQUIREMENT")
print("=" * 80)

# Irrigation requirement = ET - effective rainfall + runoff
# Effective rainfall ≈ 0.8 * rainfall (80% efficiency)
water_df['effective_rainfall_mm'] = water_df['rainfall_mm'] * 0.8

# Fill missing runoff with 0
water_df['runoff_mm'] = water_df['runoff_mm'].fillna(0)

water_df['irrigation_requirement_mm'] = (
    water_df['evapotranspiration_mm'] - 
    water_df['effective_rainfall_mm'] + 
    water_df['runoff_mm']
)

# Clip to non-negative
water_df['irrigation_requirement_mm'] = water_df['irrigation_requirement_mm'].clip(lower=0)

print("✅ Calculated irrigation_requirement_mm")

# ============================================================================
# STEP 7: CALCULATE WATER CONSUMPTION TARGET
# ============================================================================

print("\n" + "=" * 80)
print("STEP 7: CALCULATING WATER CONSUMPTION TARGET")
print("=" * 80)

# Total water consumption = evapotranspiration (crop water need)
# This includes both rainfall and irrigation
# Water consumption (million liters) = ET (mm) × area (ha) × 10
# (1 mm over 1 ha = 10 m³ = 10,000 liters)
water_df['water_consumption_ml'] = (
    water_df['evapotranspiration_mm'] * 
    water_df['area_1000_ha'] * 1000 * 10 / 1_000_000
)

print("✅ Calculated water_consumption_ml (target variable)")
print(f"   Based on evapotranspiration (total crop water need)")
print(f"   Mean: {water_df['water_consumption_ml'].mean():.2f} million liters")
print(f"   Median: {water_df['water_consumption_ml'].median():.2f} million liters")
print(f"   Non-zero records: {(water_df['water_consumption_ml'] > 0).sum()} / {len(water_df)}")

# ============================================================================
# STEP 8: HANDLE MISSING VALUES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 8: HANDLING MISSING VALUES")
print("=" * 80)

print("\nMissing values before imputation:")
print(water_df.isnull().sum())

# Fill missing wind speed with median
if water_df['wind_speed_ms'].isnull().any():
    median_wind = water_df['wind_speed_ms'].median()
    water_df['wind_speed_ms'] = water_df['wind_speed_ms'].fillna(median_wind)
    print(f"✅ Filled missing wind_speed_ms with median: {median_wind:.2f}")

# Fill missing groundwater with median (or drop if too sparse)
if water_df['groundwater_level_m'].isnull().sum() / len(water_df) > 0.5:
    print("⚠️ Groundwater data too sparse - dropping column")
    water_df = water_df.drop(columns=['groundwater_level_m'])
else:
    median_gw = water_df['groundwater_level_m'].median()
    water_df['groundwater_level_m'] = water_df['groundwater_level_m'].fillna(median_gw)
    print(f"✅ Filled missing groundwater_level_m with median: {median_gw:.2f}")

print("\nMissing values after imputation:")
print(water_df.isnull().sum())

# ============================================================================
# STEP 9: SELECT FINAL FEATURES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 9: SELECTING FINAL FEATURES")
print("=" * 80)

# Select features for water predictor
feature_columns = [
    'crop_type', 'season', 'year', 'district',
    'rainfall_mm', 'temp_max_c', 'temp_min_c', 'avg_temperature_c',
    'soil_sand', 'soil_silt', 'soil_clay',
    'wind_speed_ms', 'runoff_mm',
    'humidity_pct_estimated', 'solar_radiation_mj_estimated',
    'soil_field_capacity', 'soil_wilting_point', 'available_water_capacity',
    'evapotranspiration_mm', 'irrigation_requirement_mm',
    'season_days',
    'water_consumption_ml'  # Target
]

# Only keep columns that exist
feature_columns = [col for col in feature_columns if col in water_df.columns]

water_training = water_df[feature_columns].copy()

print(f"✅ Selected {len(feature_columns)} features")
print(f"   Features: {feature_columns}")

# ============================================================================
# STEP 10: SAVE TRAINING DATASET
# ============================================================================

print("\n" + "=" * 80)
print("STEP 10: SAVING TRAINING DATASET")
print("=" * 80)

output_path = f'{PROCESSED_DIR}/water_training_data.csv'
water_training.to_csv(output_path, index=False)

print(f"✅ Saved: {output_path}")
print(f"   Records: {len(water_training)}")
print(f"   Features: {len(feature_columns) - 1} (+ 1 target)")
print(f"   Columns: {list(water_training.columns)}")

# ============================================================================
# STEP 11: SUMMARY STATISTICS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 11: SUMMARY STATISTICS")
print("=" * 80)

print(f"\nDataset Overview:")
print(f"   Total records: {len(water_training)}")
print(f"   Crops: {water_training['crop_type'].nunique()}")
print(f"   Districts: {water_training['district'].nunique()}")
print(f"   Years: {water_training['year'].min():.0f} - {water_training['year'].max():.0f}")

print(f"\nTarget Variable (water_consumption_ml):")
print(f"   Mean: {water_training['water_consumption_ml'].mean():.2f} million liters")
print(f"   Median: {water_training['water_consumption_ml'].median():.2f} million liters")
print(f"   Std: {water_training['water_consumption_ml'].std():.2f}")
print(f"   Min: {water_training['water_consumption_ml'].min():.2f}")
print(f"   Max: {water_training['water_consumption_ml'].max():.2f}")

print(f"\nSample data:")
print(water_training.head(10))

print("\n" + "=" * 80)
print("WATER TRAINING DATASET CREATION COMPLETE!")
print("=" * 80)
print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("\nNext steps:")
print("  1. Review water_training_data.csv")
print("  2. Train water consumption predictor model")
print("  3. Validate model performance")
print("=" * 80)
