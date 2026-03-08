"""
Constraint Validator Service

Validates scenarios against hard constraints to ensure they meet sustainability,
equity, and feasibility requirements.

Requirements: 2.2, 8.2
"""

import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)


# Constraint thresholds
WATER_BUDGET_BUFFER = 1.1
MAX_GINI_COEFFICIENT = 0.5
MAX_INCOME_DECLINE_PCT = 30.0
MIN_FAIRNESS_RATIO = 0.80


@dataclass
class ConstraintViolation:
    """Represents a constraint violation"""
    constraint_name: str
    severity: str
    message: str
    actual_value: float
    threshold_value: float
    details: Optional[Dict[str, Any]] = None


@dataclass
class ValidationResult:
    """Result of constraint validation"""
    is_valid: bool
    violations: List[ConstraintViolation]
    warnings: List[ConstraintViolation]
    summary: Dict[str, Any]


class ConstraintValidator:
    """Service for validating scenarios against hard constraints"""
    
    def __init__(self):
        logger.info("Initialized constraint validator")

    
    def validate_scenario(
        self,
        water_consumption_ml: float,
        water_budget_ml: float,
        livelihood_impacts: Dict[str, Any],
        baseline_impacts: Optional[Dict[str, Any]] = None
    ) -> ValidationResult:
        """Validate a scenario against all constraints"""
        logger.info("Validating scenario constraints...")
        
        violations = []
        warnings = []
        
        # 1. Water budget constraint
        water_violation = self._check_water_budget(water_consumption_ml, water_budget_ml)
        if water_violation:
            if water_violation.severity == 'critical':
                violations.append(water_violation)
            else:
                warnings.append(water_violation)
        
        # 2. Equity constraint
        gini_violation = self._check_gini_coefficient(livelihood_impacts)
        if gini_violation:
            violations.append(gini_violation)
        
        # 3. Minimum income thresholds
        if baseline_impacts:
            income_violations = self._check_income_thresholds(livelihood_impacts, baseline_impacts)
            violations.extend(income_violations)
        
        # 4. Fairness constraint
        fairness_violation = self._check_fairness_ratio(livelihood_impacts)
        if fairness_violation:
            violations.append(fairness_violation)
        
        is_valid = len(violations) == 0
        
        summary = {
            'total_violations': len(violations),
            'total_warnings': len(warnings),
            'water_compliant': water_violation is None or water_violation.severity != 'critical',
            'equity_compliant': gini_violation is None,
            'income_compliant': not any(v.constraint_name.startswith('income_threshold') for v in violations),
            'fairness_compliant': fairness_violation is None
        }
        
        result = ValidationResult(
            is_valid=is_valid,
            violations=violations,
            warnings=warnings,
            summary=summary
        )
        
        if is_valid:
            logger.info("✅ Scenario passed all constraint checks")
        else:
            logger.warning(f"❌ Scenario failed {len(violations)} constraint(s)")
        
        return result

    
    def _check_water_budget(
        self,
        water_consumption_ml: float,
        water_budget_ml: float
    ) -> Optional[ConstraintViolation]:
        """Check water budget constraint"""
        if water_budget_ml <= 0:
            return ConstraintViolation(
                constraint_name='water_budget',
                severity='critical',
                message='Water budget is zero or negative',
                actual_value=water_consumption_ml,
                threshold_value=water_budget_ml
            )
        
        usage_ratio = water_consumption_ml / water_budget_ml
        
        if usage_ratio > WATER_BUDGET_BUFFER:
            excess_pct = (usage_ratio - 1.0) * 100
            return ConstraintViolation(
                constraint_name='water_budget',
                severity='critical',
                message=f'Water consumption exceeds budget by {excess_pct:.1f}% (max allowed: 10%)',
                actual_value=water_consumption_ml,
                threshold_value=water_budget_ml * WATER_BUDGET_BUFFER,
                details={'usage_ratio': round(usage_ratio, 2)}
            )
        
        if usage_ratio > 1.0:
            excess_pct = (usage_ratio - 1.0) * 100
            return ConstraintViolation(
                constraint_name='water_budget',
                severity='warning',
                message=f'Water consumption exceeds budget by {excess_pct:.1f}% (within 10% buffer)',
                actual_value=water_consumption_ml,
                threshold_value=water_budget_ml,
                details={'usage_ratio': round(usage_ratio, 2)}
            )
        
        return None

    
    def _check_gini_coefficient(
        self,
        livelihood_impacts: Dict[str, Any]
    ) -> Optional[ConstraintViolation]:
        """Check equity constraint (Gini coefficient)"""
        if 'summary' not in livelihood_impacts:
            return ConstraintViolation(
                constraint_name='gini_coefficient',
                severity='critical',
                message='Missing summary statistics',
                actual_value=0.0,
                threshold_value=MAX_GINI_COEFFICIENT
            )
        
        gini = livelihood_impacts['summary'].get('gini_coefficient', 0.0)
        
        if gini > MAX_GINI_COEFFICIENT:
            return ConstraintViolation(
                constraint_name='gini_coefficient',
                severity='critical',
                message=f'Income inequality too high: Gini = {gini:.3f} (max: {MAX_GINI_COEFFICIENT})',
                actual_value=gini,
                threshold_value=MAX_GINI_COEFFICIENT
            )
        
        return None
    
    def _check_income_thresholds(
        self,
        livelihood_impacts: Dict[str, Any],
        baseline_impacts: Dict[str, Any]
    ) -> List[ConstraintViolation]:
        """Check minimum income thresholds"""
        violations = []
        
        for category_id in ['marginal_farmers', 'landless_laborers', 'large_farmers']:
            if category_id not in livelihood_impacts or category_id not in baseline_impacts:
                continue
            
            current_income = livelihood_impacts[category_id].get('total_income_lakhs', 0.0)
            baseline_income = baseline_impacts[category_id].get('total_income_lakhs', 0.0)
            
            if baseline_income <= 0:
                continue
            
            income_change_pct = ((current_income - baseline_income) / baseline_income) * 100
            
            # Violation if decline is MORE than threshold (e.g., -31% when threshold is -30%)
            if income_change_pct < -MAX_INCOME_DECLINE_PCT:
                category_name = livelihood_impacts[category_id].get('category_name', category_id)
                violations.append(ConstraintViolation(
                    constraint_name=f'income_threshold_{category_id}',
                    severity='critical',
                    message=f'{category_name} lose {abs(income_change_pct):.1f}% (max: {MAX_INCOME_DECLINE_PCT}%)',
                    actual_value=income_change_pct,
                    threshold_value=-MAX_INCOME_DECLINE_PCT
                ))
        
        return violations

    
    def _check_fairness_ratio(
        self,
        livelihood_impacts: Dict[str, Any]
    ) -> Optional[ConstraintViolation]:
        """Check fairness constraint"""
        if 'marginal_farmers' not in livelihood_impacts or 'large_farmers' not in livelihood_impacts:
            return ConstraintViolation(
                constraint_name='fairness_ratio',
                severity='critical',
                message='Missing household category data',
                actual_value=0.0,
                threshold_value=MIN_FAIRNESS_RATIO
            )
        
        marginal_per_ha = livelihood_impacts['marginal_farmers'].get('per_ha_income_lakhs', 0.0)
        large_per_ha = livelihood_impacts['large_farmers'].get('per_ha_income_lakhs', 0.0)
        
        if large_per_ha <= 0:
            return None
        
        fairness_ratio = marginal_per_ha / large_per_ha
        
        if fairness_ratio < MIN_FAIRNESS_RATIO:
            return ConstraintViolation(
                constraint_name='fairness_ratio',
                severity='critical',
                message=f'Unfair: marginal farmers earn {fairness_ratio:.1%} of large farmers (min: {MIN_FAIRNESS_RATIO:.0%})',
                actual_value=fairness_ratio,
                threshold_value=MIN_FAIRNESS_RATIO
            )
        
        return None
    
    def get_validation_summary_text(self, result: ValidationResult) -> str:
        """Generate human-readable validation summary"""
        if result.is_valid:
            return "✅ Scenario meets all constraints and is ready for approval."
        
        lines = ["❌ Scenario violates the following constraints:\n"]
        
        for i, violation in enumerate(result.violations, 1):
            lines.append(f"{i}. {violation.message}")
        
        if result.warnings:
            lines.append("\n⚠️  Warnings:")
            for i, warning in enumerate(result.warnings, 1):
                lines.append(f"{i}. {warning.message}")
        
        lines.append("\nPlease modify the scenario to address these issues.")
        
        return "\n".join(lines)


def get_constraint_validator() -> ConstraintValidator:
    """Factory function to create ConstraintValidator instance"""
    return ConstraintValidator()
