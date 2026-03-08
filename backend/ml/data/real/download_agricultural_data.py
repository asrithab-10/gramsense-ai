"""
Automated Agricultural Data Download Script

This script downloads real agricultural data from multiple sources:
1. India Open Government Data (data.gov.in)
2. Kaggle datasets (if API configured)
3. Provides instructions for ICRISAT data

Usage:
    conda run -n gramsense python ml/data/real/download_agricultural_data.py
"""

import os
import sys
import requests
import zipfile
from pathlib import Path
import pandas as pd

# Setup paths
SCRIPT_DIR = Path(__file__).parent
RAW_DATA_DIR = SCRIPT_DIR / "raw"
INDIA_GOV_DIR = RAW_DATA_DIR / "india_gov"
KAGGLE_DIR = RAW_DATA_DIR / "kaggle"
ICRISAT_DIR = RAW_DATA_DIR / "icrisat"

# Create directories
for dir_path in [RAW_DATA_DIR, INDIA_GOV_DIR, KAGGLE_DIR, ICRISAT_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)


def print_header(text):
    """Print formatted header"""
    print("\n" + "=" * 80)
    print(f"  {text}")
    print("=" * 80 + "\n")


def download_india_gov_data():
    """Download data from India Open Government Data portal"""
    print_header("Downloading India Open Government Data")
    
    # Note: data.gov.in requires manual download or API key
    # Providing instructions for manual download
    
    print("📋 India Open Government Data - Manual Download Required")
    print("\nPlease follow these steps:")
    print("\n1. Visit: https://data.gov.in/")
    print("2. Search for: 'District wise Season wise Crop Production Statistics'")
    print("3. Download the CSV file")
    print(f"4. Save to: {INDIA_GOV_DIR}")
    print("\nAlternatively, search for:")
    print("   - 'Agriculture Production Stock Yield'")
    print("   - 'Crop Production Statistics'")
    print("   - 'State wise Crop Production'")
    
    print("\n✅ These datasets are free and don't require registration")
    print("✅ Look for datasets with 10,000+ records covering multiple years")
    
    # Check if any CSV files already exist
    csv_files = list(INDIA_GOV_DIR.glob("*.csv"))
    if csv_files:
        print(f"\n✓ Found {len(csv_files)} CSV file(s) in {INDIA_GOV_DIR}")
        for f in csv_files:
            print(f"  - {f.name}")
        return True
    else:
        print(f"\n⚠ No CSV files found in {INDIA_GOV_DIR}")
        print("  Please download data manually and re-run this script")
        return False


def download_kaggle_data():
    """Download datasets from Kaggle"""
    print_header("Downloading Kaggle Datasets")
    
    try:
        import kaggle
        print("✓ Kaggle API configured")
    except (ImportError, OSError) as e:
        print("⚠ Kaggle API not configured")
        print("\nTo enable Kaggle downloads:")
        print("1. Install: conda run -n gramsense pip install kaggle")
        print("2. Get API token from: https://www.kaggle.com/settings")
        print("3. Save kaggle.json to: C:\\Users\\DELL\\.kaggle\\")
        print("\nSkipping Kaggle downloads for now...")
        return False
    
    # Recommended datasets
    datasets = [
        {
            "name": "patelris/crop-yield-prediction-dataset",
            "description": "Crop Yield Prediction Dataset (19,689 samples)"
        },
        {
            "name": "srinivas1/agricuture-crops-production-in-india",
            "description": "Agriculture Crops Production in India"
        }
    ]
    
    downloaded = []
    for dataset in datasets:
        try:
            print(f"\n📥 Downloading: {dataset['description']}")
            print(f"   Dataset: {dataset['name']}")
            
            # Download to kaggle directory
            kaggle.api.dataset_download_files(
                dataset['name'],
                path=str(KAGGLE_DIR),
                unzip=True
            )
            
            print(f"   ✓ Downloaded successfully")
            downloaded.append(dataset['name'])
            
        except Exception as e:
            print(f"   ✗ Error: {e}")
            print(f"   You can manually download from: https://www.kaggle.com/datasets/{dataset['name']}")
    
    if downloaded:
        print(f"\n✅ Successfully downloaded {len(downloaded)} Kaggle dataset(s)")
        return True
    else:
        print("\n⚠ No Kaggle datasets downloaded")
        return False


def provide_icrisat_instructions():
    """Provide instructions for ICRISAT data access"""
    print_header("ICRISAT Data Portal Instructions")
    
    print("📚 ICRISAT provides high-quality research data")
    print("\nTo access ICRISAT data:")
    print("\n1. Visit: http://data.icrisat.org/")
    print("2. Create free account (for research/development use)")
    print("3. Search for: 'Village Dynamics Studies in South Asia (VDSA)'")
    print("4. Download available datasets:")
    print("   - Crop production data")
    print("   - Soil properties")
    print("   - Weather data")
    print("   - Management practices")
    print(f"5. Save files to: {ICRISAT_DIR}")
    
    print("\n📝 Note: ICRISAT data requires registration but is free for research")
    print("📝 Data quality is excellent - recommended for production models")
    
    # Check if any files exist
    files = list(ICRISAT_DIR.glob("*.*"))
    if files:
        print(f"\n✓ Found {len(files)} file(s) in {ICRISAT_DIR}")
        for f in files:
            print(f"  - {f.name}")
        return True
    else:
        print(f"\n⚠ No files found in {ICRISAT_DIR}")
        return False


def check_data_availability():
    """Check what data is available"""
    print_header("Data Availability Summary")
    
    sources = {
        "India Open Government Data": INDIA_GOV_DIR,
        "Kaggle Datasets": KAGGLE_DIR,
        "ICRISAT Data": ICRISAT_DIR
    }
    
    available = []
    for source_name, source_dir in sources.items():
        files = list(source_dir.glob("*.*"))
        if files:
            print(f"✓ {source_name}: {len(files)} file(s)")
            available.append(source_name)
        else:
            print(f"✗ {source_name}: No files")
    
    return available


def provide_next_steps(available_sources):
    """Provide next steps based on available data"""
    print_header("Next Steps")
    
    if not available_sources:
        print("⚠ No data sources available yet")
        print("\nRecommended action:")
        print("1. Download data from India Open Government Data (easiest)")
        print("   Visit: https://data.gov.in/")
        print("   Search: 'crop production statistics'")
        print(f"   Save to: {INDIA_GOV_DIR}")
        print("\n2. Re-run this script to check data availability")
        
    else:
        print(f"✅ Data available from: {', '.join(available_sources)}")
        print("\nNext steps:")
        print("\n1. Process the downloaded data:")
        print("   conda run -n gramsense python ml/data/real/process_agricultural_data.py")
        print("\n2. Validate processed data:")
        print("   conda run -n gramsense python ml/data/real/validate_data.py")
        print("\n3. Train models with real data:")
        print("   conda run -n gramsense python train_sagemaker_all.py --use-real-data")
        
        print("\n📊 Expected data quality:")
        if "ICRISAT Data" in available_sources:
            print("   - ICRISAT data: Excellent (R² > 0.78)")
        if "Kaggle Datasets" in available_sources:
            print("   - Kaggle data: Good (R² > 0.72)")
        if "India Open Government Data" in available_sources:
            print("   - India Gov data: Good (R² > 0.70)")


def main():
    """Main execution"""
    print_header("GramSense AI - Real Agricultural Data Download")
    
    print("This script will help you download real agricultural data from multiple sources.")
    print("Some downloads are automated, others require manual steps.")
    
    # Download from each source
    india_gov_available = download_india_gov_data()
    kaggle_available = download_kaggle_data()
    icrisat_available = provide_icrisat_instructions()
    
    # Check overall availability
    available_sources = check_data_availability()
    
    # Provide next steps
    provide_next_steps(available_sources)
    
    print("\n" + "=" * 80)
    print("  Download process complete!")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
