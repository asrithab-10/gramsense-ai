"""
Map soil types to soil properties (pH, OC, texture)
Based on standard soil classification characteristics
"""
import pandas as pd
import numpy as np

print("=" * 80)
print("SOIL TYPE TO PROPERTY MAPPING")
print("=" * 80)

# ============================================================================
# SOIL TYPE PROPERTY LOOKUP TABLE
# ============================================================================
# Based on standard soil classification characteristics

SOIL_TYPE_PROPERTIES = {
    'ORTHIDS': {
        'ph': 7.5,           # Slightly alkaline
        'oc': 0.4,           # Low organic carbon (arid soils)
        'ec': 0.3,           # Low salinity
        'sand': 45,          # Sandy texture
        'silt': 35,
        'clay': 20
    },
    'SANDY ALFISOL': {
        'ph': 6.2,           # Slightly acidic
        'oc': 0.6,           # Low-moderate organic carbon
        'ec': 0.2,           # Low salinity
        'sand': 65,          # Sandy dominant
        'silt': 20,
        'clay': 15
    },
    'LOAMY ALFISOLS': {
        'ph': 6.5,           # Slightly acidic
        'oc': 0.8,           # Moderate organic carbon
        'ec': 0.25,          # Low salinity
        'sand': 40,          # Balanced loamy texture
        'silt': 40,
        'clay': 20
    },
    'VERTISOLS': {
        'ph': 7.8,           # Alkaline
        'oc': 1.0,           # Moderate-high organic carbon
        'ec': 0.4,           # Moderate salinity
        'sand': 20,          # Clay dominant (shrink-swell soils)
        'silt': 30,
        'clay': 50
    },
    'VERTIC SOILS': {
        'ph': 7.6,           # Slightly alkaline
        'oc': 0.9,           # Moderate organic carbon
        'ec': 0.35,          # Moderate salinity
        'sand': 25,          # High clay content
        'silt': 30,
        'clay': 45
    },
    'UDUPTS/UDALFS': {
        'ph': 6.0,           # Acidic (humid climate soils)
        'oc': 1.2,           # High organic carbon
        'ec': 0.15,          # Very low salinity
        'sand': 50,          # Sandy-loamy
        'silt': 30,
        'clay': 20
    }
}

print("\nSoil Type Property Lookup Table:")
print("-" * 80)
for soil_type, props in SOIL_TYPE_PROPERTIES.items():
    print(f"\n{soil_type}:")
    print(f"  pH: {props['ph']}")
    print(f"  Organic Carbon: {props['oc']}%")
    print(f"  EC: {props['ec']} dS/m")
    print(f"  Texture: {props['sand']}% sand, {props['silt']}% silt, {props['clay']}% clay")

# ============================================================================
# LOAD SOIL TYPE DATA
# ============================================================================

print("\n" + "=" * 80)
print("LOADING SOIL TYPE DATA")
print("=" * 80)

soil_df = pd.read_csv('backend/ml/data/raw/ICRISAT-District Level Data-SoilType.csv')
print(f"Loaded {len(soil_df)} soil type records")

# ============================================================================
# PARSE SOIL TYPE PERCENTAGES
# ============================================================================

print("\n" + "=" * 80)
print("PARSING SOIL TYPE PERCENTAGES")
print("=" * 80)

import re

def parse_soil_types(soil_string):
    """Parse soil type string and return dict with percentages"""
    result = {}
    if pd.isna(soil_string):
        return result
    
    parts = soil_string.split(';')
    for part in parts:
        part = part.strip()
        match = re.match(r'(.+?)\s*-\s*(\d+)%', part)
        if match:
            soil_type = match.group(1).strip()
            percentage = int(match.group(2))
            result[soil_type] = percentage
    
    return result

# ============================================================================
# CALCULATE WEIGHTED SOIL PROPERTIES
# ============================================================================

print("\n" + "=" * 80)
print("CALCULATING WEIGHTED SOIL PROPERTIES")
print("=" * 80)

soil_properties = []

for idx, row in soil_df.iterrows():
    district = row['Dist Name']
    parsed = parse_soil_types(row['SOIL TYPE PERCENT (Percent)'])
    
    # Calculate weighted average of properties
    weighted_ph = 0
    weighted_oc = 0
    weighted_ec = 0
    weighted_sand = 0
    weighted_silt = 0
    weighted_clay = 0
    total_weight = 0
    
    for soil_type, percentage in parsed.items():
        if soil_type in SOIL_TYPE_PROPERTIES:
            props = SOIL_TYPE_PROPERTIES[soil_type]
            weight = percentage / 100.0
            
            weighted_ph += props['ph'] * weight
            weighted_oc += props['oc'] * weight
            weighted_ec += props['ec'] * weight
            weighted_sand += props['sand'] * weight
            weighted_silt += props['silt'] * weight
            weighted_clay += props['clay'] * weight
            total_weight += weight
        else:
            print(f"   ⚠️ Unknown soil type: {soil_type} in {district}")
    
    if total_weight > 0:
        soil_properties.append({
            'district': district,
            'soil_ph_estimated': round(weighted_ph, 2),
            'soil_oc_estimated': round(weighted_oc, 2),
            'soil_ec_estimated': round(weighted_ec, 2),
            'soil_sand_pct': round(weighted_sand, 1),
            'soil_silt_pct': round(weighted_silt, 1),
            'soil_clay_pct': round(weighted_clay, 1),
            'soil_types': row['SOIL TYPE PERCENT (Percent)']
        })

soil_props_df = pd.DataFrame(soil_properties)
print(f"✅ Calculated properties for {len(soil_props_df)} districts")

# ============================================================================
# DISPLAY RESULTS
# ============================================================================

print("\n" + "=" * 80)
print("ESTIMATED SOIL PROPERTIES BY DISTRICT")
print("=" * 80)

print("\nSample results:")
print(soil_props_df[['district', 'soil_ph_estimated', 'soil_oc_estimated', 
                     'soil_sand_pct', 'soil_silt_pct', 'soil_clay_pct']].head(10))

print("\n" + "=" * 80)
print("PROPERTY STATISTICS")
print("=" * 80)

print("\nEstimated Soil Properties:")
print(soil_props_df[['soil_ph_estimated', 'soil_oc_estimated', 'soil_ec_estimated',
                     'soil_sand_pct', 'soil_silt_pct', 'soil_clay_pct']].describe())

# ============================================================================
# SAVE RESULTS
# ============================================================================

print("\n" + "=" * 80)
print("SAVING RESULTS")
print("=" * 80)

soil_props_df.to_csv('backend/ml/data/processed/soil_properties_from_types.csv', index=False)
print(f"✅ Saved: backend/ml/data/processed/soil_properties_from_types.csv")
print(f"   {len(soil_props_df)} districts with estimated soil properties")

print("\n" + "=" * 80)
print("SOIL TYPE MAPPING COMPLETE!")
print("=" * 80)
print("\nNext steps:")
print("  1. Merge with existing soil health data (AP districts)")
print("  2. Use estimated properties for districts without soil health data")
print("  3. Add soil texture (sand/silt/clay) to training dataset")
print("=" * 80)
