"""
REST API for feature flag management.

Provides HTTP endpoints for checking flags and managing configurations.
"""

from flask import Flask, request, jsonify
from typing import Optional
from .core import FeatureFlags
from .validators import validate_flag_config


app = Flask(__name__)
_flags: Optional[FeatureFlags] = None


def init_api(flags: FeatureFlags):
    """Initialize API with a FeatureFlags instance"""
    global _flags
    _flags = flags


@app.route('/api/v1/flags/<flag_name>', methods=['GET'])
def check_flag(flag_name: str):
    """
    Check if a flag is enabled for a user.
    
    Query parameters:
    - user_id: User identifier (optional)
    - context: JSON context (optional)
    """
    if not _flags:
        return jsonify({'error': 'Service not initialized'}), 500
    
    user_id = request.args.get('user_id', type=int)
    context_str = request.args.get('context')
    
    context = None
    if context_str:
        import json
        try:
            context = json.loads(context_str)
        except json.JSONDecodeError:
            return jsonify({'error': 'Invalid context JSON'}), 400
    
    enabled = _flags.is_enabled(flag_name, user_id=user_id, context=context)
    
    return jsonify({
        'flag': flag_name,
        'enabled': enabled,
        'user_id': user_id
    })


@app.route('/api/v1/flags', methods=['GET'])
def list_flags():
    """List all available flags"""
    if not _flags:
        return jsonify({'error': 'Service not initialized'}), 500
    
    flags = _flags.list_flags()
    return jsonify({'flags': flags})


@app.route('/api/v1/flags/<flag_name>/config', methods=['GET'])
def get_flag_config(flag_name: str):
    """Get full configuration for a flag"""
    if not _flags:
        return jsonify({'error': 'Service not initialized'}), 500
    
    config = _flags.get_flag_config(flag_name)
    
    if not config:
        return jsonify({'error': 'Flag not found'}), 404
    
    return jsonify({
        'flag': flag_name,
        'config': config
    })


@app.route('/api/v1/flags/<flag_name>', methods=['POST'])
def create_or_update_flag(flag_name: str):
    """
    Create or update a flag configuration.
    
    Requires JSON body with flag configuration.
    """
    if not _flags:
        return jsonify({'error': 'Service not initialized'}), 500
    
    config = request.get_json()
    
    if not config:
        return jsonify({'error': 'Request body must be JSON'}), 400
    
    # Validate configuration
    errors = validate_flag_config(config)
    if errors:
        return jsonify({'error': 'Invalid configuration', 'details': errors}), 400
    
    # Save flag
    _flags.storage.save_flag(flag_name, config)
    
    # Invalidate cache for this flag
    _flags.invalidate_cache(flag_name)
    
    return jsonify({
        'flag': flag_name,
        'status': 'updated',
        'config': config
    })


@app.route('/api/v1/cache/invalidate', methods=['POST'])
def invalidate_cache():
    """Invalidate cache for specific flag or all flags"""
    if not _flags:
        return jsonify({'error': 'Service not initialized'}), 500
    
    flag_name = request.args.get('flag')
    
    if flag_name:
        _flags.invalidate_cache(flag_name)
        return jsonify({'status': 'invalidated', 'flag': flag_name})
    else:
        _flags.invalidate_cache()
        return jsonify({'status': 'cache_cleared'})


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'featureflipper'})


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python api.py <flags_file>")
        sys.exit(1)
    
    flags_file = sys.argv[1]
    flags_instance = FeatureFlags.from_file(flags_file)
    init_api(flags_instance)
    
    app.run(host='0.0.0.0', port=5000, debug=True)
