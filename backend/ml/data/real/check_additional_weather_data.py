"""
Check additional weather and water data files
"""
import pandas as pd
import os

files_to_check = [
    'wind-speed.xlsx',
    'groundwater.xlsx', 
    'runoff.xlsx'
]

for filename in files_to_check:
    filepath = f'backend/ml/data/raw/{filename}'
    
    print("=" * 80)
    print(f"FILE: {filename}")
    print("=" * 80)
    
    if os.path.exists(filepath):
        try:
            df = pd.read_excel(filepath)
            print(f"Shape: {df.shape}")
            print(f"\nColumns: {list(df.columns)}")
            print(f"\nFirst 5 rows:")
            print(df.head())
            print(f"\nData types:")
            print(df.dtypes)
        except Exception as e:
            print(f"Error reading file: {e}")
    else:
        print("File not found")
    
    print()
