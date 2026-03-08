"""
Create income predictor training dataset
- Load merged_features_enhanced.csv + prices_2022_2025.csv + wages_processed.csv
- Calculate price trends and averages
- Estimate market access metrics
- Calculate labor costs from wages
- Calculate income from yield × price - costs
- Output: income_training_data.csv
"""
import pandas as pd
import numpy as np
from datetime import datetime

print("=" * 80)
print("GRAMSENSE AI - CREATE INCOME TRAINING DATASET")
print("=" * 80)
print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Configuration
PROCESSED_DIR = 'backend/ml/data/processed'

# Crop-specific labor requirements (days per hectare)
LABOR_DAYS_PER_HA = {
    'RICE': 120,
    'WHEAT': 80,
    'MAIZE': 70,
    'SORGHUM': 75,
    'COTTON': 150,
    'GROUNDNUT': 100,
    'SUGARCANE': 200,
    'SOYBEAN': 60,
    'PIGEON PEA': 90
}

# Crop-specific variable costs (₹ per hectare) - seed, fertilizer, pesticides
CROP_COSTS_PER_HA = {
    'RICE': 25000,
    'WHEAT': 22000,
    'MAIZE': 20000,
    'SORGHUM': 18000,
    'COTTON': 35000,
    'GROUNDNUT': 28000,
    'SUGARCANE': 60000,
    'SOYBEAN': 28000,
    'PIGEON PEA': 24000
}

# State name mapping (for wages and prices)
STATE_MAPPING = {
    'ANDHRA PRADESH': 'Andhra Pradesh',
    'KARNATAKA': 'Karnataka',
    'TELANGANA': 'Telangana',
    'TAMIL NADU': 'Tamil Nadu'
}

# District to state mapping (for AP and Karnataka districts)
DISTRICT_STATE_MAP = {
    # Andhra Pradesh districts
    'CHITTOOR': 'Andhra Pradesh',
    'EAST GODAVARI': 'Andhra Pradesh',
    'GUNTUR': 'Andhra Pradesh',
    'KADAPA YSR': 'Andhra Pradesh',
    'KRISHNA': 'Andhra Pradesh',
    'KURNOOL': 'Andhra Pradesh',
    'SRIKAKULAM': 'Andhra Pradesh',
    'VISAKHAPATNAM': 'Andhra Pradesh',
    'WEST GODAVARI': 'Andhra Pradesh',
    
    # Karnataka districts
    'BELGAUM': 'Karnataka',
    'BELLARY': 'Karnataka',
    'BIDAR': 'Karnataka',
    'CHITRADURGA': 'Karnataka',
    'DAKSHINA KANNADA': 'Karnataka',
    'DHARWAD': 'Karnataka',
    'HASSAN': 'Karnataka',
    'KOLAR': 'Karnataka',
    'MANDYA': 'Karnataka',
    'MYSORE': 'Karnataka',
    'RAICHUR': 'Karnataka',
    'TUMKUR': 'Karnataka',
    'UTTARA KANNADA': 'Karnataka'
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

# Load prices
prices_df = pd.read_csv(f'{PROCESSED_DIR}/prices_2022_2025.csv')
print(f"✅ Loaded prices_2022_2025.csv: {len(prices_df)} records")

# Load wages
wages_df = pd.read_csv(f'{PROCESSED_DIR}/wages_processed.csv')
print(f"✅ Loaded wages_processed.csv: {len(wages_df)} records")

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
                'predicted_yield_tons_per_ha': yield_val,
                
                # Infrastructure (market access proxy)
                'road_length_km': row['road_length_km'],
                'total_markets': row['total_markets']
            }
            
            crop_records.append(crop_record)

income_df = pd.DataFrame(crop_records)
print(f"✅ Created crop-level dataset: {len(income_df)} records")
print(f"   Crops: {income_df['crop_type'].nunique()}")
print(f"   Districts: {income_df['district'].nunique()}")
print(f"   Years: {income_df['year'].nunique()}")

# ============================================================================
# STEP 3: MAP DISTRICTS TO STATES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 3: MAPPING DISTRICTS TO STATES")
print("=" * 80)

income_df['district_upper'] = income_df['district'].str.upper().str.strip()
income_df['state'] = income_df['district_upper'].map(DISTRICT_STATE_MAP)

# Check coverage
mapped_count = income_df['state'].notna().sum()
print(f"✅ Mapped {mapped_count}/{len(income_df)} records to states ({mapped_count/len(income_df)*100:.1f}%)")

unmapped_districts = income_df[income_df['state'].isna()]['district_upper'].unique()
if len(unmapped_districts) > 0:
    print(f"⚠️ Unmapped districts: {list(unmapped_districts)}")

# ============================================================================
# STEP 4: MERGE WAGES DATA
# ============================================================================

print("\n" + "=" * 80)
print("STEP 4: MERGING WAGES DATA")
print("=" * 80)

# Merge wages on state and year
income_df = income_df.merge(
    wages_df[['state', 'year', 'daily_wage_inr', 'wage_trend_pct']],
    on=['state', 'year'],
    how='left'
)

print(f"✅ Merged wages data")
print(f"   Wage coverage: {income_df['daily_wage_inr'].notna().sum() / len(income_df) * 100:.1f}%")

# Fill missing wages with state median
for state in income_df['state'].unique():
    if pd.notna(state):
        state_median = income_df[income_df['state'] == state]['daily_wage_inr'].median()
        income_df.loc[(income_df['state'] == state) & (income_df['daily_wage_inr'].isna()), 'daily_wage_inr'] = state_median

# Fill remaining with overall median
overall_median = income_df['daily_wage_inr'].median()
income_df['daily_wage_inr'] = income_df['daily_wage_inr'].fillna(overall_median)

print(f"   After imputation: {income_df['daily_wage_inr'].notna().sum() / len(income_df) * 100:.1f}%")

# ============================================================================
# STEP 5: MERGE PRICE DATA
# ============================================================================

print("\n" + "=" * 80)
print("STEP 5: MERGING PRICE DATA")
print("=" * 80)

# Map state names in prices_df
prices_df['state_mapped'] = prices_df['state'].map({'AP': 'Andhra Pradesh', 'Karnataka': 'Karnataka'})

# For historical years (1990-2010), use average of recent prices (2022-2024)
# Calculate average price per crop and state
avg_prices = prices_df.groupby(['crop_type', 'state_mapped']).agg({
    'avg_price': 'mean',
    'price_cv': 'mean',
    'crop_stability': 'first'
}).reset_index()

avg_prices.columns = ['crop_type', 'state', 'current_price_inr_per_quintal', 'price_volatility_cv', 'crop_stability']

# Merge prices on crop_type and state
income_df = income_df.merge(
    avg_prices,
    on=['crop_type', 'state'],
    how='left'
)

print(f"✅ Merged price data")
print(f"   Price coverage: {income_df['current_price_inr_per_quintal'].notna().sum() / len(income_df) * 100:.1f}%")

# Fill missing prices with crop median
for crop in income_df['crop_type'].unique():
    crop_median = income_df[income_df['crop_type'] == crop]['current_price_inr_per_quintal'].median()
    income_df.loc[(income_df['crop_type'] == crop) & (income_df['current_price_inr_per_quintal'].isna()), 'current_price_inr_per_quintal'] = crop_median

print(f"   After imputation: {income_df['current_price_inr_per_quintal'].notna().sum() / len(income_df) * 100:.1f}%")

# ============================================================================
# STEP 6: CALCULATE DERIVED FEATURES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 6: CALCULATING DERIVED FEATURES")
print("=" * 80)

# Village production (tons)
income_df['village_production_tons'] = income_df['production_1000_tons'] * 1000
print("✅ Calculated village_production_tons")

# Distance to mandi (estimated from road length - inverse relationship)
# More roads = closer to market
# Clip road_length to avoid division by very small numbers
income_df['distance_to_mandi_km_estimated'] = 100 / (income_df['road_length_km'].clip(lower=1) + 1)
print("✅ Calculated distance_to_mandi_km_estimated")

# Labor days per hectare
income_df['labor_days_per_ha'] = income_df['crop_type'].map(LABOR_DAYS_PER_HA)
print("✅ Added labor_days_per_ha")

# Labor cost per hectare
income_df['labor_cost_per_ha'] = income_df['labor_days_per_ha'] * income_df['daily_wage_inr']
print("✅ Calculated labor_cost_per_ha")

# Quality multiplier (baseline)
income_df['quality_multiplier'] = 1.0
print("✅ Added quality_multiplier (baseline)")

# Is organic (baseline)
income_df['is_organic'] = 0
print("✅ Added is_organic (baseline)")

# Price trend (use wage trend as proxy for historical data)
income_df['price_trend_3yr'] = income_df['wage_trend_pct']  # Proxy
print("✅ Added price_trend_3yr (using wage trend as proxy)")

# Historical average price (same as current for historical data)
income_df['historical_avg_price_3yr'] = income_df['current_price_inr_per_quintal']
print("✅ Added historical_avg_price_3yr")

# ============================================================================
# STEP 7: CALCULATE INCOME (TARGET VARIABLE)
# ============================================================================

print("\n" + "=" * 80)
print("STEP 7: CALCULATING INCOME (TARGET)")
print("=" * 80)

# Revenue = yield (tons/ha) × price (₹/quintal) × 10 (quintals/ton) × quality_multiplier
income_df['revenue_per_ha'] = (
    income_df['predicted_yield_tons_per_ha'] * 
    income_df['current_price_inr_per_quintal'] * 
    10 * 
    income_df['quality_multiplier']
)

# Variable costs per hectare
income_df['seed_fertilizer_costs_per_ha'] = income_df['crop_type'].map(CROP_COSTS_PER_HA)

# Transport costs (₹50 per km per ton)
income_df['transport_cost_per_ha'] = (
    income_df['distance_to_mandi_km_estimated'] * 
    income_df['predicted_yield_tons_per_ha'] * 
    50
)

# Total costs per hectare
income_df['total_costs_per_ha'] = (
    income_df['seed_fertilizer_costs_per_ha'] + 
    income_df['labor_cost_per_ha'] + 
    income_df['transport_cost_per_ha']
)

# Gross income per hectare (₹)
income_df['gross_income_per_ha'] = income_df['revenue_per_ha'] - income_df['total_costs_per_ha']

# Gross income in lakhs (target variable)
income_df['gross_income_lakhs_inr'] = income_df['gross_income_per_ha'] / 100000

print("✅ Calculated gross_income_lakhs_inr (target variable)")
print(f"   Mean: ₹{income_df['gross_income_lakhs_inr'].mean():.2f} lakhs/ha")
print(f"   Median: ₹{income_df['gross_income_lakhs_inr'].median():.2f} lakhs/ha")

# ============================================================================
# STEP 8: SELECT FINAL FEATURES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 8: SELECTING FINAL FEATURES")
print("=" * 80)

# Select features for income predictor
feature_columns = [
    'crop_type', 'year', 'district', 'state',
    'area_1000_ha', 'production_1000_tons',
    'predicted_yield_tons_per_ha',
    'current_price_inr_per_quintal',
    'price_trend_3yr',
    'historical_avg_price_3yr',
    'price_volatility_cv',
    'crop_stability',
    'road_length_km',
    'total_markets',
    'daily_wage_inr',
    'village_production_tons',
    'distance_to_mandi_km_estimated',
    'labor_days_per_ha',
    'labor_cost_per_ha',
    'quality_multiplier',
    'is_organic',
    'gross_income_lakhs_inr'  # Target
]

# Only keep columns that exist
feature_columns = [col for col in feature_columns if col in income_df.columns]

income_training = income_df[feature_columns].copy()

print(f"✅ Selected {len(feature_columns)} features")
print(f"   Features: {feature_columns}")

# ============================================================================
# STEP 9: HANDLE MISSING VALUES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 9: HANDLING MISSING VALUES")
print("=" * 80)

print("\nMissing values:")
print(income_training.isnull().sum())

# Drop rows with missing target
before_drop = len(income_training)
income_training = income_training.dropna(subset=['gross_income_lakhs_inr'])
after_drop = len(income_training)

if before_drop > after_drop:
    print(f"⚠️ Dropped {before_drop - after_drop} rows with missing target")

# ============================================================================
# STEP 10: SAVE TRAINING DATASET
# ============================================================================

print("\n" + "=" * 80)
print("STEP 10: SAVING TRAINING DATASET")
print("=" * 80)

output_path = f'{PROCESSED_DIR}/income_training_data.csv'
income_training.to_csv(output_path, index=False)

print(f"✅ Saved: {output_path}")
print(f"   Records: {len(income_training)}")
print(f"   Features: {len(feature_columns) - 1} (+ 1 target)")
print(f"   Columns: {list(income_training.columns)}")

# ============================================================================
# STEP 11: SUMMARY STATISTICS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 11: SUMMARY STATISTICS")
print("=" * 80)

print(f"\nDataset Overview:")
print(f"   Total records: {len(income_training)}")
print(f"   Crops: {income_training['crop_type'].nunique()}")
print(f"   Districts: {income_training['district'].nunique()}")
print(f"   States: {income_training['state'].nunique()}")
print(f"   Years: {income_training['year'].min():.0f} - {income_training['year'].max():.0f}")

print(f"\nTarget Variable (gross_income_lakhs_inr):")
print(f"   Mean: ₹{income_training['gross_income_lakhs_inr'].mean():.2f} lakhs/ha")
print(f"   Median: ₹{income_training['gross_income_lakhs_inr'].median():.2f} lakhs/ha")
print(f"   Std: ₹{income_training['gross_income_lakhs_inr'].std():.2f}")
print(f"   Min: ₹{income_training['gross_income_lakhs_inr'].min():.2f}")
print(f"   Max: ₹{income_training['gross_income_lakhs_inr'].max():.2f}")

print(f"\nPrice Statistics:")
print(f"   Mean price: ₹{income_training['current_price_inr_per_quintal'].mean():.2f}/quintal")
print(f"   Median price: ₹{income_training['current_price_inr_per_quintal'].median():.2f}/quintal")

print(f"\nWage Statistics:")
print(f"   Mean daily wage: ₹{income_training['daily_wage_inr'].mean():.2f}")
print(f"   Median daily wage: ₹{income_training['daily_wage_inr'].median():.2f}")

print(f"\nSample data:")
print(income_training.head(10))

print("\n" + "=" * 80)
print("INCOME TRAINING DATASET CREATION COMPLETE!")
print("=" * 80)
print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("\nNext steps:")
print("  1. Review income_training_data.csv")
print("  2. Train income predictor model")
print("  3. Validate model performance")
print("=" * 80)
