"""
Data Validation Script

Validates processed ICRISAT data for ML training.
Checks data quality, completeness, and readiness for model training.

Usage:
    python validate_data.py --data yield_training_data.csv
"""

import argparse
import pandas as pd
import numpy as np
from pathlib import Path
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DataValidator:
    """Validate processed agricultural data"""
    
    def __init__(self):
        self.required_features = [
            'crop_type',
            'season',
            'year',
            'village_id',
            'yield_tons_per_ha',
            'soil_ph',
            'soil_organic_carbon',
            'rainfall_mm',
            'avg_temperature_c'
        ]
        
        self.optional_features = [
            'soil_sand',
            'soil_silt',
            'soil_clay',
            'soil_texture',
            'rainfall_cv',
            'irrigation_available',
            'fertilizer_kg_per_ha',
            'planting_day_of_year',
            'historical_yield_tons_per_ha',
            'rainfall_adequacy',
            'temperature_stress'
        ]
        
        self.value_ranges = {
            'yield_tons_per_ha': (0.1, 100),
            'soil_ph': (4.5, 8.5),
            'soil_organic_carbon': (0.1, 2.5),
            'rainfall_mm': (50, 2000),
            'avg_temperature_c': (10, 40),
            'rainfall_cv': (0, 1),
            'irrigation_available': (0, 1),
            'fertilizer_kg_per_ha': (0, 500),
            'planting_day_of_year': (1, 365)
        }
        
        self.validation_results = {
            'passed': [],
            'warnings': [],
            'errors': []
        }
    
    def log_pass(self, message: str):
        """Log a passed validation"""
        self.validation_results['passed'].append(message)
        logger.info(f"✓ {message}")
    
    def log_warning(self, message: str):
        """Log a warning"""
        self.validation_results['warnings'].append(message)
        logger.warning(f"⚠ {message}")
    
    def log_error(self, message: str):
        """Log an error"""
        self.validation_results['errors'].append(message)
        logger.error(f"✗ {message}")
    
    def check_file_exists(self, file_path: str) -> pd.DataFrame:
        """Check if file exists and load it"""
        logger.info("=" * 80)
        logger.info("File Validation")
        logger.info("=" * 80)
        
        path = Path(file_path)
        
        if not path.exists():
            self.log_error(f"File not found: {file_path}")
            raise FileNotFoundError(f"File not found: {file_path}")
        
        self.log_pass(f"File exists: {file_path}")
        
        try:
            df = pd.read_csv(file_path)
            self.log_pass(f"File loaded successfully: {len(df)} rows, {len(df.columns)} columns")
            return df
        except Exception as e:
            self.log_error(f"Failed to load file: {e}")
            raise
    
    def check_required_features(self, df: pd.DataFrame):
        """Check if all required features are present"""
        logger.info("\n" + "=" * 80)
        logger.info("Feature Validation")
        logger.info("=" * 80)
        
        missing_features = [f for f in self.required_features if f not in df.columns]
        
        if missing_features:
            self.log_error(f"Missing required features: {', '.join(missing_features)}")
        else:
            self.log_pass(f"All {len(self.required_features)} required features present")
        
        # Check optional features
        present_optional = [f for f in self.optional_features if f in df.columns]
        missing_optional = [f for f in self.optional_features if f not in df.columns]
        
        if present_optional:
            self.log_pass(f"Optional features present: {len(present_optional)}/{len(self.optional_features)}")
            logger.info(f"  Present: {', '.join(present_optional)}")
        
        if missing_optional:
            self.log_warning(f"Optional features missing: {', '.join(missing_optional)}")
    
    def check_missing_values(self, df: pd.DataFrame):
        """Check for missing values"""
        logger.info("\n" + "=" * 80)
        logger.info("Missing Values Check")
        logger.info("=" * 80)
        
        missing_counts = df[self.required_features].isnull().sum()
        
        if missing_counts.sum() == 0:
            self.log_pass("No missing values in required features")
        else:
            for feature, count in missing_counts[missing_counts > 0].items():
                pct = (count / len(df)) * 100
                if pct > 5:
                    self.log_error(f"{feature}: {count} missing ({pct:.1f}%)")
                else:
                    self.log_warning(f"{feature}: {count} missing ({pct:.1f}%)")
    
    def check_value_ranges(self, df: pd.DataFrame):
        """Check if values are within expected ranges"""
        logger.info("\n" + "=" * 80)
        logger.info("Value Range Validation")
        logger.info("=" * 80)
        
        for feature, (min_val, max_val) in self.value_ranges.items():
            if feature not in df.columns:
                continue
            
            out_of_range = ((df[feature] < min_val) | (df[feature] > max_val)).sum()
            
            if out_of_range == 0:
                self.log_pass(f"{feature}: All values in range [{min_val}, {max_val}]")
            else:
                pct = (out_of_range / len(df)) * 100
                actual_min = df[feature].min()
                actual_max = df[feature].max()
                
                if pct > 1:
                    self.log_error(
                        f"{feature}: {out_of_range} values ({pct:.1f}%) outside range "
                        f"[{min_val}, {max_val}]. Actual: [{actual_min:.2f}, {actual_max:.2f}]"
                    )
                else:
                    self.log_warning(
                        f"{feature}: {out_of_range} values ({pct:.1f}%) outside range "
                        f"[{min_val}, {max_val}]"
                    )
    
    def check_sample_size(self, df: pd.DataFrame):
        """Check if sample size is sufficient"""
        logger.info("\n" + "=" * 80)
        logger.info("Sample Size Validation")
        logger.info("=" * 80)
        
        total_samples = len(df)
        
        if total_samples >= 50000:
            self.log_pass(f"Excellent sample size: {total_samples:,} samples")
        elif total_samples >= 10000:
            self.log_pass(f"Good sample size: {total_samples:,} samples")
        elif total_samples >= 5000:
            self.log_warning(f"Moderate sample size: {total_samples:,} samples (recommend 10,000+)")
        else:
            self.log_error(f"Insufficient sample size: {total_samples:,} samples (minimum 5,000)")
    
    def check_crop_distribution(self, df: pd.DataFrame):
        """Check crop distribution"""
        logger.info("\n" + "=" * 80)
        logger.info("Crop Distribution")
        logger.info("=" * 80)
        
        crop_counts = df['crop_type'].value_counts()
        
        logger.info(f"Total crops: {len(crop_counts)}")
        for crop, count in crop_counts.items():
            pct = (count / len(df)) * 100
            logger.info(f"  {crop}: {count:,} samples ({pct:.1f}%)")
            
            if count < 100:
                self.log_warning(f"{crop}: Only {count} samples (recommend 100+ per crop)")
            else:
                self.log_pass(f"{crop}: {count} samples")
    
    def check_temporal_coverage(self, df: pd.DataFrame):
        """Check temporal coverage"""
        logger.info("\n" + "=" * 80)
        logger.info("Temporal Coverage")
        logger.info("=" * 80)
        
        years = sorted(df['year'].unique())
        n_years = len(years)
        year_range = f"{min(years)}-{max(years)}"
        
        if n_years >= 10:
            self.log_pass(f"Excellent temporal coverage: {n_years} years ({year_range})")
        elif n_years >= 5:
            self.log_pass(f"Good temporal coverage: {n_years} years ({year_range})")
        elif n_years >= 3:
            self.log_warning(f"Moderate temporal coverage: {n_years} years ({year_range}) - recommend 5+")
        else:
            self.log_error(f"Insufficient temporal coverage: {n_years} years ({year_range}) - minimum 3")
        
        # Check samples per year
        samples_per_year = df.groupby('year').size()
        logger.info(f"\nSamples per year:")
        for year, count in samples_per_year.items():
            logger.info(f"  {year}: {count:,} samples")
    
    def check_spatial_coverage(self, df: pd.DataFrame):
        """Check spatial coverage"""
        logger.info("\n" + "=" * 80)
        logger.info("Spatial Coverage")
        logger.info("=" * 80)
        
        n_villages = df['village_id'].nunique()
        
        if n_villages >= 100:
            self.log_pass(f"Excellent spatial coverage: {n_villages} villages")
        elif n_villages >= 50:
            self.log_pass(f"Good spatial coverage: {n_villages} villages")
        elif n_villages >= 20:
            self.log_warning(f"Moderate spatial coverage: {n_villages} villages - recommend 50+")
        else:
            self.log_error(f"Insufficient spatial coverage: {n_villages} villages - minimum 20")
        
        # Check samples per village
        samples_per_village = df.groupby('village_id').size()
        logger.info(f"\nSamples per village:")
        logger.info(f"  Mean: {samples_per_village.mean():.1f}")
        logger.info(f"  Median: {samples_per_village.median():.1f}")
        logger.info(f"  Min: {samples_per_village.min()}")
        logger.info(f"  Max: {samples_per_village.max()}")
    
    def check_season_distribution(self, df: pd.DataFrame):
        """Check season distribution"""
        logger.info("\n" + "=" * 80)
        logger.info("Season Distribution")
        logger.info("=" * 80)
        
        season_counts = df['season'].value_counts()
        
        for season, count in season_counts.items():
            pct = (count / len(df)) * 100
            logger.info(f"  {season}: {count:,} samples ({pct:.1f}%)")
            
            if count < 1000:
                self.log_warning(f"{season}: Only {count} samples")
            else:
                self.log_pass(f"{season}: {count} samples")
    
    def check_data_quality_metrics(self, df: pd.DataFrame):
        """Check overall data quality metrics"""
        logger.info("\n" + "=" * 80)
        logger.info("Data Quality Metrics")
        logger.info("=" * 80)
        
        # Yield statistics
        yield_stats = df['yield_tons_per_ha'].describe()
        logger.info(f"\nYield statistics (tons/ha):")
        logger.info(f"  Mean: {yield_stats['mean']:.2f}")
        logger.info(f"  Std: {yield_stats['std']:.2f}")
        logger.info(f"  Min: {yield_stats['min']:.2f}")
        logger.info(f"  25%: {yield_stats['25%']:.2f}")
        logger.info(f"  50%: {yield_stats['50%']:.2f}")
        logger.info(f"  75%: {yield_stats['75%']:.2f}")
        logger.info(f"  Max: {yield_stats['max']:.2f}")
        
        # Check for reasonable yield values
        if yield_stats['mean'] < 0.5 or yield_stats['mean'] > 50:
            self.log_warning(f"Unusual mean yield: {yield_stats['mean']:.2f} tons/ha")
        else:
            self.log_pass(f"Reasonable mean yield: {yield_stats['mean']:.2f} tons/ha")
        
        # Coefficient of variation
        cv = yield_stats['std'] / yield_stats['mean']
        logger.info(f"\nYield coefficient of variation: {cv:.2f}")
        
        if cv > 1.0:
            self.log_warning(f"High yield variability (CV={cv:.2f})")
        else:
            self.log_pass(f"Reasonable yield variability (CV={cv:.2f})")
    
    def print_summary(self):
        """Print validation summary"""
        logger.info("\n" + "=" * 80)
        logger.info("VALIDATION SUMMARY")
        logger.info("=" * 80)
        
        logger.info(f"\n✓ Passed: {len(self.validation_results['passed'])}")
        logger.info(f"⚠ Warnings: {len(self.validation_results['warnings'])}")
        logger.info(f"✗ Errors: {len(self.validation_results['errors'])}")
        
        if self.validation_results['errors']:
            logger.error("\nCritical errors found:")
            for error in self.validation_results['errors']:
                logger.error(f"  - {error}")
            logger.error("\n✗ Data validation FAILED")
            logger.error("Please fix errors before training models")
            return False
        elif self.validation_results['warnings']:
            logger.warning("\nWarnings found:")
            for warning in self.validation_results['warnings']:
                logger.warning(f"  - {warning}")
            logger.warning("\n⚠ Data validation PASSED with warnings")
            logger.warning("Consider addressing warnings for better model performance")
            return True
        else:
            logger.info("\n✓ Data validation PASSED")
            logger.info("Data is ready for model training!")
            return True
    
    def validate(self, file_path: str) -> bool:
        """Run all validation checks"""
        logger.info("=" * 80)
        logger.info("ICRISAT Data Validation")
        logger.info("=" * 80)
        
        # Load data
        df = self.check_file_exists(file_path)
        
        # Run all checks
        self.check_required_features(df)
        self.check_missing_values(df)
        self.check_value_ranges(df)
        self.check_sample_size(df)
        self.check_crop_distribution(df)
        self.check_temporal_coverage(df)
        self.check_spatial_coverage(df)
        self.check_season_distribution(df)
        self.check_data_quality_metrics(df)
        
        # Print summary
        return self.print_summary()


def main():
    parser = argparse.ArgumentParser(description='Validate processed ICRISAT data')
    parser.add_argument('--data', required=True, help='Path to processed data CSV')
    
    args = parser.parse_args()
    
    validator = DataValidator()
    success = validator.validate(args.data)
    
    # Exit with appropriate code
    exit(0 if success else 1)


if __name__ == '__main__':
    main()
