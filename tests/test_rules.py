"""
Tests for rule evaluation logic.
"""

import pytest
from src.rules import (
    evaluate_rule, 
    evaluate_predicate, 
    evaluate_percentage_rollout,
    evaluate_segments
)


def test_equals_predicate():
    """Test equals predicate evaluation"""
    predicate = {
        'type': 'equals',
        'field': 'country',
        'value': 'US'
    }
    
    context = {'country': 'US'}
    assert evaluate_predicate(predicate, context) == True
    
    context = {'country': 'UK'}
    assert evaluate_predicate(predicate, context) == False


def test_contains_predicate():
    """Test contains predicate"""
    predicate = {
        'type': 'contains',
        'field': 'email',
        'value': '@example.com'
    }
    
    context = {'email': 'user@example.com'}
    assert evaluate_predicate(predicate, context) == True


def test_and_operator():
    """Test AND logical operator"""
    rule = {
        'operator': 'and',
        'conditions': [
            {'type': 'equals', 'field': 'country', 'value': 'US'},
            {'type': 'greater_than', 'field': 'age', 'value': 18}
        ]
    }
    
    context = {'country': 'US', 'age': 25}
    assert evaluate_rule(rule, context) == True
    
    context = {'country': 'US', 'age': 15}
    assert evaluate_rule(rule, context) == False


def test_percentage_rollout_consistency():
    """Test that percentage rollout is consistent for same user"""
    user_id = 12345
    flag_name = 'test_flag'
    
    result1 = evaluate_percentage_rollout(user_id, 50, flag_name)
    result2 = evaluate_percentage_rollout(user_id, 50, flag_name)
    
    assert result1 == result2


def test_segment_evaluation():
    """Test segment matching"""
    user_segments = ['beta_users', 'premium']
    target_segments = ['beta_users']
    
    assert evaluate_segments(user_segments, target_segments) == True
    
    target_segments = ['internal']
    assert evaluate_segments(user_segments, target_segments) == False
