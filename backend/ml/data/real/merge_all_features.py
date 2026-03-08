"""
Merge all processed data files into a single training dataset
- Combines soil, crops, weather, irrigation, fertilizer, prices, market, holdings, population
- Creates district-year-crop level dataset
- Handles missing values appropriately
"""
import pandas as pd
import numpy as np
import os
from datetime import datetime

print("=" * 80)
print("GRAMSENSE AI - MERGE ALL FEATURES")
print("=" * 80)
print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Configuration
PROCESSED_DIR = 'backend/ml/data/processed'
OUTPUT_DIR = 'backend/ml/data/processed'

# ============================================================================
# STEP 1: LOAD ALL PROCESSED FILES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 1: LOADING PROCESSED FILES")
print("=" * 80)

# Load soil data
print("\n1.1 Loading soil data...")
soil = pd.read_csv(f'{PROCESSED_DIR}/soil_data_processed.csv')
print(f"   Loaded {len(soil)} soil records")
print(f"   Columns: {list(soil.columns)}")

# Load crops data (main dataset - has district, year, crop)
print("\n1.2 Loading crops data...")
crops = pd.read_csv(f'{PROCESSED_DIR}/crops_filtered.csv')
print(f"   Loaded {len(crops)} crop records")
print(f"   Columns: {list(crops.columns)}")

# Load irrigation data
print("\n1.3 Loading irrigation data...")
irrigation_crop = pd.read_csv(f'{PROCESSED_DIR}/irrigation_cropwise_filtered.csv')
irrigation_source = pd.read_csv(f'{PROCESSED_DIR}/irrigation_sourcewise_filtered.csv')
print(f"   Loaded {len(irrigation_crop)} irrigation-cropwise records")
print(f"   Loaded {len(irrigation_source)} irrigation-sourcewise records")

# Load weather data
print("\n1.4 Loading weather data...")
rainfall = pd.read_csv(f'{PROCESSED_DIR}/rainfall_filtered.csv')
temp_max = pd.read_csv(f'{PROCESSED_DIR}/temp_max_filtered.csv')
temp_min = pd.read_csv(f'{PROCESSED_DIR}/temp_min_filtered.csv')
print(f"   Loaded {len(rainfall)} rainfall records")
print(f"   Loaded {len(temp_max)} temp_max records")
print(f"   Loaded {len(temp_min)} temp_min records")

# Load fertilizer data
print("\n1.5 Loading fertilizer data...")
fertilizer = pd.read_csv(f'{PROCESSED_DIR}/fertilizer_filtered.csv')
print(f"   Loaded {len(fertilizer)} fertilizer records")

# Load prices data
print("\n1.6 Loading prices data...")
prices = pd.read_csv(f'{PROCESSED_DIR}/prices_filtered.csv')
print(f"   Loaded {len(prices)} price records")

# Load market data
print("\n1.7 Loading market data...")
market = pd.read_csv(f'{PROCESSED_DIR}/market_filtered.csv')
print(f"   Loaded {len(market)} market records")

# Load holdings data
print("\n1.8 Loading holdings data...")
holdings = pd.read_csv(f'{PROCESSED_DIR}/holdings_filtered.csv')
print(f"   Loaded {len(holdings)} holdings records")

# Load population data
print("\n1.9 Loading population data...")
population = pd.read_csv(f'{PROCESSED_DIR}/population_filtered.csv')
print(f"   Loaded {len(population)} population records")

# ============================================================================
# STEP 2: STANDARDIZE COLUMN NAMES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 2: STANDARDIZING COLUMN NAMES")
print("=" * 80)

# Standardize district column name
def standardize_district_col(df):
    if 'Dist Name' in df.columns:
        df = df.rename(columns={'Dist Name': 'district'})
    elif 'District' in df.columns:
        df = df.rename(columns={'District': 'district'})
    return df

# Standardize year column name
def standardize_year_col(df):
    if 'Year' in df.columns:
        df = df.rename(columns={'Year': 'year'})
    return df

# Apply standardization
crops = standardize_district_col(standardize_year_col(crops))
irrigation_crop = standardize_district_col(standardize_year_col(irrigation_crop))
irrigation_source = standardize_district_col(standardize_year_col(irrigation_source))
rainfall = standardize_district_col(standardize_year_col(rainfall))
temp_max = standardize_district_col(standardize_year_col(temp_max))
temp_min = standardize_district_col(standardize_year_col(temp_min))
fertilizer = standardize_district_col(standardize_year_col(fertilizer))
prices = standardize_district_col(standardize_year_col(prices))
market = standardize_district_col(standardize_year_col(market))
holdings = standardize_district_col(standardize_year_col(holdings))
population = standardize_district_col(standardize_year_col(population))

print("✅ Column names standardized")

# ============================================================================
# STEP 3: MERGE DATASETS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 3: MERGING DATASETS")
print("=" * 80)

# Start with crops as base dataset
print("\n3.1 Starting with crops dataset as base...")
merged = crops.copy()
print(f"   Base dataset: {len(merged)} records")

# Merge soil data (district + year)
print("\n3.2 Merging soil data...")
merged = pd.merge(
    merged,
    soil[['district', 'year', 'soil_ph', 'soil_oc', 'soil_ec']],
    on=['district', 'year'],
    how='left'
)
print(f"   After soil merge: {len(merged)} records")
print(f"   Soil data coverage: {merged['soil_ph'].notna().sum()}/{len(merged)} ({merged['soil_ph'].notna().mean()*100:.1f}%)")

# Merge weather data (district + year)
print("\n3.3 Merging weather data...")
# Rainfall
merged = pd.merge(
    merged,
    rainfall[['district', 'year', 'ANNUAL RAINFALL (Millimeters)']].rename(
        columns={'ANNUAL RAINFALL (Millimeters)': 'rainfall_mm'}
    ),
    on=['district', 'year'],
    how='left'
)
# Temperature max - calculate annual average from monthly data
temp_max_monthly_cols = [col for col in temp_max.columns if 'MAXIMUM' in col]
temp_max['temp_max_c'] = temp_max[temp_max_monthly_cols].mean(axis=1)
merged = pd.merge(
    merged,
    temp_max[['district', 'year', 'temp_max_c']],
    on=['district', 'year'],
    how='left'
)
# Temperature min - calculate annual average from monthly data
temp_min_monthly_cols = [col for col in temp_min.columns if 'MINIMUM' in col]
temp_min['temp_min_c'] = temp_min[temp_min_monthly_cols].mean(axis=1)
merged = pd.merge(
    merged,
    temp_min[['district', 'year', 'temp_min_c']],
    on=['district', 'year'],
    how='left'
)
print(f"   After weather merge: {len(merged)} records")
print(f"   Rainfall coverage: {merged['rainfall_mm'].notna().mean()*100:.1f}%")
print(f"   Temperature coverage: {merged['temp_max_c'].notna().mean()*100:.1f}%")

# Merge fertilizer data (district + year)
print("\n3.4 Merging fertilizer data...")
# Calculate total fertilizer consumption from kharif and rabi
fertilizer['fertilizer_tonnes'] = (
    fertilizer['TOTAL KHARIF CONSUMPTION (tons)'] + 
    fertilizer['TOTAL RABI CONSUMPTION (tons)']
) / 1000  # Convert tons to 000 tonnes
merged = pd.merge(
    merged,
    fertilizer[['district', 'year', 'fertilizer_tonnes']],
    on=['district', 'year'],
    how='left'
)
print(f"   After fertilizer merge: {len(merged)} records")
print(f"   Fertilizer coverage: {merged['fertilizer_tonnes'].notna().mean()*100:.1f}%")

# Merge market data (district + year)
print("\n3.5 Merging market data...")
if 'ROAD LENGTH NUMBER (KILOMETER)' in market.columns:
    merged = pd.merge(
        merged,
        market[['district', 'year', 'ROAD LENGTH NUMBER (KILOMETER)', 'TOTAL MARKETS NUMBER (Number)']].rename(
            columns={
                'ROAD LENGTH NUMBER (KILOMETER)': 'road_length_km',
                'TOTAL MARKETS NUMBER (Number)': 'total_markets'
            }
        ),
        on=['district', 'year'],
        how='left'
    )
    print(f"   After market merge: {len(merged)} records")
    print(f"   Market data coverage: {merged['road_length_km'].notna().mean()*100:.1f}%")

# Merge holdings data (district + year)
print("\n3.6 Merging holdings data...")
if 'MARGINAL NUMBER (1000 Number)' in holdings.columns:
    merged = pd.merge(
        merged,
        holdings[['district', 'year', 'MARGINAL NUMBER (1000 Number)', 'SMALL NUMBER (1000 Number)', 'LARGE NUMBER (1000 Number)']].rename(
            columns={
                'MARGINAL NUMBER (1000 Number)': 'marginal_farmers',
                'SMALL NUMBER (1000 Number)': 'small_farmers',
                'LARGE NUMBER (1000 Number)': 'large_farmers'
            }
        ),
        on=['district', 'year'],
        how='left'
    )
    print(f"   After holdings merge: {len(merged)} records")
    print(f"   Holdings coverage: {merged['marginal_farmers'].notna().mean()*100:.1f}%")

# Merge population data (district + year)
print("\n3.7 Merging population data...")
if 'TOTAL AGRICULTURAL LABOUR POPULATION (1000 Number)' in population.columns:
    merged = pd.merge(
        merged,
        population[['district', 'year', 'TOTAL AGRICULTURAL LABOUR POPULATION (1000 Number)', 'TOTAL POPULATION (1000 Number)']].rename(
            columns={
                'TOTAL AGRICULTURAL LABOUR POPULATION (1000 Number)': 'agricultural_laborers',
                'TOTAL POPULATION (1000 Number)': 'total_population'
            }
        ),
        on=['district', 'year'],
        how='left'
    )
    print(f"   After population merge: {len(merged)} records")
    print(f"   Population coverage: {merged['agricultural_laborers'].notna().mean()*100:.1f}%")

# Merge irrigation source data (district + year)
print("\n3.8 Merging irrigation source data...")
if 'CANALS AREA (1000 ha)' in irrigation_source.columns:
    # Calculate irrigation source percentages and metrics
    irrigation_source['total_irrigated_area'] = (
        irrigation_source['CANALS AREA (1000 ha)'].fillna(0) +
        irrigation_source['TANKS AREA (1000 ha)'].fillna(0) +
        irrigation_source['TUBE WELLS AREA (1000 ha)'].fillna(0) +
        irrigation_source['OTHER WELLS AREA (1000 ha)'].fillna(0) +
        irrigation_source['OTHER SOURCES AREA (1000 ha)'].fillna(0)
    )
    
    # Calculate percentages (avoid division by zero)
    irrigation_source['canal_irrigation_pct'] = np.where(
        irrigation_source['total_irrigated_area'] > 0,
        (irrigation_source['CANALS AREA (1000 ha)'].fillna(0) / irrigation_source['total_irrigated_area']) * 100,
        0
    )
    irrigation_source['groundwater_irrigation_pct'] = np.where(
        irrigation_source['total_irrigated_area'] > 0,
        ((irrigation_source['TUBE WELLS AREA (1000 ha)'].fillna(0) + 
          irrigation_source['OTHER WELLS AREA (1000 ha)'].fillna(0)) / 
         irrigation_source['total_irrigated_area']) * 100,
        0
    )
    irrigation_source['surface_irrigation_pct'] = np.where(
        irrigation_source['total_irrigated_area'] > 0,
        ((irrigation_source['CANALS AREA (1000 ha)'].fillna(0) + 
          irrigation_source['TANKS AREA (1000 ha)'].fillna(0)) / 
         irrigation_source['total_irrigated_area']) * 100,
        0
    )
    
    # Calculate irrigation intensity (gross/net)
    irrigation_source['irrigation_intensity'] = np.where(
        irrigation_source['NET AREA (1000 ha)'] > 0,
        irrigation_source['GROSS AREA (1000 ha)'] / irrigation_source['NET AREA (1000 ha)'],
        1.0
    )
    
    # Calculate weighted irrigation efficiency
    # Canals: 50%, Tube Wells: 65%, Tanks: 45%, Other Wells: 60%, Other: 55%
    irrigation_source['irrigation_efficiency_pct'] = np.where(
        irrigation_source['total_irrigated_area'] > 0,
        (irrigation_source['CANALS AREA (1000 ha)'].fillna(0) * 50 +
         irrigation_source['TUBE WELLS AREA (1000 ha)'].fillna(0) * 65 +
         irrigation_source['TANKS AREA (1000 ha)'].fillna(0) * 45 +
         irrigation_source['OTHER WELLS AREA (1000 ha)'].fillna(0) * 60 +
         irrigation_source['OTHER SOURCES AREA (1000 ha)'].fillna(0) * 55) / 
        irrigation_source['total_irrigated_area'],
        55.0  # Default efficiency
    )
    
    merged = pd.merge(
        merged,
        irrigation_source[['district', 'year', 'total_irrigated_area', 
                          'canal_irrigation_pct', 'groundwater_irrigation_pct', 
                          'surface_irrigation_pct', 'irrigation_intensity',
                          'irrigation_efficiency_pct']],
        on=['district', 'year'],
        how='left'
    )
    print(f"   After irrigation source merge: {len(merged)} records")
    print(f"   Irrigation source coverage: {merged['total_irrigated_area'].notna().mean()*100:.1f}%")
    print(f"   Avg groundwater dependency: {merged['groundwater_irrigation_pct'].mean():.1f}%")
    print(f"   Avg irrigation efficiency: {merged['irrigation_efficiency_pct'].mean():.1f}%")

print(f"\n✅ All datasets merged: {len(merged)} records")

# ============================================================================
# STEP 4: SAVE MERGED DATASET
# ============================================================================

print("\n" + "=" * 80)
print("STEP 4: SAVING MERGED DATASET")
print("=" * 80)

# Save merged dataset
output_file = f'{OUTPUT_DIR}/merged_features.csv'
merged.to_csv(output_file, index=False)
print(f"\n✅ Saved: {output_file}")
print(f"   Records: {len(merged)}")
print(f"   Columns: {len(merged.columns)}")

# Print column summary
print("\nColumn Summary:")
for col in merged.columns:
    non_null = merged[col].notna().sum()
    pct = (non_null / len(merged)) * 100
    print(f"   {col}: {non_null}/{len(merged)} ({pct:.1f}%)")

print("\n" + "=" * 80)
print("MERGE COMPLETE!")
print("=" * 80)
print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("\nNext steps:")
print("  1. Run calculate_derived_features.py to add engineered features")
print("  2. Run create_training_dataset.py to prepare final dataset")
print("=" * 80)
