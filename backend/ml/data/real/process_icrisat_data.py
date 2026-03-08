"""
ICRISAT Data Processing Script

This script processes raw ICRISAT agricultural data and prepares it for ML model training.
It merges crop production, soil, weather, and management data into a unified training dataset.

Usage:
    python process_icrisat_data.py \
        --crop-data raw/crop_production.csv \
        --soil-data raw/soil_properties.csv \
        --weather-data raw/weather_data.csv \
        --management-data raw/management_practices.csv \
        --output yield_training_data.csv
"""

import argparse
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Tuple
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ICRISATDataProcessor:
    """Process ICRISAT data for ML model training"""
    
    def __init__(self):
        self.crop_name_mapping = {
            'Paddy': 'rice',
            'Rice': 'rice',
            'Wheat': 'wheat',
            'Sugarcane': 'sugarcane',
            'Cotton': 'cotton',
            'Maize': 'maize',
            'Sorghum': 'sorghum',
            'Pearl Millet': 'pearl_millet',
            'Chickpea': 'chickpea',
            'Pigeon Pea': 'pigeon_pea',
            'Groundnut': 'groundnut',
            'Soybean': 'soybean'
        }
        
        self.season_mapping = {
            'Kharif': 'kharif',
            'Rabi': 'rabi',
            'Summer': 'summer',
            'Monsoon': 'kharif',
            'Winter': 'rabi'
        }
    
    def load_data(self, crop_path: str, soil_path: str, 
                  weather_path: str, management_path: str) -> Dict[str, pd.DataFrame]:
        """Load all ICRISAT data files"""
        logger.info("Loading ICRISAT data files...")
        
        data = {}
        
        try:
            data['crop'] = pd.read_csv(crop_path)
            logger.info(f"Loaded crop data: {len(data['crop'])} rows")
        except Exception as e:
            logger.error(f"Error loading crop data: {e}")
            raise
        
        try:
            data['soil'] = pd.read_csv(soil_path)
            logger.info(f"Loaded soil data: {len(data['soil'])} rows")
        except Exception as e:
            logger.error(f"Error loading soil data: {e}")
            raise
        
        try:
            data['weather'] = pd.read_csv(weather_path)
            logger.info(f"Loaded weather data: {len(data['weather'])} rows")
        except Exception as e:
            logger.error(f"Error loading weather data: {e}")
            raise
        
        try:
            data['management'] = pd.read_csv(management_path)
            logger.info(f"Loaded management data: {len(data['management'])} rows")
        except Exception as e:
            logger.error(f"Error loading management data: {e}")
            raise
        
        return data
    
    def standardize_crop_names(self, df: pd.DataFrame, col: str = 'crop_name') -> pd.DataFrame:
        """Standardize crop names to GramSense format"""
        logger.info("Standardizing crop names...")
        df[col] = df[col].map(self.crop_name_mapping)
        
        # Remove unmapped crops
        before = len(df)
        df = df[df[col].notna()].copy()
        after = len(df)
        
        if before > after:
            logger.warning(f"Removed {before - after} rows with unmapped crop names")
        
        return df
    
    def standardize_seasons(self, df: pd.DataFrame, col: str = 'season') -> pd.DataFrame:
        """Standardize season names"""
        logger.info("Standardizing season names...")
        df[col] = df[col].map(self.season_mapping)
        
        # Remove unmapped seasons
        before = len(df)
        df = df[df[col].notna()].copy()
        after = len(df)
        
        if before > after:
            logger.warning(f"Removed {before - after} rows with unmapped seasons")
        
        return df
    
    def process_crop_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Process crop production data"""
        logger.info("Processing crop production data...")
        
        # Standardize crop names and seasons
        df = self.standardize_crop_names(df)
        df = self.standardize_seasons(df)
        
        # Convert yield from kg/ha to tons/ha
        if 'yield_kg_per_ha' in df.columns:
            df['yield_tons_per_ha'] = df['yield_kg_per_ha'] / 1000
        elif 'yield_tons_per_ha' not in df.columns:
            raise ValueError("No yield column found in crop data")
        
        # Rename columns to GramSense format
        column_mapping = {
            'crop_name': 'crop_type',
            'village_code': 'village_id',
            'farm_id': 'farm_id',
            'year': 'year',
            'season': 'season'
        }
        
        df = df.rename(columns=column_mapping)
        
        # Keep only required columns
        required_cols = ['crop_type', 'season', 'year', 'village_id', 'yield_tons_per_ha']
        optional_cols = ['farm_id', 'area_ha']
        
        cols_to_keep = [col for col in required_cols + optional_cols if col in df.columns]
        df = df[cols_to_keep].copy()
        
        return df
    
    def process_soil_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Process soil properties data"""
        logger.info("Processing soil data...")
        
        # Rename columns
        column_mapping = {
            'village_code': 'village_id',
            'soil_ph': 'soil_ph',
            'organic_carbon_pct': 'soil_organic_carbon',
            'sand_pct': 'soil_sand',
            'silt_pct': 'soil_silt',
            'clay_pct': 'soil_clay'
        }
        
        df = df.rename(columns=column_mapping)
        
        # Calculate soil texture if percentages available
        if all(col in df.columns for col in ['soil_sand', 'soil_silt', 'soil_clay']):
            def get_texture(row):
                sand, silt, clay = row['soil_sand'], row['soil_silt'], row['soil_clay']
                if clay > 40:
                    return 'clay'
                elif sand > 50:
                    return 'sandy'
                elif silt > 40:
                    return 'silty'
                else:
                    return 'loam'
            
            df['soil_texture'] = df.apply(get_texture, axis=1)
        
        # Keep only required columns
        required_cols = ['village_id', 'soil_ph', 'soil_organic_carbon']
        optional_cols = ['soil_sand', 'soil_silt', 'soil_clay', 'soil_texture']
        
        cols_to_keep = [col for col in required_cols + optional_cols if col in df.columns]
        df = df[cols_to_keep].copy()
        
        # Aggregate by village (take mean)
        df = df.groupby('village_id').mean(numeric_only=True).reset_index()
        
        return df
    
    def process_weather_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Process weather data"""
        logger.info("Processing weather data...")
        
        # Rename columns
        column_mapping = {
            'village_code': 'village_id',
            'rainfall_mm': 'rainfall_mm',
            'temp_avg_c': 'avg_temperature_c',
            'year': 'year',
            'season': 'season'
        }
        
        df = df.rename(columns=column_mapping)
        
        # Standardize seasons
        if 'season' in df.columns:
            df = self.standardize_seasons(df)
        
        # Aggregate by village, year, season
        agg_dict = {
            'rainfall_mm': 'sum',  # Total seasonal rainfall
            'avg_temperature_c': 'mean'  # Average temperature
        }
        
        # Calculate rainfall coefficient of variation if daily data available
        if 'rainfall_daily' in df.columns or 'date' in df.columns:
            # Group by village, year, season and calculate CV
            rainfall_cv = df.groupby(['village_id', 'year', 'season'])['rainfall_mm'].apply(
                lambda x: x.std() / x.mean() if x.mean() > 0 else 0
            ).reset_index()
            rainfall_cv.columns = ['village_id', 'year', 'season', 'rainfall_cv']
        else:
            rainfall_cv = None
        
        # Aggregate
        df = df.groupby(['village_id', 'year', 'season']).agg(agg_dict).reset_index()
        
        # Merge rainfall CV if available
        if rainfall_cv is not None:
            df = df.merge(rainfall_cv, on=['village_id', 'year', 'season'], how='left')
        else:
            # Estimate rainfall CV based on total rainfall (higher rainfall = higher variability)
            df['rainfall_cv'] = np.clip(df['rainfall_mm'] / 1000, 0.2, 0.8)
        
        return df
    
    def process_management_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Process farm management practices data"""
        logger.info("Processing management data...")
        
        # Rename columns
        column_mapping = {
            'village_code': 'village_id',
            'farm_id': 'farm_id',
            'year': 'year',
            'season': 'season',
            'irrigation_source': 'irrigation_available',
            'fertilizer_kg_per_ha': 'fertilizer_kg_per_ha',
            'sowing_date': 'planting_day_of_year'
        }
        
        df = df.rename(columns=column_mapping)
        
        # Standardize seasons
        if 'season' in df.columns:
            df = self.standardize_seasons(df)
        
        # Convert irrigation to binary
        if 'irrigation_available' in df.columns:
            df['irrigation_available'] = df['irrigation_available'].apply(
                lambda x: 1 if pd.notna(x) and str(x).lower() not in ['none', 'no', 'rainfed'] else 0
            )
        
        # Convert sowing date to day of year
        if 'planting_day_of_year' in df.columns and df['planting_day_of_year'].dtype == 'object':
            df['planting_day_of_year'] = pd.to_datetime(df['planting_day_of_year'], errors='coerce').dt.dayofyear
        
        # Keep only required columns
        required_cols = ['village_id', 'year', 'season']
        optional_cols = ['farm_id', 'irrigation_available', 'fertilizer_kg_per_ha', 'planting_day_of_year']
        
        cols_to_keep = [col for col in required_cols + optional_cols if col in df.columns]
        df = df[cols_to_keep].copy()
        
        return df
    
    def merge_datasets(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Merge all datasets into unified training data"""
        logger.info("Merging datasets...")
        
        # Start with crop data
        merged = data['crop'].copy()
        logger.info(f"Starting with {len(merged)} crop records")
        
        # Merge soil data (by village)
        merged = merged.merge(data['soil'], on='village_id', how='left')
        logger.info(f"After soil merge: {len(merged)} records")
        
        # Merge weather data (by village, year, season)
        merged = merged.merge(data['weather'], on=['village_id', 'year', 'season'], how='left')
        logger.info(f"After weather merge: {len(merged)} records")
        
        # Merge management data (by village, year, season, and farm_id if available)
        merge_cols = ['village_id', 'year', 'season']
        if 'farm_id' in merged.columns and 'farm_id' in data['management'].columns:
            merge_cols.append('farm_id')
        
        merged = merged.merge(data['management'], on=merge_cols, how='left')
        logger.info(f"After management merge: {len(merged)} records")
        
        return merged
    
    def add_derived_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add derived features for better model performance"""
        logger.info("Adding derived features...")
        
        # Historical yield (previous year's yield for same crop and village)
        df = df.sort_values(['village_id', 'crop_type', 'year'])
        df['historical_yield_tons_per_ha'] = df.groupby(['village_id', 'crop_type'])['yield_tons_per_ha'].shift(1)
        
        # Fill missing historical yields with crop-specific mean
        crop_means = df.groupby('crop_type')['yield_tons_per_ha'].mean()
        df['historical_yield_tons_per_ha'] = df.apply(
            lambda row: crop_means[row['crop_type']] if pd.isna(row['historical_yield_tons_per_ha']) else row['historical_yield_tons_per_ha'],
            axis=1
        )
        
        # Rainfall adequacy (ratio of actual to optimal rainfall by crop)
        optimal_rainfall = {
            'rice': 1200, 'wheat': 600, 'sugarcane': 1500, 'cotton': 800,
            'maize': 700, 'sorghum': 600, 'pearl_millet': 500, 'chickpea': 400,
            'pigeon_pea': 600, 'groundnut': 600, 'soybean': 700
        }
        
        df['rainfall_adequacy'] = df.apply(
            lambda row: row['rainfall_mm'] / optimal_rainfall.get(row['crop_type'], 700),
            axis=1
        )
        
        # Temperature stress (deviation from optimal)
        df['temperature_stress'] = np.abs(df['avg_temperature_c'] - 25) / 10
        
        return df
    
    def clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean data: handle missing values, remove outliers"""
        logger.info("Cleaning data...")
        
        initial_rows = len(df)
        
        # Remove rows with missing critical values
        critical_cols = ['crop_type', 'season', 'year', 'yield_tons_per_ha', 'village_id']
        df = df.dropna(subset=critical_cols)
        logger.info(f"Removed {initial_rows - len(df)} rows with missing critical values")
        
        # Fill missing numerical values with median
        numerical_cols = df.select_dtypes(include=[np.number]).columns
        for col in numerical_cols:
            if df[col].isna().sum() > 0:
                median_val = df[col].median()
                df[col] = df[col].fillna(median_val)
                logger.info(f"Filled {col} missing values with median: {median_val:.2f}")
        
        # Remove outliers (values > 3 standard deviations)
        for col in ['yield_tons_per_ha', 'rainfall_mm', 'avg_temperature_c']:
            if col in df.columns:
                mean = df[col].mean()
                std = df[col].std()
                before = len(df)
                df = df[(df[col] >= mean - 3*std) & (df[col] <= mean + 3*std)]
                removed = before - len(df)
                if removed > 0:
                    logger.info(f"Removed {removed} outliers from {col}")
        
        # Validate ranges
        validations = {
            'yield_tons_per_ha': (0.1, 100),
            'soil_ph': (4.5, 8.5),
            'soil_organic_carbon': (0.1, 2.5),
            'rainfall_mm': (50, 2000),
            'avg_temperature_c': (10, 40)
        }
        
        for col, (min_val, max_val) in validations.items():
            if col in df.columns:
                before = len(df)
                df = df[(df[col] >= min_val) & (df[col] <= max_val)]
                removed = before - len(df)
                if removed > 0:
                    logger.info(f"Removed {removed} rows with {col} outside valid range [{min_val}, {max_val}]")
        
        logger.info(f"Final dataset: {len(df)} rows")
        
        return df
    
    def create_train_val_test_splits(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """Create train/validation/test splits (70/15/15) by year"""
        logger.info("Creating train/validation/test splits...")
        
        # Sort by year
        df = df.sort_values('year')
        
        # Get unique years
        years = sorted(df['year'].unique())
        n_years = len(years)
        
        # Split years: 70% train, 15% val, 15% test
        train_years = years[:int(0.7 * n_years)]
        val_years = years[int(0.7 * n_years):int(0.85 * n_years)]
        test_years = years[int(0.85 * n_years):]
        
        train_df = df[df['year'].isin(train_years)]
        val_df = df[df['year'].isin(val_years)]
        test_df = df[df['year'].isin(test_years)]
        
        logger.info(f"Train: {len(train_df)} samples ({len(train_years)} years: {min(train_years)}-{max(train_years)})")
        logger.info(f"Validation: {len(val_df)} samples ({len(val_years)} years: {min(val_years)}-{max(val_years)})")
        logger.info(f"Test: {len(test_df)} samples ({len(test_years)} years: {min(test_years)}-{max(test_years)})")
        
        return train_df, val_df, test_df
    
    def process(self, crop_path: str, soil_path: str, weather_path: str, 
                management_path: str, output_path: str):
        """Main processing pipeline"""
        logger.info("=" * 80)
        logger.info("ICRISAT Data Processing Pipeline")
        logger.info("=" * 80)
        
        # Load data
        data = self.load_data(crop_path, soil_path, weather_path, management_path)
        
        # Process each dataset
        data['crop'] = self.process_crop_data(data['crop'])
        data['soil'] = self.process_soil_data(data['soil'])
        data['weather'] = self.process_weather_data(data['weather'])
        data['management'] = self.process_management_data(data['management'])
        
        # Merge datasets
        merged = self.merge_datasets(data)
        
        # Add derived features
        merged = self.add_derived_features(merged)
        
        # Clean data
        merged = self.clean_data(merged)
        
        # Create splits
        train_df, val_df, test_df = self.create_train_val_test_splits(merged)
        
        # Save outputs
        output_dir = Path(output_path).parent
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save full dataset
        merged.to_csv(output_path, index=False)
        logger.info(f"Saved full dataset to: {output_path}")
        
        # Save splits
        train_path = output_dir / 'yield_training_data_train.csv'
        val_path = output_dir / 'yield_training_data_val.csv'
        test_path = output_dir / 'yield_training_data_test.csv'
        
        train_df.to_csv(train_path, index=False)
        val_df.to_csv(val_path, index=False)
        test_df.to_csv(test_path, index=False)
        
        logger.info(f"Saved train split to: {train_path}")
        logger.info(f"Saved validation split to: {val_path}")
        logger.info(f"Saved test split to: {test_path}")
        
        # Print summary statistics
        logger.info("=" * 80)
        logger.info("Dataset Summary")
        logger.info("=" * 80)
        logger.info(f"Total samples: {len(merged)}")
        logger.info(f"Crops: {merged['crop_type'].nunique()} ({', '.join(merged['crop_type'].unique())})")
        logger.info(f"Villages: {merged['village_id'].nunique()}")
        logger.info(f"Years: {merged['year'].nunique()} ({merged['year'].min()}-{merged['year'].max()})")
        logger.info(f"Seasons: {', '.join(merged['season'].unique())}")
        logger.info(f"\nYield statistics:")
        logger.info(f"  Mean: {merged['yield_tons_per_ha'].mean():.2f} tons/ha")
        logger.info(f"  Std: {merged['yield_tons_per_ha'].std():.2f} tons/ha")
        logger.info(f"  Min: {merged['yield_tons_per_ha'].min():.2f} tons/ha")
        logger.info(f"  Max: {merged['yield_tons_per_ha'].max():.2f} tons/ha")
        logger.info("=" * 80)
        logger.info("Processing complete!")
        logger.info("=" * 80)


def main():
    parser = argparse.ArgumentParser(description='Process ICRISAT data for ML training')
    parser.add_argument('--crop-data', required=True, help='Path to crop production CSV')
    parser.add_argument('--soil-data', required=True, help='Path to soil properties CSV')
    parser.add_argument('--weather-data', required=True, help='Path to weather data CSV')
    parser.add_argument('--management-data', required=True, help='Path to management practices CSV')
    parser.add_argument('--output', required=True, help='Output path for processed data')
    
    args = parser.parse_args()
    
    processor = ICRISATDataProcessor()
    processor.process(
        args.crop_data,
        args.soil_data,
        args.weather_data,
        args.management_data,
        args.output
    )


if __name__ == '__main__':
    main()
