"""
Validation utilities for feature flag inputs and configurations.
"""

from typing import Dict, Any, List


def validate_context(context: Dict[str, Any]) -> bool:
    """
    Validate user context dictionary.
    
    Ensures context contains required fields and proper types.
    Raises ValueError if validation fails.
    """
    if not isinstance(context, dict):
        raise ValueError("Context must be a dictionary")
    
    # Validate user_groups if present
    if 'user_groups' in context:
        groups = context['user_groups']
        if not isinstance(groups, list):
            raise ValueError("user_groups must be a list")
        if not all(isinstance(g, str) for g in groups):
            raise ValueError("All user_groups must be strings")
    
    # Validate user_id if present  
    if 'user_id' in context:
        if not isinstance(context['user_id'], (int, str)):
            raise ValueError("user_id must be int or string")
    
    return True


def validate_flag_config(config: Dict[str, Any]) -> List[str]:
    """
    Validate flag configuration.
    
    Returns list of validation errors (empty if valid).
    """
    errors = []
    
    # Check required fields
    if 'enabled' not in config:
        errors.append("Missing required field: enabled")
    
    if 'strategy' not in config:
        errors.append("Missing required field: strategy")
    
    # Validate strategy-specific requirements
    strategy = config.get('strategy')
    
    if strategy == 'percentage':
        if 'percentage' not in config and 'rollout' not in config:
            errors.append("Percentage strategy requires 'percentage' or 'rollout' field")
        
        pct = config.get('percentage', config.get('rollout'))
        if pct is not None and (pct < 0 or pct > 100):
            errors.append("Percentage must be between 0 and 100")
    
    elif strategy == 'segment':
        if 'target_segments' not in config:
            errors.append("Segment strategy requires 'target_segments' field")
    
    return errors


def validate_percentage(value: Any) -> bool:
    """Validate percentage value is between 0-100"""
    if not isinstance(value, (int, float)):
        return False
    return 0 <= value <= 100


def validate_segment_list(segments: Any) -> bool:
    """Validate segment list format"""
    if not isinstance(segments, list):
        return False
    
    return all(isinstance(s, str) for s in segments)
