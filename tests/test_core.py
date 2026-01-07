"""
Tests for core feature flag functionality.
"""

import pytest
import tempfile
import json
import os
from src.core import FeatureFlags
from src.storage import FlagStorage


@pytest.fixture
def temp_flags_file():
    """Create a temporary flags file for testing"""
    fd, path = tempfile.mkstemp(suffix='.json')
    
    flags = {
        'test_boolean': {
            'enabled': True,
            'strategy': 'boolean'
        },
        'test_percentage': {
            'enabled': True,
            'strategy': 'percentage',
            'percentage': 50
        },
        'test_disabled': {
            'enabled': False,
            'strategy': 'boolean'
        }
    }
    
    with os.fdopen(fd, 'w') as f:
        json.dump({'flags': flags}, f)
    
    yield path
    
    os.unlink(path)


def test_boolean_flag(temp_flags_file):
    """Test simple boolean flag evaluation"""
    flags = FeatureFlags.from_file(temp_flags_file)
    
    assert flags.is_enabled('test_boolean') == True
    assert flags.is_enabled('test_disabled') == False


def test_missing_flag(temp_flags_file):
    """Test that missing flags return False"""
    flags = FeatureFlags.from_file(temp_flags_file)
    
    assert flags.is_enabled('nonexistent_flag') == False


def test_percentage_flag(temp_flags_file):
    """Test percentage-based rollout"""
    flags = FeatureFlags.from_file(temp_flags_file)
    
    # Test with specific user IDs
    result_100 = flags.is_enabled('test_percentage', user_id=100)
    result_200 = flags.is_enabled('test_percentage', user_id=200)
    
    # Results should be deterministic for same user
    assert flags.is_enabled('test_percentage', user_id=100) == result_100
    assert flags.is_enabled('test_percentage', user_id=200) == result_200


def test_cache_invalidation(temp_flags_file):
    """Test cache invalidation works correctly"""
    flags = FeatureFlags.from_file(temp_flags_file)
    
    # First evaluation
    result1 = flags.is_enabled('test_boolean', user_id=123)
    
    # Invalidate cache
    flags.invalidate_cache('test_boolean')
    
    # Should re-evaluate
    result2 = flags.is_enabled('test_boolean', user_id=123)
    
    assert result1 == result2  # Should still be same result


def test_list_flags(temp_flags_file):
    """Test listing all flags"""
    flags = FeatureFlags.from_file(temp_flags_file)
    
    all_flags = flags.list_flags()
    
    assert 'test_boolean' in all_flags
    assert 'test_percentage' in all_flags
    assert 'test_disabled' in all_flags
