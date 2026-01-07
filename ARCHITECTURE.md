# Architecture Overview

## System Design

FeatureFlipper follows a layered architecture:

```
┌─────────────────┐
│   Application   │
└────────┬────────┘
         │
┌────────▼────────┐
│   Core Logic    │  (core.py)
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
┌───▼──┐  ┌──▼────┐
│Rules │  │ Cache │
└───┬──┘  └──┬────┘
    │        │
    └────┬───┘
         │
    ┌────▼────┐
    │ Storage │
    └─────────┘
```

## Components

### Core (core.py)
Main entry point for flag evaluation. Coordinates between rules, cache, and storage layers.
Handles user context and delegates to appropriate strategy.

### Rules (rules.py)
Implements evaluation strategies:
- Boolean flags
- Percentage-based rollouts
- User segment targeting
- Time-based rules (planned)

### Storage (storage.py)
Abstracts flag persistence. Currently supports JSON file storage.
Plugin architecture allows for database backends.

### Cache (cache.py)
Optional caching layer for performance optimization.
Reduces storage queries for frequently-accessed flags.

### Validators (validators.py)
Input validation for flag configurations and user context.
Ensures data integrity before evaluation.

## Data Flow

1. Application requests flag evaluation
2. Core checks cache (if enabled)
3. If miss, loads from storage
4. Applies evaluation strategy from rules
5. Returns result with caching
6. Updates cache for subsequent requests

## Design Decisions

### Why JSON over Database?
For simplicity and portability. Users can easily version control flag configurations.
Database support is available through storage plugins.

### Caching Strategy
We use TTL-based caching with manual invalidation support.
This balances performance with consistency requirements.

## Future Considerations

- Distributed caching support
- Real-time flag updates via websockets
- Advanced targeting with custom predicates
- Analytics and flag usage metrics
