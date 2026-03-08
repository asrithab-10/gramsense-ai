"""
Check why rows were dropped in income training data creation
"""
import pandas as pd
import numpy as np

PROCESSED_DIR = 'backend/ml/data/processed'

# District to state mapping
DISTRICT_STATE_MAP = {
    'CHITTOOR': 'Andhra Pradesh',
    'EAST GODAVARI': 'Andhra Pradesh',
    'GUNTUR': 'Andhra Pradesh',
    'KADAPA YSR': 'Andhra Pradesh',
    'KRISHNA': 'Andhra Pradesh',
    'KURNOOL': 'Andhra Pradesh',
    'SRIKAKULAM': 'Andhra Pradesh',
    'VISAKHAPATNAM': 'Andhra Pradesh',
    'WEST GODAVARI': 'Andhra Pradesh',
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

LABOR_DAYS_PER_HA = {
    'RICE': 120, 'WHEAT': 80, 'MAIZE': 70, 'SORGHUM': 75,
    'COTTON': 150, 'GROUNDNUT': 100, 'SUGARCANE': 200,
    'SOYBEAN': 60, 'PIGEON PEA': 90
}

CROP_COSTS_PER_HA = {
    'RICE': 25000, 'WHEAT': 22000, 'MAIZE': 20000, 'SORGHUM': 18000,
    'COTTON': 35000, 'GROUNDNUT': 28000, 'SUGARCANE': 60000,
    'SOYBEAN': 28000, 'PIGEON PEA': 24000
}

print('=' * 80)
print('CHECKING DROPPED ROWS IN INCOME TRAINING DATA')
print('=' * 80)

# Load merged features
merged_df = pd.read_csv(f'{PROCESSED_DIR}/merged_features_enhanced.csv')
print(f'\nLoaded merged_features_enhanced.csv: {len(merged_df)} records')

# Load prices and wages
prices_df = pd.read_csv(f'{PROCESSED_DIR}/prices_2022_2025.csv')
wages_df = pd.read_csv(f'{PROCESSED_DIR}/wages_processed.csv')

# Reshape to crop-level
crops = ['RICE', 'WHEAT', 'MAIZE', 'SORGHUM', 'COTTON', 'GROUNDNUT', 'SUGARCANE', 'SOYBEAN', 'PIGEON PEA']
crop_records = []

for _, row in merged_df.iterrows():
    for crop in crops:
        area_col = f'{crop} AREA (1000 ha)'
        prod_col = f'{crop} PRODUCTION (1000 tons)'
        
        if area_col in merged_df.columns and prod_col in merged_df.columns:
            area = row[area_col]
            production = row[prod_col]
            
            if pd.isna(area) or area == 0:
                continue
            
            yield_val = (production / area) if area > 0 else 0
            
            crop_record = {
                'district': row['district'],
                'year': row['year'],
                'crop_type': crop,
                'area_1000_ha': area,
                'production_1000_tons': production,
                'predicted_yield_tons_per_ha': yield_val,
                'road_length_km': row['road_length_km'],
                'total_markets': row['total_markets']
            }
            crop_records.append(crop_record)

income_df = pd.DataFrame(crop_records)
print(f'Created crop-level dataset: {len(income_df)} records')

# Map districts to states
income_df['district_upper'] = income_df['district'].str.upper().str.strip()
income_df['state'] = income_df['district_upper'].map(DISTRICT_STATE_MAP)

# Merge wages
income_df = income_df.merge(
    wages_df[['state', 'year', 'daily_wage_inr', 'wage_trend_pct']],
    on=['state', 'year'],
    how='left'
)

# Fill missing wages
for state in income_df['state'].unique():
    if pd.notna(state):
        state_median = income_df[income_df['state'] == state]['daily_wage_inr'].median()
        income_df.loc[(income_df['state'] == state) & (income_df['daily_wage_inr'].isna()), 'daily_wage_inr'] = state_median

overall_median = income_df['daily_wage_inr'].median()
income_df['daily_wage_inr'] = income_df['daily_wage_inr'].fillna(overall_median)

# Merge prices
prices_df['state_mapped'] = prices_df['state'].map({'AP': 'Andhra Pradesh', 'Karnataka': 'Karnataka'})
avg_prices = prices_df.groupby(['crop_type', 'state_mapped']).agg({
    'avg_price': 'mean',
    'price_cv': 'mean',
    'crop_stability': 'first'
}).reset_index()
avg_prices.columns = ['crop_type', 'state', 'current_price_inr_per_quintal', 'price_volatility_cv', 'crop_stability']

income_df = income_df.merge(avg_prices, on=['crop_type', 'state'], how='left')

# Fill missing prices
for crop in income_df['crop_type'].unique():
    crop_median = income_df[income_df['crop_type'] == crop]['current_price_inr_per_quintal'].median()
    income_df.loc[(income_df['crop_type'] == crop) & (income_df['current_price_inr_per_quintal'].isna()), 'current_price_inr_per_quintal'] = crop_median

# Calculate derived features
income_df['distance_to_mandi_km_estimated'] = 100 / (income_df['road_length_km'].clip(lower=1) + 1)
income_df['labor_days_per_ha'] = income_df['crop_type'].map(LABOR_DAYS_PER_HA)
income_df['labor_cost_per_ha'] = income_df['labor_days_per_ha'] * income_df['daily_wage_inr']
income_df['quality_multiplier'] = 1.0

# Calculate income
income_df['revenue_per_ha'] = (
    income_df['predicted_yield_tons_per_ha'] * 
    income_df['current_price_inr_per_quintal'] * 
    10 * 
    income_df['quality_multiplier']
)

income_df['seed_fertilizer_costs_per_ha'] = income_df['crop_type'].map(CROP_COSTS_PER_HA)
income_df['transport_cost_per_ha'] = (
    income_df['distance_to_mandi_km_estimated'] * 
    income_df['predicted_yield_tons_per_ha'] * 
    50
)

income_df['total_costs_per_ha'] = (
    income_df['seed_fertilizer_costs_per_ha'] + 
    income_df['labor_cost_per_ha'] + 
    income_df['transport_cost_per_ha']
)

income_df['gross_income_per_ha'] = income_df['revenue_per_ha'] - income_df['total_costs_per_ha']
income_df['gross_income_lakhs_inr'] = income_df['gross_income_per_ha'] / 100000

print(f'\n' + '=' * 80)
print('MISSING VALUE ANALYSIS')
print('=' * 80)

print(f'\nBefore dropping NaN targets:')
print(f'  Total records: {len(income_df)}')
print(f'  NaN in gross_income_lakhs_inr: {income_df["gross_income_lakhs_inr"].isna().sum()}')

# Check which intermediate values are NaN
print(f'\nIntermediate NaN counts:')
print(f'  predicted_yield_tons_per_ha: {income_df["predicted_yield_tons_per_ha"].isna().sum()}')
print(f'  current_price_inr_per_quintal: {income_df["current_price_inr_per_quintal"].isna().sum()}')
print(f'  daily_wage_inr: {income_df["daily_wage_inr"].isna().sum()}')
print(f'  labor_days_per_ha: {income_df["labor_days_per_ha"].isna().sum()}')
print(f'  seed_fertilizer_costs_per_ha: {income_df["seed_fertilizer_costs_per_ha"].isna().sum()}')
print(f'  revenue_per_ha: {income_df["revenue_per_ha"].isna().sum()}')
print(f'  total_costs_per_ha: {income_df["total_costs_per_ha"].isna().sum()}')

# Check for inf values
print(f'\nInf value counts:')
print(f'  revenue_per_ha: {np.isinf(income_df["revenue_per_ha"]).sum()}')
print(f'  total_costs_per_ha: {np.isinf(income_df["total_costs_per_ha"]).sum()}')
print(f'  gross_income_lakhs_inr: {np.isinf(income_df["gross_income_lakhs_inr"]).sum()}')

# Find rows that would be dropped
dropped_rows = income_df[income_df['gross_income_lakhs_inr'].isna()]
print(f'\nRows that would be dropped: {len(dropped_rows)}')

if len(dropped_rows) > 0:
    print(f'\nSample of dropped rows:')
    print(dropped_rows[['district', 'year', 'crop_type', 'predicted_yield_tons_per_ha', 
                        'current_price_inr_per_quintal', 'daily_wage_inr', 
                        'gross_income_lakhs_inr']].head(10))
    
    print(f'\nCrops in dropped rows:')
    print(dropped_rows['crop_type'].value_counts())

# After dropping
income_df_clean = income_df.dropna(subset=['gross_income_lakhs_inr'])
print(f'\nAfter dropping NaN targets:')
print(f'  Total records: {len(income_df_clean)}')
print(f'  Records dropped: {len(income_df) - len(income_df_clean)}')

print(f'\n' + '=' * 80)
