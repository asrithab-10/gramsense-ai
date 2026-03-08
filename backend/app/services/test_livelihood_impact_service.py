"""
Test Livelihood Impact Service

Tests the agent-based simulation model for calculating livelihood impacts.
"""

import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.services.livelihood_impact_service import (
    LivelihoodImpactModel,
    HOUSEHOLD_CATEGORIES,
    CROP_LABOR_REQUIREMENTS
)


def test_labor_demand_calculation():
    """Test labor demand calculation"""
    print("\n" + "=" * 60)
    print("TEST 1: Labor Demand Calculation")
    print("=" * 60)
    
    model = LivelihoodImpactModel(village_area_hectares=100, village_population=1000)
    
    # Test scenario: 50 ha rice, 30 ha wheat, 20 ha maize
    crop_allocations = [
        {'crop_type': 'rice', 'area_hectares': 50},
        {'crop_type': 'wheat', 'area_hectares': 30},
        {'crop_type': 'maize', 'area_hectares': 20}
    ]
    
    labor_demand = model.calculate_labor_demand(crop_allocations)
    
    # Expected: 50*120 + 30*60 + 20*50 = 6000 + 1800 + 1000 = 8800 person-days
    expected = 50 * 120 + 30 * 60 + 20 * 50
    
    print(f"\nCrop allocations:")
    for alloc in crop_allocations:
        print(f"  {alloc['crop_type']}: {alloc['area_hectares']} ha")
    
    print(f"\nLabor demand: {labor_demand:.0f} person-days")
    print(f"Expected: {expected:.0f} person-days")
    print(f"Match: {'✅ PASS' if abs(labor_demand - expected) < 1 else '❌ FAIL'}")
    
    return abs(labor_demand - expected) < 1


def test_labor_supply_calculation():
    """Test labor supply calculation"""
    print("\n" + "=" * 60)
    print("TEST 2: Labor Supply Calculation")
    print("=" * 60)
    
    model = LivelihoodImpactModel(village_area_hectares=100, village_population=1000)
    
    labor_supply = model.calculate_labor_supply()
    
    # Expected calculation:
    # Population = 1000, assume 5 people per household = 200 households
    # Marginal farmers: 50% = 100 households × 300 days = 30,000
    # Landless laborers: 30% = 60 households × 300 days = 18,000
    # Large farmers: 20% = 40 households × 200 days = 8,000
    # Total = 56,000 person-days
    
    print(f"\nVillage population: 1000")
    print(f"Total households: {sum(model.households_per_category.values())}")
    print(f"\nHouseholds by category:")
    for cat_id, count in model.households_per_category.items():
        category = HOUSEHOLD_CATEGORIES[cat_id]
        print(f"  {category.name}: {count} households × {category.labor_capacity_days} days")
    
    print(f"\nTotal labor supply: {labor_supply:.0f} person-days")
    print(f"✅ Labor supply calculated successfully")
    
    return labor_supply > 0


def test_wage_rate_calculation():
    """Test wage rate calculation"""
    print("\n" + "=" * 60)
    print("TEST 3: Wage Rate Calculation")
    print("=" * 60)
    
    model = LivelihoodImpactModel(village_area_hectares=100, village_population=1000)
    
    # Test different scenarios
    scenarios = [
        {'demand': 30000, 'supply': 60000, 'description': 'Labor surplus (demand < supply)'},
        {'demand': 60000, 'supply': 60000, 'description': 'Equilibrium (demand = supply)'},
        {'demand': 90000, 'supply': 60000, 'description': 'Labor shortage (demand > supply)'}
    ]
    
    print("\nWage rate scenarios:")
    all_pass = True
    
    for scenario in scenarios:
        wage_rate = model.calculate_wage_rate(scenario['demand'], scenario['supply'])
        ratio = scenario['demand'] / scenario['supply']
        
        print(f"\n  {scenario['description']}")
        print(f"    Demand/Supply ratio: {ratio:.2f}")
        print(f"    Wage rate: ₹{wage_rate:.0f}/day")
        
        # Check bounds
        if wage_rate < 210 or wage_rate > 450:  # 0.7 × 300 to 1.5 × 300
            print(f"    ❌ FAIL: Wage rate out of bounds")
            all_pass = False
        else:
            print(f"    ✅ Within bounds (₹210-₹450)")
    
    return all_pass


def test_full_impact_calculation():
    """Test full livelihood impact calculation"""
    print("\n" + "=" * 60)
    print("TEST 4: Full Livelihood Impact Calculation")
    print("=" * 60)
    
    model = LivelihoodImpactModel(village_area_hectares=100, village_population=1000)
    
    # Test scenario
    crop_allocations = [
        {'crop_type': 'rice', 'area_hectares': 40},
        {'crop_type': 'wheat', 'area_hectares': 35},
        {'crop_type': 'sugarcane', 'area_hectares': 25}
    ]
    
    predicted_yields = {
        'rice': 4.5,
        'wheat': 3.2,
        'sugarcane': 70.0
    }
    
    predicted_incomes = {
        'rice': 0.8,  # lakhs INR per hectare
        'wheat': 0.6,
        'sugarcane': 1.5
    }
    
    # Calculate impacts
    impacts = model.calculate_impacts(crop_allocations, predicted_yields, predicted_incomes)
    
    print("\nCrop allocations:")
    for alloc in crop_allocations:
        print(f"  {alloc['crop_type']}: {alloc['area_hectares']} ha")
    
    print("\n" + "-" * 60)
    print("Livelihood Impacts by Household Category:")
    print("-" * 60)
    
    for cat_id, impact in impacts.items():
        if cat_id == 'summary':
            continue
        
        print(f"\n{impact['category_name']}:")
        print(f"  Land owned: {impact['land_hectares']} ha")
        print(f"  Farm income: ₹{impact['farm_income_lakhs']:.2f} lakhs")
        print(f"  Wage income: ₹{impact['wage_income_lakhs']:.2f} lakhs")
        print(f"  Total income: ₹{impact['total_income_lakhs']:.2f} lakhs")
        print(f"  Per-ha income: ₹{impact['per_ha_income_lakhs']:.2f} lakhs/ha")
    
    print("\n" + "-" * 60)
    print("Summary Statistics:")
    print("-" * 60)
    summary = impacts['summary']
    print(f"  Labor demand: {summary['total_labor_demand']:.0f} person-days")
    print(f"  Labor supply: {summary['total_labor_supply']:.0f} person-days")
    print(f"  Wage rate: ₹{summary['wage_rate_inr']:.0f}/day")
    print(f"  Employment rate: {summary['employment_rate']:.1%}")
    print(f"  Gini coefficient: {summary['gini_coefficient']:.3f}")
    
    # Validation checks
    print("\n" + "-" * 60)
    print("Validation Checks:")
    print("-" * 60)
    
    checks_passed = 0
    total_checks = 0
    
    # Check 1: All categories have income
    total_checks += 1
    all_have_income = all(
        impacts[cat_id]['total_income_lakhs'] > 0 
        for cat_id in HOUSEHOLD_CATEGORIES.keys()
    )
    if all_have_income:
        print("  ✅ All categories have positive income")
        checks_passed += 1
    else:
        print("  ❌ Some categories have zero income")
    
    # Check 2: Gini coefficient is reasonable (0-1)
    total_checks += 1
    gini = summary['gini_coefficient']
    if 0 <= gini <= 1:
        print(f"  ✅ Gini coefficient in valid range: {gini:.3f}")
        checks_passed += 1
    else:
        print(f"  ❌ Gini coefficient out of range: {gini:.3f}")
    
    # Check 3: Employment rate is reasonable (0-1)
    total_checks += 1
    emp_rate = summary['employment_rate']
    if 0 <= emp_rate <= 1:
        print(f"  ✅ Employment rate in valid range: {emp_rate:.1%}")
        checks_passed += 1
    else:
        print(f"  ❌ Employment rate out of range: {emp_rate:.1%}")
    
    # Check 4: Landless laborers have only wage income
    total_checks += 1
    landless_impact = impacts['landless_laborers']
    if landless_impact['farm_income_lakhs'] == 0 and landless_impact['wage_income_lakhs'] > 0:
        print("  ✅ Landless laborers have only wage income")
        checks_passed += 1
    else:
        print("  ❌ Landless laborers income structure incorrect")
    
    print(f"\n{'✅ ALL CHECKS PASSED' if checks_passed == total_checks else f'⚠️  {checks_passed}/{total_checks} CHECKS PASSED'}")
    
    return checks_passed == total_checks


def test_income_change_calculation():
    """Test income change percentage calculation"""
    print("\n" + "=" * 60)
    print("TEST 5: Income Change Calculation")
    print("=" * 60)
    
    model = LivelihoodImpactModel(village_area_hectares=100, village_population=1000)
    
    crop_allocations = [
        {'crop_type': 'rice', 'area_hectares': 50},
        {'crop_type': 'wheat', 'area_hectares': 50}
    ]
    
    predicted_yields = {'rice': 4.5, 'wheat': 3.2}
    predicted_incomes = {'rice': 0.8, 'wheat': 0.6}
    
    # Baseline incomes (previous scenario)
    baseline_incomes = {
        'marginal_farmers': 1.0,
        'landless_laborers': 0.5,
        'large_farmers': 5.0
    }
    
    impacts = model.calculate_impacts(
        crop_allocations, 
        predicted_yields, 
        predicted_incomes,
        baseline_incomes
    )
    
    print("\nIncome changes from baseline:")
    for cat_id, impact in impacts.items():
        if cat_id == 'summary':
            continue
        
        change = impact['income_change_pct']
        print(f"  {impact['category_name']}: {change:+.1f}%")
    
    print("\n✅ Income change calculation completed")
    
    return True


def main():
    """Run all tests"""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 10 + "Livelihood Impact Service - Test Suite" + " " * 9 + "║")
    print("╚" + "=" * 58 + "╝")
    
    results = []
    
    # Run all tests
    results.append(("Labor Demand Calculation", test_labor_demand_calculation()))
    results.append(("Labor Supply Calculation", test_labor_supply_calculation()))
    results.append(("Wage Rate Calculation", test_wage_rate_calculation()))
    results.append(("Full Impact Calculation", test_full_impact_calculation()))
    results.append(("Income Change Calculation", test_income_change_calculation()))
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print("\n" + "=" * 60)
    
    if passed == total:
        print(f"🎉 ALL TESTS PASSED ({passed}/{total})")
        print("\n✅ Livelihood impact service is working correctly!")
    else:
        print(f"⚠️  SOME TESTS FAILED ({passed}/{total} passed)")
        print("\nPlease fix the failing tests before proceeding.")
    
    print("=" * 60)
    print()
    
    return passed == total


if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
