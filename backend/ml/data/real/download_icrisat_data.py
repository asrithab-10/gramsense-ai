"""
ICRISAT Data Download Script

This script helps download ICRISAT data from their data portal.
Since ICRISAT requires authentication, this script provides instructions
and helper functions for manual download.

Usage:
    python download_icrisat_data.py --output-dir raw/
"""

import argparse
import requests
from pathlib import Path
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def print_download_instructions():
    """Print instructions for downloading ICRISAT data"""
    
    instructions = """
    ================================================================================
    ICRISAT Data Download Instructions
    ================================================================================
    
    ICRISAT data requires registration and manual download. Follow these steps:
    
    STEP 1: Create ICRISAT Account
    --------------------------------------------------------------------------------
    1. Visit: https://data.icrisat.org/
    2. Click "Register" (top right)
    3. Fill in your details:
       - Name
       - Email
       - Organization
       - Purpose: "Agricultural research and development"
    4. Verify your email
    
    STEP 2: Access Village Dynamics Studies in South Asia (VDSA)
    --------------------------------------------------------------------------------
    1. Login to https://data.icrisat.org/
    2. Navigate to: Datasets → Village Dynamics Studies in South Asia (VDSA)
    3. Or direct link: https://data.icrisat.org/dld/dataset/vdsa
    
    STEP 3: Download Required Datasets
    --------------------------------------------------------------------------------
    Download the following files (CSV format):
    
    1. Crop Production Data (2010-2023)
       - File: vdsa_crop_production_2010_2023.csv
       - Contains: crop type, yield, area, season, year, village
       - Size: ~50 MB
       
    2. Soil Analysis Data
       - File: vdsa_soil_properties.csv
       - Contains: pH, organic carbon, texture, village
       - Size: ~5 MB
       
    3. Weather Station Data
       - File: vdsa_weather_data.csv
       - Contains: rainfall, temperature, season, year, village
       - Size: ~20 MB
       
    4. Farm Management Practices
       - File: vdsa_management_practices.csv
       - Contains: irrigation, fertilizer, planting dates
       - Size: ~10 MB
    
    STEP 4: Save Files
    --------------------------------------------------------------------------------
    Save all downloaded files to: backend/ml/data/real/raw/
    
    Expected file structure:
    backend/ml/data/real/raw/
    ├── vdsa_crop_production_2010_2023.csv
    ├── vdsa_soil_properties.csv
    ├── vdsa_weather_data.csv
    └── vdsa_management_practices.csv
    
    STEP 5: Process Data
    --------------------------------------------------------------------------------
    After downloading, run the processing script:
    
    cd backend
    python ml/data/real/process_icrisat_data.py \\
        --crop-data ml/data/real/raw/vdsa_crop_production_2010_2023.csv \\
        --soil-data ml/data/real/raw/vdsa_soil_properties.csv \\
        --weather-data ml/data/real/raw/vdsa_weather_data.csv \\
        --management-data ml/data/real/raw/vdsa_management_practices.csv \\
        --output ml/data/real/yield_training_data.csv
    
    ================================================================================
    Alternative Data Sources
    ================================================================================
    
    If ICRISAT data is not accessible, consider these alternatives:
    
    1. State Agricultural Departments
       - Maharashtra: https://krishi.maharashtra.gov.in/
       - Karnataka: https://raitamitra.karnataka.gov.in/
       - Contact district agricultural offices
    
    2. Government Open Data Portal
       - https://data.gov.in/
       - Search: "crop yield", "agricultural production"
       - Download district-level data
    
    3. ICAR Research Stations
       - Contact nearest ICAR research station
       - Request field trial data
    
    4. Use Synthetic Data (for development)
       - Run: python ml/data/synthetic/generate_yield_data.py --samples 50000
       - Good for testing, not for production
    
    ================================================================================
    Need Help?
    ================================================================================
    
    ICRISAT Support:
    - Email: data@cgiar.org
    - Website: https://data.icrisat.org/contact
    
    GramSense AI Support:
    - Check: backend/ml/data/real/ICRISAT_DATA_GUIDE.md
    - Review: backend/ml/README.md
    
    ================================================================================
    """
    
    print(instructions)


def check_files_exist(output_dir: Path) -> bool:
    """Check if ICRISAT data files exist"""
    
    required_files = [
        'vdsa_crop_production_2010_2023.csv',
        'vdsa_soil_properties.csv',
        'vdsa_weather_data.csv',
        'vdsa_management_practices.csv'
    ]
    
    # Alternative file names
    alternative_patterns = [
        ['crop_production', 'crop', 'yield'],
        ['soil', 'soil_properties'],
        ['weather', 'climate', 'rainfall'],
        ['management', 'practices', 'farm']
    ]
    
    found_files = []
    missing_files = []
    
    for i, required_file in enumerate(required_files):
        file_path = output_dir / required_file
        
        if file_path.exists():
            found_files.append(required_file)
            logger.info(f"✓ Found: {required_file}")
        else:
            # Check for alternative names
            found_alternative = False
            for csv_file in output_dir.glob('*.csv'):
                if any(pattern in csv_file.name.lower() for pattern in alternative_patterns[i]):
                    found_files.append(csv_file.name)
                    logger.info(f"✓ Found alternative: {csv_file.name}")
                    found_alternative = True
                    break
            
            if not found_alternative:
                missing_files.append(required_file)
                logger.warning(f"✗ Missing: {required_file}")
    
    if missing_files:
        logger.warning(f"\nMissing {len(missing_files)} required files:")
        for file in missing_files:
            logger.warning(f"  - {file}")
        return False
    else:
        logger.info(f"\n✓ All required files found ({len(found_files)} files)")
        return True


def create_sample_data_structure(output_dir: Path):
    """Create sample CSV files with correct structure for reference"""
    
    logger.info("Creating sample data structure files...")
    
    # Sample crop production data
    crop_sample = """crop_name,season,year,village_code,farm_id,yield_kg_per_ha,area_ha
Rice,Kharif,2020,VIL001,F001,4500,2.5
Wheat,Rabi,2020,VIL001,F001,3200,2.0
Sugarcane,Kharif,2020,VIL002,F002,65000,1.5
Cotton,Kharif,2020,VIL003,F003,1800,3.0
"""
    
    # Sample soil data
    soil_sample = """village_code,soil_ph,organic_carbon_pct,sand_pct,silt_pct,clay_pct
VIL001,6.5,0.8,45,30,25
VIL002,7.2,1.2,35,35,30
VIL003,6.8,0.6,55,25,20
"""
    
    # Sample weather data
    weather_sample = """village_code,year,season,rainfall_mm,temp_avg_c,date
VIL001,2020,Kharif,850,28.5,2020-06-15
VIL001,2020,Kharif,120,29.2,2020-07-15
VIL002,2020,Kharif,920,27.8,2020-06-15
VIL003,2020,Kharif,780,30.1,2020-06-15
"""
    
    # Sample management data
    management_sample = """village_code,farm_id,year,season,irrigation_source,fertilizer_kg_per_ha,sowing_date
VIL001,F001,2020,Kharif,Borewell,120,2020-06-10
VIL001,F001,2020,Rabi,Canal,100,2020-11-05
VIL002,F002,2020,Kharif,Canal,150,2020-06-15
VIL003,F003,2020,Kharif,Rainfed,80,2020-06-20
"""
    
    # Create samples directory
    samples_dir = output_dir / 'samples'
    samples_dir.mkdir(parents=True, exist_ok=True)
    
    # Write sample files
    (samples_dir / 'sample_crop_production.csv').write_text(crop_sample)
    (samples_dir / 'sample_soil_properties.csv').write_text(soil_sample)
    (samples_dir / 'sample_weather_data.csv').write_text(weather_sample)
    (samples_dir / 'sample_management_practices.csv').write_text(management_sample)
    
    logger.info(f"Sample files created in: {samples_dir}")
    logger.info("Use these as reference for the expected data structure")


def main():
    parser = argparse.ArgumentParser(description='Download ICRISAT data')
    parser.add_argument('--output-dir', default='raw', help='Output directory for downloaded files')
    parser.add_argument('--check-only', action='store_true', help='Only check if files exist')
    parser.add_argument('--create-samples', action='store_true', help='Create sample data structure files')
    
    args = parser.parse_args()
    
    # Create output directory
    output_dir = Path(__file__).parent / args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Output directory: {output_dir}")
    
    if args.create_samples:
        create_sample_data_structure(output_dir)
        return
    
    if args.check_only:
        files_exist = check_files_exist(output_dir)
        if files_exist:
            logger.info("\n✓ Ready to process data!")
            logger.info("Run: python ml/data/real/process_icrisat_data.py")
        else:
            logger.warning("\n✗ Please download missing files first")
            print_download_instructions()
        return
    
    # Print download instructions
    print_download_instructions()
    
    # Check if files already exist
    logger.info("\nChecking for existing files...")
    files_exist = check_files_exist(output_dir)
    
    if files_exist:
        logger.info("\n✓ Files already downloaded!")
        logger.info("Ready to process data")
    else:
        logger.info("\nPlease download the files following the instructions above")


if __name__ == '__main__':
    main()
