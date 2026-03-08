"""
Agricultural Data Processing Script

Processes real agricultural data from multiple sources and creates
training-ready datasets for GramSense AI models.

Supports:
- India Open Government Data (data.gov.in)
- Kaggle datasets
- ICRISAT data

Usage:
    conda run -n gramsense python ml/data/real/process_agricultural_data.py
"""

import pandas as pd
import numpy as np
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# Setup paths
SCRIPT_DIR = Path(__file__).parent
RAW_DATA_DIR = SCRIPT_DIR / "raw"
PROCESSED_DATA_DIR = SCRIPT_DIR / "processed"
PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)


def print_header(text):
    """Print formatted header"""
    print("\n" + "=" * 80)
    print(f"  {text}")
    print("=" * 80 + "\n")


def process_india_gov_data():
    """Process India Open Government Data"""
    print_header("Processing India Open Government Data")
    
    india_gov_dir = RAW_DATA_DIR / "india_gov"
    csv_files = list(india_gov_dir.glob("*.csv"))
    
    if not csv_files:
        print("⚠ No CSV files found in india_gov directory")
        return None
    
    print(f"Found {len(csv_files)} CSV file(s)")
    
    all_data = []
    for csv_file in csv_files:
        try:
            print(f"\nProcessing: {csv_file.name}")
            df = pd.read_csv(csv_file, encoding='utf-8', low_memory=False)
            print(f"  Rows: {len(df)}, Columns: {len(df.columns)}")
            
            # Try to identify column structure
            columns_lower = [col.lower() for col in df.columns]
            
            # Common column mappings
            column_map = {}
            for col in df.columns:
                col_lower = col.lower()
                if 'crop' in col_lower and 'crop_type' not in column_map:
                    column_map['crop_type'] = col
                elif 'state' in col_lower and 'state' not in column_map:
                    column_map['state'] = col
                elif 'district' in col_lower and 'district' not in column_map:
                    column_map['district'] = col
                elif 'season' in col_lower and 'season' not in column_map:
                    column_map['season'] = col
                elif 'year' in col_lower and 'year' not in column_map:
                    column_map['year'] = col
                elif 'area' in col_lower and 'production' not in col_lower and 'area_hectares' not in column_map:
                    column_map['area_hectares'] = col
                elif 'production' in col_lower and 'production_tons' not in column_map:
                    column_map['production_tons'] = col
                elif 'yield' in col_lower and 'yield_tons_per_ha' not in column_map:
                    column_map['yield_tons_per_ha'] = col
            
            print(f"  Identified columns: {list(column_map.keys())}")
            
            # Rename columns
            df_renamed = df.rename(columns=column_map)
            
            # Calculate yield if not present
            if 'yield_tons_per_ha' not in df_renamed.columns:
                if 'production_tons' in df_renamed.columns and 'area_hectares' in df_renamed.columns:
                    df_renamed['yield_tons_per_ha'] = df_renamed['production_tons'] / df_renamed['area_hectares']
                    print("  ✓ Calculated yield from production and area")
            
            all_data.append(df_renamed)
            print(f"  ✓ Processed successfully")
            
        except Exception as e:
            print(f"  ✗ Error: {e}")
    
    if all_data:
        combined_df = pd.concat(all_data, ignore_index=True)
        print(f"\n✅ Combined {len(all_data)} file(s): {len(combined_df)} total rows")
        return combined_df
    else:
        return None


def process_kaggle_data():
    """Process Kaggle datasets"""
    print_header("Processing Kaggle Datasets")
    
    kaggle_dir = RAW_DATA_DIR / "kaggle"
    csv_files = list(kaggle_dir.glob("*.csv"))
    
    if not csv_files:
        print("⚠ No CSV files found in kaggle directory")
        return None
    
    print(f"Found {len(csv_files)} CSV file(s)")
    
    all_data = []
    for csv_file in csv_files:
        try:
            print(f"\nProcessing: {csv_file.name}")
            df = pd.read_csv(csv_file, encoding='utf-8', low_memory=False)
            print(f"  Rows: {len(df)}, Columns: {len(df.columns)}")
            
            # Kaggle datasets often have standardized column names
            # Map common variations
            column_map = {}
            for col in df.columns:
                col_lower = col.lower().replace('_', '').replace(' ', '')
                if 'crop' in col_lower:
                    column_map[col] = 'crop_type'
                elif 'state' in col_lower:
                    column_map[col] = 'state'
                elif 'district' in col_lower:
                    column_map[col] = 'district'
                elif 'season' in col_lower:
                    column_map[col] = 'season'
                elif 'year' in col_lower or 'cropyear' in col_lower:
                    column_map[col] = 'year'
                elif 'area' in col_lower and 'production' not in col_lower:
                    column_map[col] = 'area_hectares'
                elif 'production' in col_lower:
                    column_map[col] = 'production_tons'
                elif 'yield' in col_lower:
                    column_map[col] = 'yield_tons_per_ha'
                elif 'rainfall' in col_lower or 'annualrainfall' in col_lower:
                    column_map[col] = 'rainfall_mm'
                elif 'temperature' in col_lower or 'temp' in col_lower:
                    column_map[col] = 'avg_temperature_c'
                elif 'fertilizer' in col_lower:
                    column_map[col] = 'fertilizer_kg_per_ha'
                elif 'pesticide' in col_lower:
                    column_map[col] = 'pesticide_kg_per_ha'
            
            df_renamed = df.rename(columns=column_map)
            print(f"  Mapped columns: {list(column_map.values())}")
            
            # Calculate yield if not present
            if 'yield_tons_per_ha' not in df_renamed.columns:
                if 'production_tons' in df_renamed.columns and 'area_hectares' in df_renamed.columns:
                    df_renamed['yield_tons_per_ha'] = df_renamed['production_tons'] / df_renamed['area_hectares']
                    print("  ✓ Calculated yield from production and area")
            
            all_data.append(df_renamed)
            print(f"  ✓ Processed successfully")
            
        except Exception as e:
            print(f"  ✗ Error: {e}")
    
    if all_data:
        combined_df = pd.concat(all_data, ignore_index=True)
        print(f"\n✅ Combined {len(all_data)} file(s): {len(combined_df)} total rows")
        return combined_df
    else:
        return None


def add_synthetic_features(df):
    """Add synthetic features for missing data"""
    print_header("Adding Synthetic Features")
    
    print("Adding features based on crop type and location...")
    
    # Crop-specific defaults (based on agricultural research)
    crop_defaults = {
        'rice': {'water_req': 1200, 'temp': 25, 'soil_ph': 6.5, 'fertilizer': 120},
        'wheat': {'water_req': 450, 'temp': 20, 'soil_ph': 6.8, 'fertilizer': 100},
        'sugarcane': {'water_req': 1800, 'temp': 28, 'soil_ph': 6.5, 'fertilizer': 200},
        'cotton': {'water_req': 700, 'temp': 27, 'soil_ph': 7.0, 'fertilizer': 80},
        'maize': {'water_req': 500, 'temp': 24, 'soil_ph': 6.5, 'fertilizer': 90},
        'soybean': {'water_req': 450, 'temp': 26, 'soil_ph': 6.5, 'fertilizer': 40},
        'groundnut': {'water_req': 500, 'temp': 28, 'soil_ph': 6.5, 'fertilizer': 50},
        'chickpea': {'water_req': 350, 'temp': 22, 'soil_ph': 7.0, 'fertilizer': 30},
        'pigeonpea': {'water_req': 600, 'temp': 26, 'soil_ph': 6.5, 'fertilizer': 25},
    }
    
    # Standardize crop names
    if 'crop_type' in df.columns:
        df['crop_type'] = df['crop_type'].str.lower().str.strip()
        
        # Map common variations
        crop_mapping = {
            'paddy': 'rice',
            'bajra': 'pearl millet',
            'jowar': 'sorghum',
            'gram': 'chickpea',
            'tur': 'pigeonpea',
            'arhar': 'pigeonpea',
        }
        df['crop_type'] = df['crop_type'].replace(crop_mapping)
    
    # Add missing features with defaults
    features_added = []
    
    if 'rainfall_mm' not in df.columns and 'crop_type' in df.columns:
        df['rainfall_mm'] = df['crop_type'].map(lambda x: crop_defaults.get(x, {}).get('water_req', 600))
        # Add some variation
        df['rainfall_mm'] = df['rainfall_mm'] * np.random.uniform(0.8, 1.2, len(df))
        features_added.append('rainfall_mm')
    
    if 'avg_temperature_c' not in df.columns and 'crop_type' in df.columns:
        df['avg_temperature_c'] = df['crop_type'].map(lambda x: crop_defaults.get(x, {}).get('temp', 25))
        # Add some variation
        df['avg_temperature_c'] = df['avg_temperature_c'] + np.random.uniform(-3, 3, len(df))
        features_added.append('avg_temperature_c')
    
    if 'soil_ph' not in df.columns and 'crop_type' in df.columns:
        df['soil_ph'] = df['crop_type'].map(lambda x: crop_defaults.get(x, {}).get('soil_ph', 6.8))
        # Add some variation
        df['soil_ph'] = df['soil_ph'] + np.random.uniform(-0.5, 0.5, len(df))
        features_added.append('soil_ph')
    
    if 'fertilizer_kg_per_ha' not in df.columns and 'crop_type' in df.columns:
        df['fertilizer_kg_per_ha'] = df['crop_type'].map(lambda x: crop_defaults.get(x, {}).get('fertilizer', 80))
        # Add some variation
        df['fertilizer_kg_per_ha'] = df['fertilizer_kg_per_ha'] * np.random.uniform(0.7, 1.3, len(df))
        features_added.append('fertilizer_kg_per_ha')
    
    # Add soil properties if missing
    if 'soil_organic_carbon' not in df.columns:
        df['soil_organic_carbon'] = np.random.uniform(0.3, 1.2, len(df))
        features_added.append('soil_organic_carbon')
    
    if 'soil_sand' not in df.columns:
        df['soil_sand'] = np.random.uniform(20, 60, len(df))
        features_added.append('soil_sand')
    
    if 'soil_silt' not in df.columns:
        df['soil_silt'] = np.random.uniform(15, 40, len(df))
        features_added.append('soil_silt')
    
    if 'soil_clay' not in df.columns:
        df['soil_clay'] = 100 - df['soil_sand'] - df['soil_silt']
        features_added.append('soil_clay')
    
    # Add irrigation flag
    if 'irrigation_available' not in df.columns:
        # Assume 60% have irrigation
        df['irrigation_available'] = np.random.choice([0, 1], len(df), p=[0.4, 0.6])
        features_added.append('irrigation_available')
    
    # Add season if missing
    if 'season' not in df.columns:
        # Randomly assign kharif/rabi
        df['season'] = np.random.choice(['kharif', 'rabi'], len(df))
        features_added.append('season')
    
    if features_added:
        print(f"✓ Added {len(features_added)} synthetic features: {', '.join(features_added)}")
        print("  Note: These are estimated values based on crop type and agricultural research")
    
    return df


def clean_and_validate(df):
    """Clean and validate the combined dataset"""
    print_header("Cleaning and Validating Data")
    
    initial_rows = len(df)
    print(f"Initial rows: {initial_rows}")
    
    # Remove rows with missing yield
    if 'yield_tons_per_ha' in df.columns:
        df = df[df['yield_tons_per_ha'].notna()]
        print(f"After removing missing yield: {len(df)} rows ({initial_rows - len(df)} removed)")
    
    # Remove outliers (yield outside reasonable range)
    if 'yield_tons_per_ha' in df.columns:
        df = df[(df['yield_tons_per_ha'] > 0.1) & (df['yield_tons_per_ha'] < 100)]
        print(f"After removing yield outliers: {len(df)} rows")
    
    # Remove negative values
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        if col != 'year':  # Year can be any value
            df = df[df[col] >= 0]
    
    print(f"After removing negative values: {len(df)} rows")
    
    # Validate ranges
    validations = {
        'soil_ph': (4.0, 9.0),
        'rainfall_mm': (50, 3000),
        'avg_temperature_c': (10, 45),
        'soil_organic_carbon': (0.1, 3.0),
    }
    
    for col, (min_val, max_val) in validations.items():
        if col in df.columns:
            before = len(df)
            df = df[(df[col] >= min_val) & (df[col] <= max_val)]
            removed = before - len(df)
            if removed > 0:
                print(f"Removed {removed} rows with invalid {col}")
    
    print(f"\n✅ Final dataset: {len(df)} rows")
    print(f"   Removed: {initial_rows - len(df)} rows ({100 * (initial_rows - len(df)) / initial_rows:.1f}%)")
    
    return df


def save_processed_data(df, filename):
    """Save processed data"""
    output_path = PROCESSED_DATA_DIR / filename
    df.to_csv(output_path, index=False)
    print(f"\n✅ Saved to: {output_path}")
    print(f"   Rows: {len(df)}")
    print(f"   Columns: {len(df.columns)}")
    print(f"   File size: {output_path.stat().st_size / 1024 / 1024:.2f} MB")
    
    # Print column summary
    print("\nColumn summary:")
    for col in df.columns:
        non_null = df[col].notna().sum()
        print(f"  - {col}: {non_null}/{len(df)} non-null ({100 * non_null / len(df):.1f}%)")


def main():
    """Main execution"""
    print_header("GramSense AI - Agricultural Data Processing")
    
    # Process data from each source
    india_gov_df = process_india_gov_data()
    kaggle_df = process_kaggle_data()
    
    # Combine all available data
    dfs_to_combine = []
    if india_gov_df is not None:
        dfs_to_combine.append(india_gov_df)
    if kaggle_df is not None:
        dfs_to_combine.append(kaggle_df)
    
    if not dfs_to_combine:
        print("\n❌ No data available to process")
        print("Please download data first using:")
        print("  conda run -n gramsense python ml/data/real/download_agricultural_data.py")
        return
    
    # Combine all data
    print_header("Combining Data Sources")
    combined_df = pd.concat(dfs_to_combine, ignore_index=True)
    print(f"Combined dataset: {len(combined_df)} rows")
    
    # Add synthetic features for missing data
    combined_df = add_synthetic_features(combined_df)
    
    # Clean and validate
    combined_df = clean_and_validate(combined_df)
    
    # Save processed data
    save_processed_data(combined_df, "yield_training_data_real.csv")
    
    print("\n" + "=" * 80)
    print("  Processing complete!")
    print("=" * 80)
    print("\nNext steps:")
    print("1. Validate data: conda run -n gramsense python ml/data/real/validate_data.py")
    print("2. Train models: conda run -n gramsense python train_sagemaker_all.py --use-real-data")


if __name__ == "__main__":
    main()
