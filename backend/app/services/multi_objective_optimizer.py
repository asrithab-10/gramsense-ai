"""
Multi-Objective Optimizer Service (NSGA-II)

Implements NSGA-II (Non-dominated Sorting Genetic Algorithm II) for optimizing
crop allocations across multiple objectives:
1. Maximize total village income
2. Maximize water sustainability (minimize water usage)
3. Maximize equity (minimize Gini coefficient)

The optimizer finds a Pareto front of optimal solutions that balance these objectives.

Requirements: 8.1, 8.2, 8.3
"""

import logging
import random
import numpy as np
from typing import List, Dict, Any, Tuple, Optional, Callable
from dataclasses import dataclass
from copy import deepcopy

logger = logging.getLogger(__name__)


@dataclass
class CropAllocation:
    """Represents a crop allocation"""
    crop_type: str
    area_hectares: float


@dataclass
class Individual:
    """Represents an individual solution in the population"""
    allocations: List[CropAllocation]
    objectives: Optional[Tuple[float, float, float]] = None  # (income, water_sustainability, equity)
    rank: Optional[int] = None
    crowding_distance: float = 0.0
    constraint_violations: int = 0
    
    def __repr__(self):
        return f"Individual(rank={self.rank}, objectives={self.objectives}, violations={self.constraint_violations})"


class NSGAIIOptimizer:
    """
    NSGA-II Multi-Objective Optimizer
    
    Optimizes crop allocations to maximize:
    - Total village income
    - Water sustainability (1 - water_usage_ratio)
    - Equity (1 - Gini coefficient)
    """
    
    def __init__(
        self,
        village_area: float,
        available_crops: List[str],
        population_size: int = 100,
        generations: int = 50,
        crossover_rate: float = 0.8,
        mutation_rate: float = 0.1,
        random_seed: Optional[int] = None
    ):
        """
        Initialize NSGA-II optimizer
        
        Args:
            village_area: Total cultivated area in hectares
            available_crops: List of crop types available
            population_size: Size of population (must be even)
            generations: Number of generations to evolve
            crossover_rate: Probability of crossover
            mutation_rate: Probability of mutation
            random_seed: Random seed for reproducibility
        """
        self.village_area = village_area
        self.available_crops = available_crops
        self.population_size = population_size if population_size % 2 == 0 else population_size + 1
        self.generations = generations
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
        
        if random_seed is not None:
            random.seed(random_seed)
            np.random.seed(random_seed)
        
        logger.info(
            f"Initialized NSGA-II optimizer: {self.population_size} individuals, "
            f"{self.generations} generations, {len(available_crops)} crops"
        )
    
    def optimize(
        self,
        evaluation_function: Callable[[List[CropAllocation]], Tuple[float, float, float, int]]
    ) -> List[Individual]:
        """
        Run NSGA-II optimization
        
        Args:
            evaluation_function: Function that evaluates allocations and returns
                                (income, water_sustainability, equity, constraint_violations)
        
        Returns:
            List of Pareto-optimal individuals
        """
        logger.info("Starting NSGA-II optimization...")
        
        # Initialize population
        population = self._initialize_population()
        
        # Evaluate initial population
        self._evaluate_population(population, evaluation_function)
        
        # Evolution loop
        for generation in range(self.generations):
            # Create offspring through selection, crossover, and mutation
            offspring = self._create_offspring(population)
            
            # Evaluate offspring
            self._evaluate_population(offspring, evaluation_function)
            
            # Combine parent and offspring populations
            combined = population + offspring
            
            # Non-dominated sorting and crowding distance
            fronts = self._fast_non_dominated_sort(combined)
            self._calculate_crowding_distance(fronts)
            
            # Select next generation
            population = self._select_next_generation(fronts)
            
            # Log progress
            if (generation + 1) % 10 == 0 or generation == 0:
                best = fronts[0][0] if fronts and fronts[0] else None
                if best:
                    logger.info(
                        f"Generation {generation + 1}/{self.generations}: "
                        f"Front 0 size={len(fronts[0])}, "
                        f"Best objectives={best.objectives}"
                    )
        
        # Return Pareto front (rank 0 individuals)
        final_fronts = self._fast_non_dominated_sort(population)
        pareto_front = final_fronts[0] if final_fronts else []
        
        logger.info(f"Optimization complete. Pareto front size: {len(pareto_front)}")
        
        return pareto_front
    
    def _initialize_population(self) -> List[Individual]:
        """Initialize random population"""
        population = []
        
        for _ in range(self.population_size):
            allocations = self._generate_random_allocation()
            population.append(Individual(allocations=allocations))
        
        logger.debug(f"Initialized population of {len(population)} individuals")
        return population
    
    def _generate_random_allocation(self) -> List[CropAllocation]:
        """Generate a random crop allocation that sums to village area"""
        # Randomly select 2-4 crops
        num_crops = random.randint(2, min(4, len(self.available_crops)))
        selected_crops = random.sample(self.available_crops, num_crops)
        
        # Generate random areas that sum to village area
        areas = np.random.dirichlet(np.ones(num_crops)) * self.village_area
        
        allocations = [
            CropAllocation(crop_type=crop, area_hectares=float(area))
            for crop, area in zip(selected_crops, areas)
        ]
        
        return allocations
    
    def _evaluate_population(
        self,
        population: List[Individual],
        evaluation_function: Callable
    ) -> None:
        """Evaluate all individuals in population"""
        for individual in population:
            if individual.objectives is None:  # Only evaluate if not already evaluated
                income, water_sust, equity, violations = evaluation_function(individual.allocations)
                individual.objectives = (income, water_sust, equity)
                individual.constraint_violations = violations
    
    def _create_offspring(self, population: List[Individual]) -> List[Individual]:
        """Create offspring through selection, crossover, and mutation"""
        offspring = []
        
        while len(offspring) < self.population_size:
            # Tournament selection
            parent1 = self._tournament_selection(population)
            parent2 = self._tournament_selection(population)
            
            # Crossover
            if random.random() < self.crossover_rate:
                child1, child2 = self._crossover(parent1, parent2)
            else:
                child1, child2 = deepcopy(parent1), deepcopy(parent2)
            
            # Mutation
            if random.random() < self.mutation_rate:
                self._mutate(child1)
            if random.random() < self.mutation_rate:
                self._mutate(child2)
            
            # Reset objectives (will be re-evaluated)
            child1.objectives = None
            child2.objectives = None
            
            offspring.extend([child1, child2])
        
        return offspring[:self.population_size]
    
    def _tournament_selection(self, population: List[Individual], tournament_size: int = 2) -> Individual:
        """Select individual using tournament selection"""
        tournament = random.sample(population, tournament_size)
        
        # Select based on rank and crowding distance
        tournament.sort(key=lambda x: (x.rank, -x.crowding_distance))
        
        return deepcopy(tournament[0])
    
    def _crossover(self, parent1: Individual, parent2: Individual) -> Tuple[Individual, Individual]:
        """Perform crossover between two parents"""
        # Simple uniform crossover: randomly select crops from each parent
        all_crops = {}
        
        for alloc in parent1.allocations:
            all_crops[alloc.crop_type] = alloc.area_hectares
        
        for alloc in parent2.allocations:
            if alloc.crop_type in all_crops:
                all_crops[alloc.crop_type] = (all_crops[alloc.crop_type] + alloc.area_hectares) / 2
            else:
                all_crops[alloc.crop_type] = alloc.area_hectares
        
        # Create two children with different crop combinations
        crops = list(all_crops.keys())
        num_crops = random.randint(2, min(4, len(crops)))
        
        child1_crops = random.sample(crops, num_crops)
        child2_crops = random.sample(crops, num_crops)
        
        child1_allocs = self._normalize_allocation(child1_crops, all_crops)
        child2_allocs = self._normalize_allocation(child2_crops, all_crops)
        
        return Individual(allocations=child1_allocs), Individual(allocations=child2_allocs)
    
    def _normalize_allocation(self, crops: List[str], crop_areas: Dict[str, float]) -> List[CropAllocation]:
        """Normalize crop areas to sum to village area"""
        areas = [crop_areas[crop] for crop in crops]
        total = sum(areas)
        
        if total == 0:
            # If all zeros, distribute equally
            areas = [self.village_area / len(crops)] * len(crops)
        else:
            # Normalize to village area
            areas = [area / total * self.village_area for area in areas]
        
        return [CropAllocation(crop_type=crop, area_hectares=area) for crop, area in zip(crops, areas)]
    
    def _mutate(self, individual: Individual) -> None:
        """Mutate an individual"""
        mutation_type = random.choice(['add_crop', 'remove_crop', 'adjust_area'])
        
        if mutation_type == 'add_crop' and len(individual.allocations) < len(self.available_crops):
            # Add a new crop
            existing_crops = {alloc.crop_type for alloc in individual.allocations}
            available = [c for c in self.available_crops if c not in existing_crops]
            
            if available:
                new_crop = random.choice(available)
                # Take area from existing crops
                reduction_factor = 0.8
                for alloc in individual.allocations:
                    alloc.area_hectares *= reduction_factor
                
                new_area = self.village_area * (1 - reduction_factor)
                individual.allocations.append(CropAllocation(crop_type=new_crop, area_hectares=new_area))
        
        elif mutation_type == 'remove_crop' and len(individual.allocations) > 2:
            # Remove a crop and redistribute its area
            removed = individual.allocations.pop(random.randint(0, len(individual.allocations) - 1))
            
            # Redistribute removed area proportionally
            total_remaining = sum(alloc.area_hectares for alloc in individual.allocations)
            if total_remaining > 0:
                for alloc in individual.allocations:
                    alloc.area_hectares += removed.area_hectares * (alloc.area_hectares / total_remaining)
        
        elif mutation_type == 'adjust_area':
            # Randomly adjust areas
            if len(individual.allocations) >= 2:
                idx1, idx2 = random.sample(range(len(individual.allocations)), 2)
                transfer = individual.allocations[idx1].area_hectares * random.uniform(-0.3, 0.3)
                
                individual.allocations[idx1].area_hectares -= transfer
                individual.allocations[idx2].area_hectares += transfer
                
                # Ensure non-negative
                for alloc in individual.allocations:
                    alloc.area_hectares = max(0.1, alloc.area_hectares)
        
        # Normalize to ensure total equals village area
        total = sum(alloc.area_hectares for alloc in individual.allocations)
        for alloc in individual.allocations:
            alloc.area_hectares = alloc.area_hectares / total * self.village_area

    
    def _fast_non_dominated_sort(self, population: List[Individual]) -> List[List[Individual]]:
        """
        Fast non-dominated sorting algorithm
        
        Returns list of fronts, where front[0] is the Pareto front
        """
        # Initialize domination data
        domination_count = {}  # Number of solutions that dominate this solution
        dominated_solutions = {}  # Set of solutions dominated by this solution
        
        fronts = [[]]
        
        for p in population:
            domination_count[id(p)] = 0
            dominated_solutions[id(p)] = []
            
            for q in population:
                if p is q:
                    continue
                
                if self._dominates(p, q):
                    dominated_solutions[id(p)].append(q)
                elif self._dominates(q, p):
                    domination_count[id(p)] += 1
            
            if domination_count[id(p)] == 0:
                p.rank = 0
                fronts[0].append(p)
        
        # Build subsequent fronts
        i = 0
        while i < len(fronts) and fronts[i]:
            next_front = []
            
            for p in fronts[i]:
                for q in dominated_solutions[id(p)]:
                    domination_count[id(q)] -= 1
                    
                    if domination_count[id(q)] == 0:
                        q.rank = i + 1
                        next_front.append(q)
            
            if next_front:
                fronts.append(next_front)
            i += 1
        
        return fronts
    
    def _dominates(self, p: Individual, q: Individual) -> bool:
        """
        Check if individual p dominates individual q
        
        p dominates q if:
        1. p has fewer constraint violations, OR
        2. p has same violations AND p is better in at least one objective and not worse in any
        """
        # Constraint domination
        if p.constraint_violations < q.constraint_violations:
            return True
        if p.constraint_violations > q.constraint_violations:
            return False
        
        # Objective domination (all objectives are to be maximized)
        if p.objectives is None or q.objectives is None:
            return False
        
        better_in_any = False
        worse_in_any = False
        
        for p_obj, q_obj in zip(p.objectives, q.objectives):
            if p_obj > q_obj:
                better_in_any = True
            elif p_obj < q_obj:
                worse_in_any = True
        
        return better_in_any and not worse_in_any
    
    def _calculate_crowding_distance(self, fronts: List[List[Individual]]) -> None:
        """Calculate crowding distance for each individual in each front"""
        for front in fronts:
            if len(front) == 0:
                continue
            
            # Initialize crowding distance
            for individual in front:
                individual.crowding_distance = 0.0
            
            if len(front) <= 2:
                # Boundary solutions get infinite distance
                for individual in front:
                    individual.crowding_distance = float('inf')
                continue
            
            # Calculate crowding distance for each objective
            num_objectives = len(front[0].objectives) if front[0].objectives else 0
            
            for obj_idx in range(num_objectives):
                # Sort by objective value
                front.sort(key=lambda x: x.objectives[obj_idx])
                
                # Boundary solutions get infinite distance
                front[0].crowding_distance = float('inf')
                front[-1].crowding_distance = float('inf')
                
                # Calculate range
                obj_min = front[0].objectives[obj_idx]
                obj_max = front[-1].objectives[obj_idx]
                obj_range = obj_max - obj_min
                
                if obj_range == 0:
                    continue
                
                # Calculate crowding distance for intermediate solutions
                for i in range(1, len(front) - 1):
                    distance = (front[i + 1].objectives[obj_idx] - front[i - 1].objectives[obj_idx]) / obj_range
                    front[i].crowding_distance += distance
    
    def _select_next_generation(self, fronts: List[List[Individual]]) -> List[Individual]:
        """Select next generation from fronts"""
        next_generation = []
        
        for front in fronts:
            if len(next_generation) + len(front) <= self.population_size:
                # Add entire front
                next_generation.extend(front)
            else:
                # Add part of front based on crowding distance
                remaining = self.population_size - len(next_generation)
                front.sort(key=lambda x: x.crowding_distance, reverse=True)
                next_generation.extend(front[:remaining])
                break
        
        return next_generation


def get_multi_objective_optimizer(
    village_area: float,
    available_crops: List[str],
    population_size: int = 100,
    generations: int = 50,
    random_seed: Optional[int] = None
) -> NSGAIIOptimizer:
    """
    Factory function to create NSGAIIOptimizer instance
    
    Args:
        village_area: Total cultivated area in hectares
        available_crops: List of available crop types
        population_size: Population size (default: 100)
        generations: Number of generations (default: 50)
        random_seed: Random seed for reproducibility
    
    Returns:
        NSGAIIOptimizer instance
    """
    return NSGAIIOptimizer(
        village_area=village_area,
        available_crops=available_crops,
        population_size=population_size,
        generations=generations,
        random_seed=random_seed
    )
