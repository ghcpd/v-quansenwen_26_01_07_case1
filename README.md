# FeatureFlipper

A lightweight, flexible feature flag service for Python applications.

## Overview

FeatureFlipper allows you to control feature rollouts, A/B testing, and gradual deployments through a simple, powerful API. Define flags with complex targeting rules and roll out features safely to specific user segments.

## Features

- **Multiple evaluation strategies**: Boolean, percentage-based rollouts, user segment targeting
- **Caching support**: Built-in caching layer for high-performance applications
- **Flexible storage**: JSON file storage with plugin architecture for databases
- **REST API**: Optional HTTP API for remote flag management
- **Safe defaults**: Always returns safe fallback values when flags are missing or archived

## Quick Start

### Installation

```bash
pip install -r requirements.txt
```

### Basic Usage

```python
from featureflipper import FeatureFlags

# Initialize with YAML config
flags = FeatureFlags.from_file('flags.yaml')

# Check if feature is enabled for user
if flags.is_enabled('new_checkout_flow', user_id=12345):
    # Use new feature
    render_new_checkout()
else:
    # Use old feature
    render_old_checkout()
```

### Configuration

Define your flags in a YAML configuration file:

```yaml
flags:
  new_checkout_flow:
    enabled: true
    strategy: percentage
    rollout_percentage: 25
    segments: [beta_users, internal]
  
  dark_mode:
    enabled: true
    strategy: boolean
```

## Evaluation Strategies

### Boolean
Simple on/off toggle. When enabled, returns true for all users.

### Percentage Rollout
Gradually roll out to a percentage of users based on consistent hashing.
Uses user_id to ensure same user always gets same result.

### Segment Targeting
Target specific user segments (requires segment membership data).

## Backward Compatibility

We maintain strict backward compatibility. Existing flags will always work with newer versions.
Deprecated strategies are supported indefinitely to avoid breaking existing deployments.

## Performance

The caching layer ensures minimal overhead:
- Default TTL: 300 seconds
- Cache invalidation on flag updates
- Warm-up support for critical flags

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on contributing to this project.

## License

MIT License - see LICENSE file for details.
