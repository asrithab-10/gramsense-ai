"""
Test Multi-Objective Optimizer Service

Tests the NSGA-II optimizer for crop allocation optimization.
"""

import sys
import os
from pathlib import Path

# Add backend to path
backend_path = str(Path(__file__).parent.parent.parent)
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

from app.services.multi_objective_optimizer import (
    NSGAIIOptimizer,
    Individual,
    CropAllocation
)


def create_simple_evaluation_function():
    """Create a simple evaluation function for testing"""
    def evaluate(allocations):
        """
        Simple evaluation function:
        - Income: sum of areas (simulating different crop values)
        - Water sustainability: 1 - (total_area / 100)
        - Equity: 0.7 (constant for simplicity)
        - Violations: 0 if total area <= 100, else 1
        """
        total_area = sum(alloc.area_hectares for alloc in allocations)
        
        # Income: weighted by crop type
        crop_values = {'rice': 1.0, 'wheat': 0.8, 'sugarcane': 1.5, 'cotton': 1.2, 'maize': 0.9}
        income = sum(alloc.area_hectares * crop_values.get(alloc.crop_type, 1.0) for alloc in allocations)
        
        # Water sustainability: prefer less water-intensive crops
        water_usage = {'rice': 1.2, 'wheat': 0.6, 'sugarcane': 1.5, 'cotton': 0.8, 'maize': 0.7}
        total_water = sum(alloc.area_hectares * water_usage.get(alloc.crop_type, 1.0) for alloc in allocations)
        water_sustainability = max(0, 1 - total_water / 100)
        
        # Equity: constant for simplicity
        equity = 0.7
        
        # Violations: check if total area matches village area
        violations = 1 if abs(total_area - 100) > 1.0 else 0
        
        return income, water_sustainability, equity, violations
    
    return evaluate


def test_initialization():
    """Test optimizer initialization"""
    print("\n" + "=" * 60)
    print("TEST 1: Optimizer Initialization")
    print("=" * 60)
    
    optimizer = NSGAIIOptimizer(
        village_area=100,
        available_crops=['rice', 'wheat', 'maize'],
        population_size=20,
        generations=10,
        random_seed=42
    )
    
    print(f"\n  Village area: {optimizer.village_area} ha")
    print(f"  Available crops: {optimizer.available_crops}")
    print(f"  Population size: {optimizer.population_size}")
    print(f"  Generations: {optimizer.generations}")
    print(f"  Crossover rate: {optimizer.crossover_rate}")
    print(f"  Mutation rate: {optimizer.mutation_rate}")
    
    print("\n  ✅ Optimizer initialized successfully")
    
    return True


def test_population_initialization():
    """Test population initialization"""
    print("\n" + "=" * 60)
    print("TEST 2: Population Initialization")
    print("=" * 60)
    
    optimizer = NSGAIIOptimizer(
        village_area=100,
        available_crops=['rice', 'wheat', 'maize', 'cotton'],
        population_size=10,
        generations=5,
        random_seed=42
    )
    
    population = optimizer._initialize_population()
    
    print(f"\n  Population size: {len(population)}")
    print(f"  Sample individual allocations:")
    
    for i, individual in enumerate(population[:3]):
        total_area = sum(alloc.area_hectares for alloc in individual.allocations)
        crops = [alloc.crop_type for alloc in individual.allocations]
        print(f"    Individual {i+1}: {crops}, Total area: {total_area:.2f} ha")
    
    # Validation checks
    all_valid = True
    for individual in population:
        total_area = sum(alloc.area_hectares for alloc in individual.allocations)
        if abs(total_area - 100) > 0.1:
            print(f"  ❌ Invalid total area: {total_area:.2f}")
            all_valid = False
    
    if all_valid:
        print("\n  ✅ All individuals have valid total area")
    
    return all_valid


def test_domination():
    """Test domination comparison"""
    print("\n" + "=" * 60)
    print("TEST 3: Domination Comparison")
    print("=" * 60)
    
    optimizer = NSGAIIOptimizer(
        village_area=100,
        available_crops=['rice', 'wheat'],
        population_size=10,
        generations=5
    )
    
    # Create test individuals
    ind1 = Individual(allocations=[], objectives=(100, 0.8, 0.7), constraint_violations=0)
    ind2 = Individual(allocations=[], objectives=(90, 0.7, 0.6), constraint_violations=0)
    ind3 = Individual(allocations=[], objectives=(110, 0.6, 0.8), constraint_violations=0)
    ind4 = Individual(allocations=[], objectives=(100, 0.8, 0.7), constraint_violations=1)
    
    test_cases = [
        (ind1, ind2, True, "ind1 dominates ind2 (better in all objectives)"),
        (ind2, ind1, False, "ind2 does not dominate ind1"),
        (ind1, ind3, False, "ind1 does not dominate ind3 (trade-offs)"),
        (ind1, ind4, True, "ind1 dominates ind4 (fewer violations)"),
        (ind4, ind1, False, "ind4 does not dominate ind1 (more violations)")
    ]
    
    all_pass = True
    
    for p, q, expected, description in test_cases:
        result = optimizer._dominates(p, q)
        status = "✅ PASS" if result == expected else "❌ FAIL"
        print(f"\n  {description}: {status}")
        print(f"    p: objectives={p.objectives}, violations={p.constraint_violations}")
        print(f"    q: objectives={q.objectives}, violations={q.constraint_violations}")
        print(f"    Dominates: {result} (expected: {expected})")
        
        if result != expected:
            all_pass = False
    
    return all_pass


def test_non_dominated_sorting():
    """Test non-dominated sorting"""
    print("\n" + "=" * 60)
    print("TEST 4: Non-Dominated Sorting")
    print("=" * 60)
    
    optimizer = NSGAIIOptimizer(
        village_area=100,
        available_crops=['rice', 'wheat'],
        population_size=10,
        generations=5
    )
    
    # Create test population with known Pareto fronts
    population = [
        Individual(allocations=[], objectives=(100, 0.9, 0.8), constraint_violations=0),  # Front 0
        Individual(allocations=[], objectives=(110, 0.8, 0.7), constraint_violations=0),  # Front 0
        Individual(allocations=[], objectives=(90, 0.95, 0.85), constraint_violations=0),  # Front 0
        Individual(allocations=[], objectives=(80, 0.7, 0.6), constraint_violations=0),   # Front 1
        Individual(allocations=[], objectives=(70, 0.6, 0.5), constraint_violations=0),   # Front 2
        Individual(allocations=[], objectives=(100, 0.9, 0.8), constraint_violations=1),  # Front 3 (violations)
    ]
    
    fronts = optimizer._fast_non_dominated_sort(population)
    
    print(f"\n  Number of fronts: {len(fronts)}")
    for i, front in enumerate(fronts):
        print(f"  Front {i}: {len(front)} individuals")
        for ind in front:
            print(f"    - objectives={ind.objectives}, violations={ind.constraint_violations}, rank={ind.rank}")
    
    # Validation
    front0_has_no_violations = all(ind.constraint_violations == 0 for ind in fronts[0])
    front0_size_reasonable = len(fronts[0]) >= 2
    
    if front0_has_no_violations and front0_size_reasonable:
        print("\n  ✅ Non-dominated sorting works correctly")
        return True
    else:
        print("\n  ❌ Non-dominated sorting has issues")
        return False


def test_optimization():
    """Test full optimization run"""
    print("\n" + "=" * 60)
    print("TEST 5: Full Optimization Run")
    print("=" * 60)
    
    optimizer = NSGAIIOptimizer(
        village_area=100,
        available_crops=['rice', 'wheat', 'maize', 'cotton'],
        population_size=20,
        generations=10,
        random_seed=42
    )
    
    evaluation_function = create_simple_evaluation_function()
    
    print("\n  Running optimization...")
    pareto_front = optimizer.optimize(evaluation_function)
    
    print(f"\n  Optimization complete!")
    print(f"  Pareto front size: {len(pareto_front)}")
    
    print(f"\n  Top 5 solutions:")
    for i, individual in enumerate(pareto_front[:5]):
        crops = [f"{alloc.crop_type}({alloc.area_hectares:.1f}ha)" for alloc in individual.allocations]
        print(f"    {i+1}. {', '.join(crops)}")
        print(f"       Objectives: income={individual.objectives[0]:.2f}, "
              f"water_sust={individual.objectives[1]:.2f}, equity={individual.objectives[2]:.2f}")
        print(f"       Violations: {individual.constraint_violations}")
    
    # Validation
    has_solutions = len(pareto_front) > 0
    all_feasible = all(ind.constraint_violations == 0 for ind in pareto_front)
    diverse_solutions = len(pareto_front) >= 3
    
    print(f"\n  Validation:")
    print(f"    Has solutions: {'✅' if has_solutions else '❌'}")
    print(f"    All feasible: {'✅' if all_feasible else '❌'}")
    print(f"    Diverse solutions: {'✅' if diverse_solutions else '❌'}")
    
    return has_solutions and all_feasible and diverse_solutions


def test_mutation():
    """Test mutation operator"""
    print("\n" + "=" * 60)
    print("TEST 6: Mutation Operator")
    print("=" * 60)
    
    optimizer = NSGAIIOptimizer(
        village_area=100,
        available_crops=['rice', 'wheat', 'maize', 'cotton'],
        population_size=10,
        generations=5,
        random_seed=42
    )
    
    # Create test individual
    original = Individual(allocations=[
        CropAllocation(crop_type='rice', area_hectares=50),
        CropAllocation(crop_type='wheat', area_hectares=50)
    ])
    
    print(f"\n  Original allocation:")
    for alloc in original.allocations:
        print(f"    {alloc.crop_type}: {alloc.area_hectares:.2f} ha")
    
    # Test multiple mutations
    mutations_successful = 0
    for i in range(5):
        mutated = Individual(allocations=[
            CropAllocation(crop_type=alloc.crop_type, area_hectares=alloc.area_hectares)
            for alloc in original.allocations
        ])
        
        optimizer._mutate(mutated)
        
        # Check if mutation changed the individual
        changed = (len(mutated.allocations) != len(original.allocations) or
                  any(abs(m.area_hectares - o.area_hectares) > 0.1 
                      for m, o in zip(mutated.allocations, original.allocations)))
        
        if changed:
            mutations_successful += 1
    
    print(f"\n  Mutations successful: {mutations_successful}/5")
    print(f"  ✅ Mutation operator works" if mutations_successful >= 3 else "❌ Mutation operator may have issues")
    
    return mutations_successful >= 3


def main():
    """Run all tests"""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 8 + "Multi-Objective Optimizer - Test Suite" + " " * 11 + "║")
    print("╚" + "=" * 58 + "╝")
    
    results = []
    
    # Run all tests
    results.append(("Optimizer Initialization", test_initialization()))
    results.append(("Population Initialization", test_population_initialization()))
    results.append(("Domination Comparison", test_domination()))
    results.append(("Non-Dominated Sorting", test_non_dominated_sorting()))
    results.append(("Mutation Operator", test_mutation()))
    results.append(("Full Optimization Run", test_optimization()))
    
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
        print("\n✅ Multi-objective optimizer is working correctly!")
    else:
        print(f"⚠️  SOME TESTS FAILED ({passed}/{total} passed)")
        print("\nPlease fix the failing tests before proceeding.")
    
    print("=" * 60)
    print()
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
