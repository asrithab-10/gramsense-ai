"""
Test Constraint Validator Service

Tests the constraint validation logic for scenarios.
"""

import sys
import os
from pathlib import Path

# Add backend to path
backend_path = str(Path(__file__).parent.parent.parent)
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

# Clear any cached imports
if 'app.services.constraint_validator' in sys.modules:
    del sys.modules['app.services.constraint_validator']

from app.services.constraint_validator import (
    ConstraintValidator,
    WATER_BUDGET_BUFFER,
    MAX_GINI_COEFFICIENT,
    MAX_INCOME_DECLINE_PCT,
    MIN_FAIRNESS_RATIO
)


def create_sample_impacts(gini=0.4, marginal_income=1.0, large_income=5.0):
    """Create sample livelihood impacts for testing"""
    marginal_per_ha = marginal_income / 1.0  # 1 ha
    large_per_ha = large_income / 7.0  # 7 ha
    
    return {
        'marginal_farmers': {
            'category_name': 'Marginal Farmers',
            'total_income_lakhs': marginal_income,
            'per_ha_income_lakhs': marginal_per_ha,
            'land_hectares': 1.0
        },
        'landless_laborers': {
            'category_name': 'Landless Laborers',
            'total_income_lakhs': 0.5,
            'per_ha_income_lakhs': 0.0,
            'land_hectares': 0.0
        },
        'large_farmers': {
            'category_name': 'Large Farmers',
            'total_income_lakhs': large_income,
            'per_ha_income_lakhs': large_per_ha,
            'land_hectares': 7.0
        },
        'summary': {
            'gini_coefficient': gini,
            'employment_rate': 0.8,
            'wage_rate_inr': 300
        }
    }


def test_water_budget_constraint():
    """Test water budget constraint validation"""
    print("\n" + "=" * 60)
    print("TEST 1: Water Budget Constraint")
    print("=" * 60)
    
    validator = ConstraintValidator()
    
    test_cases = [
        {
            'name': 'Within budget',
            'consumption': 80,
            'budget': 100,
            'should_pass': True,
            'should_warn': False
        },
        {
            'name': 'Exactly at budget',
            'consumption': 100,
            'budget': 100,
            'should_pass': True,
            'should_warn': False
        },
        {
            'name': 'Slightly over budget (within 10% buffer)',
            'consumption': 105,
            'budget': 100,
            'should_pass': True,
            'should_warn': True
        },
        {
            'name': 'At 10% buffer limit',
            'consumption': 110,
            'budget': 100,
            'should_pass': True,
            'should_warn': True
        },
        {
            'name': 'Exceeds 10% buffer',
            'consumption': 115,
            'budget': 100,
            'should_pass': False,
            'should_warn': False
        }
    ]
    
    all_pass = True
    
    for case in test_cases:
        impacts = create_sample_impacts()
        result = validator.validate_scenario(
            water_consumption_ml=case['consumption'],
            water_budget_ml=case['budget'],
            livelihood_impacts=impacts
        )
        
        passed = (result.is_valid == case['should_pass'] and 
                 (len(result.warnings) > 0) == case['should_warn'])
        
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"\n  {case['name']}: {status}")
        print(f"    Consumption: {case['consumption']} ML, Budget: {case['budget']} ML")
        print(f"    Valid: {result.is_valid}, Warnings: {len(result.warnings)}, Violations: {len(result.violations)}")
        
        if not passed:
            all_pass = False
            if result.violations:
                print(f"    Violations: {[v.message for v in result.violations]}")
    
    return all_pass


def test_gini_coefficient_constraint():
    """Test Gini coefficient constraint validation"""
    print("\n" + "=" * 60)
    print("TEST 2: Gini Coefficient Constraint")
    print("=" * 60)
    
    validator = ConstraintValidator()
    
    test_cases = [
        {'gini': 0.3, 'should_pass': True, 'name': 'Low inequality (0.3)'},
        {'gini': 0.5, 'should_pass': True, 'name': 'At threshold (0.5)'},
        {'gini': 0.6, 'should_pass': False, 'name': 'High inequality (0.6)'},
        {'gini': 0.8, 'should_pass': False, 'name': 'Very high inequality (0.8)'}
    ]
    
    all_pass = True
    
    for case in test_cases:
        impacts = create_sample_impacts(gini=case['gini'])
        result = validator.validate_scenario(
            water_consumption_ml=80,
            water_budget_ml=100,
            livelihood_impacts=impacts
        )
        
        passed = result.is_valid == case['should_pass']
        status = "✅ PASS" if passed else "❌ FAIL"
        
        print(f"\n  {case['name']}: {status}")
        print(f"    Gini: {case['gini']}, Valid: {result.is_valid}")
        
        if not passed:
            all_pass = False
    
    return all_pass


def test_income_threshold_constraint():
    """Test income threshold constraint validation"""
    print("\n" + "=" * 60)
    print("TEST 3: Income Threshold Constraint")
    print("=" * 60)
    
    validator = ConstraintValidator()
    
    # Baseline impacts
    baseline = create_sample_impacts(marginal_income=1.0, large_income=5.0)
    
    test_cases = [
        {
            'name': 'No income change',
            'marginal_income': 1.0,
            'large_income': 5.0,
            'should_pass': True
        },
        {
            'name': 'Income increase',
            'marginal_income': 1.2,
            'large_income': 5.5,
            'should_pass': True
        },
        {
            'name': 'Small income decline (10%)',
            'marginal_income': 0.9,
            'large_income': 4.5,
            'should_pass': True
        },
        {
            'name': 'At threshold (29.9% decline)',
            'marginal_income': 0.701,
            'large_income': 3.505,
            'should_pass': True
        },
        {
            'name': 'Exceeds threshold (40% decline)',
            'marginal_income': 0.6,
            'large_income': 3.0,
            'should_pass': False
        }
    ]
    
    all_pass = True
    
    for case in test_cases:
        impacts = create_sample_impacts(
            marginal_income=case['marginal_income'],
            large_income=case['large_income']
        )
        
        result = validator.validate_scenario(
            water_consumption_ml=80,
            water_budget_ml=100,
            livelihood_impacts=impacts,
            baseline_impacts=baseline
        )
        
        passed = result.is_valid == case['should_pass']
        status = "✅ PASS" if passed else "❌ FAIL"
        
        marginal_change = ((case['marginal_income'] - 1.0) / 1.0) * 100
        
        print(f"\n  {case['name']}: {status}")
        print(f"    Marginal income change: {marginal_change:+.1f}%")
        print(f"    Valid: {result.is_valid}, Violations: {len(result.violations)}")
        
        if not passed:
            all_pass = False
    
    return all_pass


def test_fairness_ratio_constraint():
    """Test fairness ratio constraint validation"""
    print("\n" + "=" * 60)
    print("TEST 4: Fairness Ratio Constraint")
    print("=" * 60)
    
    validator = ConstraintValidator()
    
    test_cases = [
        {
            'name': 'Equal per-ha income',
            'marginal_income': 1.0,  # 1.0 lakhs / 1 ha = 1.0 per ha
            'large_income': 7.0,     # 7.0 lakhs / 7 ha = 1.0 per ha
            'should_pass': True
        },
        {
            'name': 'At 80% threshold',
            'marginal_income': 0.8,  # 0.8 per ha
            'large_income': 7.0,     # 1.0 per ha
            'should_pass': True
        },
        {
            'name': 'Below 80% threshold (70%)',
            'marginal_income': 0.7,  # 0.7 per ha
            'large_income': 7.0,     # 1.0 per ha
            'should_pass': False
        },
        {
            'name': 'Marginal farmers earn more',
            'marginal_income': 1.5,  # 1.5 per ha
            'large_income': 7.0,     # 1.0 per ha
            'should_pass': True
        }
    ]
    
    all_pass = True
    
    for case in test_cases:
        impacts = create_sample_impacts(
            marginal_income=case['marginal_income'],
            large_income=case['large_income']
        )
        
        result = validator.validate_scenario(
            water_consumption_ml=80,
            water_budget_ml=100,
            livelihood_impacts=impacts
        )
        
        passed = result.is_valid == case['should_pass']
        status = "✅ PASS" if passed else "❌ FAIL"
        
        marginal_per_ha = case['marginal_income'] / 1.0
        large_per_ha = case['large_income'] / 7.0
        ratio = marginal_per_ha / large_per_ha if large_per_ha > 0 else 0
        
        print(f"\n  {case['name']}: {status}")
        print(f"    Marginal per-ha: ₹{marginal_per_ha:.2f}L, Large per-ha: ₹{large_per_ha:.2f}L")
        print(f"    Ratio: {ratio:.1%}, Valid: {result.is_valid}")
        
        if not passed:
            all_pass = False
    
    return all_pass


def test_combined_constraints():
    """Test multiple constraints together"""
    print("\n" + "=" * 60)
    print("TEST 5: Combined Constraints")
    print("=" * 60)
    
    validator = ConstraintValidator()
    baseline = create_sample_impacts(marginal_income=1.0, large_income=5.0)
    
    # Scenario that passes all constraints
    print("\n  Scenario 1: All constraints pass")
    impacts_pass = create_sample_impacts(
        gini=0.4,
        marginal_income=1.1,
        large_income=5.2
    )
    
    result = validator.validate_scenario(
        water_consumption_ml=90,
        water_budget_ml=100,
        livelihood_impacts=impacts_pass,
        baseline_impacts=baseline
    )
    
    print(f"    Valid: {result.is_valid}")
    print(f"    Violations: {len(result.violations)}")
    print(f"    Warnings: {len(result.warnings)}")
    print(f"    Summary: {result.summary}")
    
    pass1 = result.is_valid
    
    # Scenario that fails multiple constraints
    print("\n  Scenario 2: Multiple constraint failures")
    impacts_fail = create_sample_impacts(
        gini=0.7,  # Fails Gini
        marginal_income=0.5,  # Fails income threshold (50% decline)
        large_income=7.0  # Fails fairness ratio
    )
    
    result = validator.validate_scenario(
        water_consumption_ml=120,  # Fails water budget
        water_budget_ml=100,
        livelihood_impacts=impacts_fail,
        baseline_impacts=baseline
    )
    
    print(f"    Valid: {result.is_valid}")
    print(f"    Violations: {len(result.violations)}")
    print(f"    Violation types:")
    for v in result.violations:
        print(f"      - {v.constraint_name}: {v.message}")
    
    pass2 = not result.is_valid and len(result.violations) >= 3
    
    # Test summary text generation
    print("\n  Scenario 3: Validation summary text")
    summary_text = validator.get_validation_summary_text(result)
    print(f"    Summary:\n{summary_text}")
    
    pass3 = len(summary_text) > 0
    
    return pass1 and pass2 and pass3


def main():
    """Run all tests"""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 10 + "Constraint Validator - Test Suite" + " " * 15 + "║")
    print("╚" + "=" * 58 + "╝")
    
    results = []
    
    # Run all tests
    results.append(("Water Budget Constraint", test_water_budget_constraint()))
    results.append(("Gini Coefficient Constraint", test_gini_coefficient_constraint()))
    results.append(("Income Threshold Constraint", test_income_threshold_constraint()))
    results.append(("Fairness Ratio Constraint", test_fairness_ratio_constraint()))
    results.append(("Combined Constraints", test_combined_constraints()))
    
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
        print("\n✅ Constraint validator is working correctly!")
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
