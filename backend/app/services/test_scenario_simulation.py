"""
Test Scenario Simulation Service with Real-Time Data Integration

This script tests the complete scenario simulation workflow with:
- Real-time weather data from Open-Meteo API
- Real-time price data from data.gov.in API
- Trained ML models (yield, water, income predictors)
"""
import asyncio
import sys
import os

# Add backend directory to path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, backend_dir)

from app.services.scenario_simulation_service import get_simulation_service

async def test_scenario_simulation():
    """Test scenario simulation with real data"""
    
    print("=" * 80)
    print("TESTING SCENARIO SIMULATION WITH REAL-TIME DATA")
    print("=" * 80)
    
    # Initialize service in LOCAL mode (uses real ML models + real-time data)
    service = get_simulation_service(mode="LOCAL")
    
    # Test village data (Guntur district, Andhra Pradesh)
    village_data = {
        "id": "test_village_001",
        "district": "Guntur",
        "state": "Andhra Pradesh",
        "total_area_hectares": 500,
        "cultivated_area_hectares": 400,
        "current_groundwater_depth_m": 12.0,
        "soil_ph": 7.2,
        "soil_organic_carbon": 0.6,
        "soil_nitrogen": 280.0,
        "soil_phosphorus": 30.0,
        "soil_potassium": 180.0,
        "total_markets": 15,
        "distance_to_mandi_km": 3.5,
        "male_wage_rs_day": 350.0,
        "female_wage_rs_day": 250.0
    }
    
    # Test crop allocations
    crop_allocations = [
        {
            "crop_id": "rice_001",
            "crop_name": "RICE",
            "area_hectares": 150
        },
        {
            "crop_id": "cotton_001",
            "crop_name": "COTTON",
            "area_hectares": 100
        },
        {
            "crop_id": "maize_001",
            "crop_name": "MAIZE",
            "area_hectares": 80
        }
    ]
    
    # Run simulation for Kharif 2024
    print("\n" + "=" * 80)
    print("RUNNING SIMULATION: Kharif 2024")
    print("=" * 80)
    print(f"Village: {village_data['district']}, {village_data['state']}")
    print(f"Crops: {', '.join([c['crop_name'] for c in crop_allocations])}")
    print(f"Total Area: {sum([c['area_hectares'] for c in crop_allocations])} ha")
    
    try:
        result = await service.simulate_scenario(
            village_data=village_data,
            crop_allocations=crop_allocations,
            season="kharif",
            year=2024
        )
        
        print("\n" + "=" * 80)
        print("SIMULATION RESULTS")
        print("=" * 80)
        
        # Crop predictions
        print("\nCROP PREDICTIONS:")
        print("-" * 80)
        for cp in result.crop_predictions:
            print(f"\n{cp.crop_name} ({cp.area_hectares} ha):")
            print(f"  Yield:  {cp.predicted_yield_tons:.2f} tons ({cp.predicted_yield_tons/cp.area_hectares:.2f} t/ha)")
            print(f"  Water:  {cp.predicted_water_ml:.2f} ML ({cp.predicted_water_ml/cp.area_hectares:.2f} ML/ha)")
            print(f"  Income: ₹{cp.predicted_income_lakhs:.2f} lakhs (₹{cp.predicted_income_lakhs/cp.area_hectares:.4f} L/ha)")
            print(f"  Labor:  {cp.labor_person_days:.0f} person-days")
            print(f"  Confidence: Yield={cp.confidence_yield:.1f}%, Water={cp.confidence_water:.1f}%, Income={cp.confidence_income:.1f}%")
        
        # Aggregate results
        print("\n" + "=" * 80)
        print("AGGREGATE RESULTS")
        print("=" * 80)
        print(f"Total Village Income: ₹{result.projected_village_income_lakhs:.2f} lakhs")
        print(f"Total Water Consumption: {result.total_water_consumption_ml:.2f} ML")
        print(f"Water Budget: {result.water_budget_ml:.2f} ML")
        print(f"Water Sustainability Score: {result.water_sustainability_score:.2%}")
        print(f"Water Warning: {result.is_water_warning}")
        if result.water_warning_message:
            print(f"  {result.water_warning_message}")
        
        # Livelihood impacts
        print("\n" + "=" * 80)
        print("LIVELIHOOD IMPACTS")
        print("=" * 80)
        for category, change_pct in result.livelihood_impacts.items():
            sign = "+" if change_pct >= 0 else ""
            print(f"{category}: {sign}{change_pct:.2f}%")
        print(f"Gini Coefficient: {result.gini_coefficient:.3f}")
        
        # Constraint validation
        print("\n" + "=" * 80)
        print("CONSTRAINT VALIDATION")
        print("=" * 80)
        print(f"Valid: {result.is_valid}")
        if result.constraint_violations:
            print(f"\nViolations ({len(result.constraint_violations)}):")
            for v in result.constraint_violations:
                print(f"  ❌ {v}")
        if result.constraint_warnings:
            print(f"\nWarnings ({len(result.constraint_warnings)}):")
            for w in result.constraint_warnings:
                print(f"  ⚠️  {w}")
        if not result.constraint_violations and not result.constraint_warnings:
            print("  ✅ No violations or warnings")
        
        # Explanation
        print("\n" + "=" * 80)
        print("EXPLANATION")
        print("=" * 80)
        print(result.explanation_text)
        
        print("\nTop Factors:")
        for factor in result.top_factors:
            print(f"  {factor['factor']}: {factor['importance']}% ({factor['direction']})")
        
        # Data sources
        print("\n" + "=" * 80)
        print("DATA SOURCES")
        print("=" * 80)
        for source in result.data_sources:
            print(f"  • {source['name']}: {source['status']}")
            if 'coverage' in source:
                print(f"    Coverage: {source['coverage']}")
        
        # Model versions
        print("\n" + "=" * 80)
        print("MODEL VERSIONS")
        print("=" * 80)
        for model, version in result.model_versions.items():
            print(f"  • {model}: {version}")
        
        print("\n" + "=" * 80)
        print("✅ TEST COMPLETED SUCCESSFULLY")
        print("=" * 80)
        
    except Exception as e:
        print("\n" + "=" * 80)
        print("❌ TEST FAILED")
        print("=" * 80)
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

if __name__ == "__main__":
    success = asyncio.run(test_scenario_simulation())
    sys.exit(0 if success else 1)
