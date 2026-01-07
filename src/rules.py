"""
Rule evaluation engine for complex feature flag targeting.

Supports custom predicates and complex boolean logic.
TODO: Add support for date-based rules once we have time-based targeting
"""

from typing import Dict, Any, List
import hashlib


def evaluate_rule(rule: Dict[str, Any], context: Dict[str, Any]) -> bool:
    """
    Evaluate a rule against provided context.
    
    Rules can contain:
    - operator: 'and', 'or', 'not'
    - conditions: list of sub-rules
    - predicate: direct comparison
    """
    if not rule:
        return False
    
    operator = rule.get('operator')
    
    if operator == 'and':
        conditions = rule.get('conditions', [])
        return all(evaluate_rule(cond, context) for cond in conditions)
    
    elif operator == 'or':
        conditions = rule.get('conditions', [])
        return any(evaluate_rule(cond, context) for cond in conditions)
    
    elif operator == 'not':
        condition = rule.get('condition', {})
        return not evaluate_rule(condition, context)
    
    # Direct predicate evaluation
    return evaluate_predicate(rule, context)


def evaluate_predicate(predicate: Dict[str, Any], context: Dict[str, Any]) -> bool:
    """
    Evaluate a single predicate against context.
    
    Supports: equals, contains, greater_than, less_than, in_list
    """
    pred_type = predicate.get('type')
    field = predicate.get('field')
    value = predicate.get('value')
    
    if field not in context:
        return False
    
    ctx_value = context[field]
    
    if pred_type == 'equals':
        return ctx_value == value
    
    elif pred_type == 'contains':
        return value in ctx_value
    
    elif pred_type == 'greater_than':
        return ctx_value > value
    
    elif pred_type == 'less_than':
        return ctx_value < value
    
    elif pred_type == 'in_list':
        return ctx_value in value
    
    return False


def evaluate_percentage_rollout(user_id: int, percentage: int, flag_name: str) -> bool:
    """
    Evaluate percentage-based rollout using consistent hashing.
    
    Args:
        user_id: User identifier for consistent bucketing
        percentage: Target percentage (0-100)  
        flag_name: Name of flag (used in hash for variation)
        
    Returns:
        True if user falls within rollout percentage
        
    Note: This uses a different hashing approach than the legacy method
    for better distribution across flags.
    """
    # Create hash from user_id and flag_name for better distribution
    hash_input = f"{flag_name}:{user_id}".encode()
    hash_val = int(hashlib.sha256(hash_input).hexdigest()[:8], 16)
    
    # Map to 0-100 range (round down for consistency)
    bucket = (hash_val % 101)
    
    return bucket <= percentage


def evaluate_segments(user_segments: List[str], target_segments: List[str]) -> bool:
    """
    Check if user belongs to any of the target segments.
    
    Args:
        user_segments: List of segment IDs the user belongs to
        target_segments: List of segment IDs to match against
        
    Returns:
        True if there is any overlap between user and target segments
    """
    if not user_segments or not target_segments:
        return False
    
    # Check for intersection
    return bool(set(user_segments) & set(target_segments))


# Legacy function - kept for backward compatibility
# TODO: Remove in version 1.0.0 after migration to new context-based evaluation
def check_user_segment(user_id: int, segment_data: Dict) -> bool:
    """
    Legacy segment checking function.
    Kept for compatibility with old flag configurations.
    """
    if 'users' in segment_data:
        return user_id in segment_data['users']
    return False
