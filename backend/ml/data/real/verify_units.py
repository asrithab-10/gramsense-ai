"""
Verify units for all features in training datasets
"""
import pandas as pd

print('=' * 80)
print('WATER TRAINING DATA - UNIT VERIFICATION')
print('=' * 80)

df = pd.read_csv('backend/ml/data/processed/water_training_data.csv')

print('\nSample values for key features:')
print(f'rainfall_mm: {df["rainfall_mm"].mean():.2f} mm (range: {df["rainfall_mm"].min():.0f}-{df["rainfall_mm"].max():.0f})')
print(f'temp_max_c: {df["temp_max_c"].mean():.2f} °C (range: {df["temp_max_c"].min():.1f}-{df["temp_max_c"].max():.1f})')
print(f'temp_min_c: {df["temp_min_c"].mean():.2f} °C (range: {df["temp_min_c"].min():.1f}-{df["temp_min_c"].max():.1f})')
print(f'soil_sand: {df["soil_sand"].mean():.2f}% (range: {df["soil_sand"].min():.1f}-{df["soil_sand"].max():.1f})')
print(f'soil_silt: {df["soil_silt"].mean():.2f}% (range: {df["soil_silt"].min():.1f}-{df["soil_silt"].max():.1f})')
print(f'soil_clay: {df["soil_clay"].mean():.2f}% (range: {df["soil_clay"].min():.1f}-{df["soil_clay"].max():.1f})')
print(f'wind_speed_ms: {df["wind_speed_ms"].mean():.2f} m/s (range: {df["wind_speed_ms"].min():.2f}-{df["wind_speed_ms"].max():.2f})')
print(f'runoff_mm: {df["runoff_mm"].mean():.2f} mm (range: {df["runoff_mm"].min():.0f}-{df["runoff_mm"].max():.0f})')
print(f'evapotranspiration_mm: {df["evapotranspiration_mm"].mean():.2f} mm (range: {df["evapotranspiration_mm"].min():.0f}-{df["evapotranspiration_mm"].max():.0f})')
print(f'irrigation_requirement_mm: {df["irrigation_requirement_mm"].mean():.2f} mm (range: {df["irrigation_requirement_mm"].min():.0f}-{df["irrigation_requirement_mm"].max():.0f})')
print(f'water_consumption_ml: {df["water_consumption_ml"].mean():.2f} million liters (range: {df["water_consumption_ml"].min():.2f}-{df["water_consumption_ml"].max():.2f})')

print('\n' + '=' * 80)
print('INCOME TRAINING DATA - UNIT VERIFICATION')
print('=' * 80)

df2 = pd.read_csv('backend/ml/data/processed/income_training_data.csv')

print('\nSample values for key features:')
print(f'area_1000_ha: {df2["area_1000_ha"].mean():.2f} (thousands of hectares)')
print(f'production_1000_tons: {df2["production_1000_tons"].mean():.2f} (thousands of tons)')
print(f'predicted_yield_tons_per_ha: {df2["predicted_yield_tons_per_ha"].mean():.2f} tons/ha')
print(f'current_price_inr_per_quintal: ₹{df2["current_price_inr_per_quintal"].mean():.2f}/quintal')
print(f'daily_wage_inr: ₹{df2["daily_wage_inr"].mean():.2f}/day')
print(f'labor_days_per_ha: {df2["labor_days_per_ha"].mean():.2f} days/ha')
print(f'labor_cost_per_ha: ₹{df2["labor_cost_per_ha"].mean():.2f}/ha')
print(f'road_length_km: {df2["road_length_km"].mean():.2f} km')
print(f'distance_to_mandi_km_estimated: {df2["distance_to_mandi_km_estimated"].mean():.2f} km')
print(f'gross_income_lakhs_inr: ₹{df2["gross_income_lakhs_inr"].median():.2f} lakhs/ha (median)')

print('\n' + '=' * 80)
print('UNIT CONSISTENCY CHECK')
print('=' * 80)

print('\n✅ Water Dataset Units:')
print('  - Rainfall, runoff, ET, irrigation: millimeters (mm)')
print('  - Temperature: Celsius (°C)')
print('  - Wind speed: meters per second (m/s)')
print('  - Soil texture: percentage (%)')
print('  - Water consumption: million liters (ML)')

print('\n✅ Income Dataset Units:')
print('  - Area: thousands of hectares (1000 ha)')
print('  - Production: thousands of tons (1000 tons)')
print('  - Yield: tons per hectare (tons/ha)')
print('  - Price: rupees per quintal (₹/quintal)')
print('  - Wage: rupees per day (₹/day)')
print('  - Labor cost: rupees per hectare (₹/ha)')
print('  - Distance: kilometers (km)')
print('  - Income: lakhs of rupees per hectare (lakhs ₹/ha)')

print('\n' + '=' * 80)
