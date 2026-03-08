"""Data validation utilities."""

from typing import List, Dict, Any

from app.core.errors import ValidationError


def validate_crop_allocations(
    crop_allocations: List[Dict[str, Any]],
    total_area: float
) -> None:
    """Validate crop allocations.
    
    Args:
        crop_allocations: List of crop allocations
        total_area: Total village area in hectares
        
    Raises:
        ValidationError: If validation fails
    """
    if not crop_allocations:
        raise ValidationError("Crop allocations cannot be empty")
    
    # Check total area
    allocated_area = sum(alloc.get("area_hectares", 0) for alloc in crop_allocations)
    
    if abs(allocated_area - total_area) > 0.01:  # Allow small floating point errors
        raise ValidationError(
            f"Total allocated area ({allocated_area} ha) must equal village area ({total_area} ha)",
            details={"allocated_area": allocated_area, "total_area": total_area}
        )
    
    # Check individual allocations
    for alloc in crop_allocations:
        if "crop" not in alloc:
            raise ValidationError("Each allocation must have a 'crop' field")
        
        if "area_hectares" not in alloc:
            raise ValidationError("Each allocation must have an 'area_hectares' field")
        
        if alloc["area_hectares"] <= 0:
            raise ValidationError(
                f"Area for crop '{alloc['crop']}' must be positive",
                details={"crop": alloc["crop"], "area": alloc["area_hectares"]}
            )


def validate_data_range(
    value: float,
    min_value: float,
    max_value: float,
    field_name: str
) -> None:
    """Validate that a value is within a specified range.
    
    Args:
        value: Value to validate
        min_value: Minimum allowed value
        max_value: Maximum allowed value
        field_name: Name of the field for error messages
        
    Raises:
        ValidationError: If value is out of range
    """
    if value < min_value or value > max_value:
        raise ValidationError(
            f"{field_name} must be between {min_value} and {max_value}",
            details={
                "field": field_name,
                "value": value,
                "min": min_value,
                "max": max_value
            }
        )
