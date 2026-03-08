"""
Process recent price data (2022-2025) from AP and Karnataka
- Load all price CSV files
- Standardize crop names and units
- Calculate price trends and volatility
- Classify crop stability
- Output: prices_2022_2025.csv
"""
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
import glob

print("=" * 80)
print("GRAMSENSE AI - PROCESS RECENT PRICE DATA (2022-2025)")
print("=" * 80)
print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Configuration
RAW_DIR = 'backend/ml/data/raw'
OUTPUT_DIR = 'backend/ml/data/processed'

# Crop name standardization mapping
CROP_NAME_MAP = {
    'paddy(common)': 'RICE',
    'paddy': 'RICE',
    'rice': 'RICE',
    'wheat': 'WHEAT',
    'maize': 'MAIZE',
    'jowar(sorghum)': 'SORGHUM',
    'sorghum': 'SORGHUM',
    'bajra(pearl millet/cumbu)': 'BAJRA',
    'bajra': 'BAJRA',
    'ragi(finger millet)': 'RAGI',
    'ragi': 'RAGI',
    'cotton': 'COTTON',
    'groundnut': 'GROUNDNUT',
    'soyabean': 'SOYBEAN',
    'soybean': 'SOYBEAN',
    'sunflower': 'SUNFLOWER',
    'arhar(tur/red gram)(whole)': 'PIGEON PEA',
    'tur': 'PIGEON PEA',
    'red gram': 'PIGEON PEA',
    'bengal gram(gram)(whole)': 'CHICKPEA',
    'gram': 'CHICKPEA',
    'chickpea': 'CHICKPEA',
    'black gram(urd beans)(whole)': 'BLACK GRAM',
    'urd': 'BLACK GRAM',
    'green gram(moong)(whole)': 'GREEN GRAM',
    'moong': 'GREEN GRAM',
    'sugarcane': 'SUGARCANE'
}

# ============================================================================
# STEP 1: LOAD PRICE DATA FILES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 1: LOADING PRICE DATA FILES")
print("=" * 80)

# Find all price files
price_files = glob.glob(f'{RAW_DIR}/*_Prices_*.csv')
print(f"Found {len(price_files)} price data files:")
for f in price_files:
    print(f"   - {f}")

all_prices = []

for file_path in price_files:
    # Extract state and year from filename
    filename = Path(file_path).stem
    parts = filename.split('_')
    state = parts[0]  # AP or Karnataka
    year_range = parts[2]  # 2022-2023, 2023-2024, 2024-2025
    
    # Load the CSV (skip first 2 header rows)
    df = pd.read_csv(file_path, skiprows=2)
    
    # Add state and year_range columns
    df['state'] = state
    df['year_range'] = year_range
    
    all_prices.append(df)
    print(f"✅ Loaded {filename}.csv: {len(df)} records")

# Combine all dataframes
prices_df = pd.concat(all_prices, ignore_index=True)
print(f"\n✅ Combined all price data: {len(prices_df)} total records")

# ============================================================================
# STEP 2: CLEAN AND STANDARDIZE DATA
# ============================================================================

print("\n" + "=" * 80)
print("STEP 2: CLEANING AND STANDARDIZING DATA")
print("=" * 80)

# Rename columns
prices_df.columns = prices_df.columns.str.lower().str.strip()
print(f"Columns: {list(prices_df.columns)}")

# Identify key columns
commodity_col = 'commodity'
kharif_price_col = [col for col in prices_df.columns if 'kharif' in col and 'price' in col][0]
rabi_price_col = [col for col in prices_df.columns if 'rabi' in col and 'price' in col][0]
kharif_arrival_col = [col for col in prices_df.columns if 'kharif' in col and 'arrival' in col][0]
rabi_arrival_col = [col for col in prices_df.columns if 'rabi' in col and 'arrival' in col][0]

print(f"\nKey columns identified:")
print(f"   Commodity: {commodity_col}")
print(f"   Kharif Price: {kharif_price_col}")
print(f"   Rabi Price: {rabi_price_col}")

# ============================================================================
# STEP 3: RESHAPE DATA (LONG FORMAT)
# ============================================================================

print("\n" + "=" * 80)
print("STEP 3: RESHAPING DATA TO LONG FORMAT")
print("=" * 80)

# Create separate dataframes for Kharif and Rabi
kharif_df = prices_df[[commodity_col, kharif_price_col, kharif_arrival_col, 'state', 'year_range']].copy()
kharif_df.columns = ['commodity', 'price', 'arrival', 'state', 'year_range']
kharif_df['season'] = 'KHARIF'

rabi_df = prices_df[[commodity_col, rabi_price_col, rabi_arrival_col, 'state', 'year_range']].copy()
rabi_df.columns = ['commodity', 'price', 'arrival', 'state', 'year_range']
rabi_df['season'] = 'RABI'

# Combine
long_df = pd.concat([kharif_df, rabi_df], ignore_index=True)

# Remove rows with missing prices (marked as '-')
long_df['price'] = pd.to_numeric(long_df['price'], errors='coerce')
long_df = long_df.dropna(subset=['price'])

print(f"✅ Reshaped to long format: {len(long_df)} records")

# ============================================================================
# STEP 4: STANDARDIZE CROP NAMES
# ============================================================================

print("\n" + "=" * 80)
print("STEP 4: STANDARDIZING CROP NAMES")
print("=" * 80)

# Clean commodity names
long_df['commodity'] = long_df['commodity'].str.lower().str.strip()

# Map to standard names
long_df['crop_type'] = long_df['commodity'].map(CROP_NAME_MAP)

# Keep only mapped crops
before_count = len(long_df)
long_df = long_df.dropna(subset=['crop_type'])
after_count = len(long_df)

print(f"✅ Standardized crop names")
print(f"   Before: {before_count} records")
print(f"   After: {after_count} records ({before_count - after_count} unmapped crops removed)")
print(f"   Unique crops: {sorted(long_df['crop_type'].unique())}")

# ============================================================================
# STEP 5: EXTRACT YEAR
# ============================================================================

print("\n" + "=" * 80)
print("STEP 5: EXTRACTING YEAR")
print("=" * 80)

# Extract start year from year_range (e.g., "2022-2023" -> 2022)
long_df['year'] = long_df['year_range'].str.split('-').str[0].astype(int)

print(f"✅ Extracted year from year_range")
print(f"   Years: {sorted(long_df['year'].unique())}")

# ============================================================================
# STEP 6: CALCULATE PRICE STATISTICS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 6: CALCULATING PRICE STATISTICS")
print("=" * 80)

# Group by crop, state, year and calculate statistics
price_stats = long_df.groupby(['crop_type', 'state', 'year']).agg({
    'price': ['mean', 'min', 'max', 'std', 'count']
}).reset_index()

# Flatten column names
price_stats.columns = ['crop_type', 'state', 'year', 'avg_price', 'min_price', 'max_price', 'std_price', 'count']

# Calculate coefficient of variation (CV)
price_stats['price_cv'] = price_stats['std_price'] / price_stats['avg_price']
price_stats['price_cv'] = price_stats['price_cv'].fillna(0)

print(f"✅ Calculated price statistics")
print(f"   Records: {len(price_stats)}")
print(f"   Mean price: ₹{price_stats['avg_price'].mean():.2f}/quintal")
print(f"   Mean CV: {price_stats['price_cv'].mean():.3f}")

# ============================================================================
# STEP 7: CALCULATE PRICE TRENDS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 7: CALCULATING PRICE TRENDS")
print("=" * 80)

# Sort by crop, state, year
price_stats = price_stats.sort_values(['crop_type', 'state', 'year'])

# Calculate year-over-year price change
price_stats['price_trend_pct'] = price_stats.groupby(['crop_type', 'state'])['avg_price'].pct_change() * 100
price_stats['price_trend_pct'] = price_stats['price_trend_pct'].fillna(0)

# Calculate 3-year rolling average
price_stats['historical_avg_price_3yr'] = price_stats.groupby(['crop_type', 'state'])['avg_price'].transform(
    lambda x: x.rolling(window=3, min_periods=1).mean()
)

print(f"✅ Calculated price trends")
print(f"   Average price change: {price_stats['price_trend_pct'].mean():.2f}% per year")

# ============================================================================
# STEP 8: CLASSIFY CROP STABILITY
# ============================================================================

print("\n" + "=" * 80)
print("STEP 8: CLASSIFYING CROP STABILITY")
print("=" * 80)

# Calculate overall CV per crop (across all states and years)
crop_volatility = price_stats.groupby('crop_type')['price_cv'].mean().reset_index()
crop_volatility.columns = ['crop_type', 'overall_cv']

# Classify stability
def classify_stability(cv):
    if cv < 0.15:
        return 'stable'
    elif cv < 0.30:
        return 'medium'
    else:
        return 'volatile'

crop_volatility['crop_stability'] = crop_volatility['overall_cv'].apply(classify_stability)

# Merge back to price_stats
price_stats = price_stats.merge(crop_volatility[['crop_type', 'crop_stability']], on='crop_type', how='left')

print(f"✅ Classified crop stability")
print(f"\nStability by crop:")
for _, row in crop_volatility.iterrows():
    print(f"   {row['crop_type']}: {row['crop_stability']} (CV={row['overall_cv']:.3f})")

# ============================================================================
# STEP 9: SAVE PROCESSED DATA
# ============================================================================

print("\n" + "=" * 80)
print("STEP 9: SAVING PROCESSED DATA")
print("=" * 80)

# Select final columns
output_df = price_stats[[
    'crop_type', 'state', 'year', 
    'avg_price', 'min_price', 'max_price', 'std_price', 
    'price_cv', 'price_trend_pct', 'historical_avg_price_3yr', 
    'crop_stability'
]].copy()

# Save to CSV
output_path = f'{OUTPUT_DIR}/prices_2022_2025.csv'
output_df.to_csv(output_path, index=False)
print(f"✅ Saved: {output_path}")
print(f"   Records: {len(output_df)}")
print(f"   Columns: {list(output_df.columns)}")

# ============================================================================
# STEP 10: SUMMARY STATISTICS
# ============================================================================

print("\n" + "=" * 80)
print("STEP 10: SUMMARY STATISTICS")
print("=" * 80)

print(f"\nPrice Statistics:")
print(f"   Mean price: ₹{output_df['avg_price'].mean():.2f}/quintal")
print(f"   Median price: ₹{output_df['avg_price'].median():.2f}/quintal")
print(f"   Min price: ₹{output_df['avg_price'].min():.2f}/quintal")
print(f"   Max price: ₹{output_df['avg_price'].max():.2f}/quintal")

print(f"\nPrice Volatility:")
print(f"   Mean CV: {output_df['price_cv'].mean():.3f}")
print(f"   Median CV: {output_df['price_cv'].median():.3f}")

print(f"\nCrop Coverage:")
print(f"   Unique crops: {output_df['crop_type'].nunique()}")
print(f"   Crops: {sorted(output_df['crop_type'].unique())}")

print(f"\nState Coverage:")
print(f"   States: {sorted(output_df['state'].unique())}")

print(f"\nTemporal Coverage:")
print(f"   Years: {int(output_df['year'].min())} - {int(output_df['year'].max())}")

print(f"\nStability Distribution:")
stability_counts = output_df.groupby('crop_stability').size()
for stability, count in stability_counts.items():
    print(f"   {stability}: {count} records")

print(f"\nSample data:")
print(output_df.head(10))

print("\n" + "=" * 80)
print("PRICE DATA PROCESSING COMPLETE!")
print("=" * 80)
print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("\nNext steps:")
print("  1. Review prices_2022_2025.csv")
print("  2. Process weather/water data (wind-speed, groundwater, runoff)")
print("  3. Integrate all data sources into training datasets")
print("=" * 80)
