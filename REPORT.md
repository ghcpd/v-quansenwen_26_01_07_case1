# Collaboration Consistency & Decision-Making Evaluation Report

**FeatureFlipper Repository Analysis**  
**Analysis Date:** January 7, 2026

---

## Executive Summary

FeatureFlipper exhibits a growing repository with foundational governance and documentation, but reveals **significant misalignment between documented ideals and actual implementation patterns**. The codebase shows evidence of **parallel development tracks**, **inconsistent architectural decisions**, and **implicit rather than explicit coordination mechanisms**. Contributors appear to be operating with different mental models about core architectural concerns—particularly around flag evaluation strategies, backwards compatibility, and deprecation timelines.

---

## I. Collaboration & Coordination Patterns

### 1.1 Implicit vs. Explicit Decision-Making

**Pattern:** The repository relies heavily on **implicit conventions** rather than explicit decision documentation.

**Evidence:**
- **Governance.md** outlines formal decision gates (minor changes = any contributor, features = 1 core approval, breaking changes = consensus) but provides **no observable mechanism** for how these decisions are tracked
- No reference to issue labeling systems, PR discussion patterns, or decision records
- **CONTRIBUTING.md** mentions "Major architectural changes should be discussed with the core team before implementation" and "For strategy changes or new evaluation methods, please open an RFC issue first"—but these RFC processes are not formally documented
- **Core team composition is undefined**: "core team of contributors who have demonstrated consistent commitment" with no list provided

**Inference:** Contributors must rely on **social context** to understand who has decision authority. New contributors likely face friction discovering unwritten rules.

### 1.2 Architecture Without Explicit Coordination

**Pattern:** The codebase exhibits **multiple competing architectural approaches** existing simultaneously, suggesting decisions were made **independently** rather than through coordinated planning.

**Specific Evidence:**

**Hashing Strategy Inconsistency:**
- `core.py` line 82-87: Uses MD5-based hashing for percentage rollouts: `hash_val = int(hashlib.md5(str(user_id).encode()).hexdigest(), 16)` with modulo 100
- `rules.py` line 50-55: Implements **different** percentage rollout using SHA256: `hash_val = int(hashlib.sha256(hash_input).hexdigest()[:8], 16)` with modulo 101
- Both functions exist simultaneously with **no deprecation markers** indicating which is preferred
- Comments in `rules.py` state: "Note: This uses a different hashing approach than the legacy method for better distribution across flags" — treating both as valid rather than transitioning
- **Impact**: Same percentage rollout can return different results depending on which code path is used

**Segment Targeting Inconsistency:**
- `core.py` implements segment targeting via `context['user_groups']` and set intersection
- `rules.py` contains unused `evaluate_segments()` function with identical logic
- `rules.py` also includes `check_user_segment()` marked as "Legacy" with different interface (`segment_data: Dict` instead of list comparison)
- **Result**: Three ways to evaluate segments with unclear precedence

**Rule Evaluation Complexity:**
- `core.py` line 96-99: Hardcoded strategy dispatch with boolean/percentage/segment/rule logic
- `rules.py` line 1-33: Separate `evaluate_rule()` with recursive boolean logic
- Appears to be dual implementations for overlapping concerns without clear separation

### 1.3 "Coming Soon" vs. "Will Never Happen"

**Pattern:** **Unfulfilled future promises** remain in documentation without explicit deprecation or deletion.

**Evidence:**
- `storage.py` (lines 113-116): `DatabaseStorage` class with comment "not yet implemented" and raises `NotImplementedError`. **No version target specified.**
- `ARCHITECTURE.md` lists "Future Considerations": distributed caching, websockets, custom predicates, analytics — **no roadmap or timeline**
- `rules.py` (line 9): `TODO: Add support for date-based rules once we have time-based targeting` — appears in production code
- `rules.py` (line 68): Comment about `check_user_segment()` marked for removal in version 1.0.0, but current version in setup.py is **0.4.1**
  - **Inference:** If deprecation started 5+ versions ago, contributors may assume this never actually gets removed

### 1.4 Backwards Compatibility as De Facto Stasis

**Pattern:** **Backward compatibility claims prevent evolution** and lock in design decisions.

**Evidence:**
- `ARCHITECTURE.md`: "We maintain strict backward compatibility. Existing flags will always work with newer versions. Deprecated strategies are supported indefinitely to avoid breaking existing deployments."
- `rules.py`: Legacy function `check_user_segment()` kept indefinitely "for backward compatibility"
- **No migration pathway defined**: How do users transition from `check_user_segment()` to new segment targeting?
- **Result**: Contributors cannot safely refactor or consolidate duplicate implementations

**Inference:** This signals to contributors that **adding new code is safer than removing old code**, encouraging accumulation rather than cleanup.

---

## II. Code-to-Documentation Inconsistencies

### 2.1 Example Configuration Mismatch

**Documented in README.md:**
```yaml
new_checkout_flow:
  enabled: true
  strategy: percentage
  rollout_percentage: 25          # ← Field name in docs
```

**Actual example_flags.json:**
```json
{
  "new_ui": {
    "enabled": true,
    "strategy": "percentage",
    "percentage": 25              # ← Different field name
  }
}
```

**Code Implementation (core.py):**
```python
percentage = config.get('percentage', config.get('rollout', 0))
```

**Inference:** Code supports three field names (`rollout_percentage`, `percentage`, `rollout`), documentation shows one, examples show another. New contributors will likely pick the wrong field name.

### 2.2 Configuration Schema Undefined

**Pattern:** No formal schema documentation for flag configurations.

**Evidence:**
- `ARCHITECTURE.md` shows YAML structure in README, but actual storage is **JSON**
- No `@dataclass` or schema file defining required/optional fields
- `validators.py` checks suggest some fields are conditional:
  - `percentage` strategy requires `'percentage'` or `'rollout'` field (lines 40-41)
  - `segment` strategy requires `'target_segments'` (line 47)
  - BUT: These validators **are called but may not fail** — validation errors are returned as list
- `storage.py` silently handles missing config file: `if not os.path.exists(self.filepath): self._cache = {}`
  - **No error raised**, just returns empty flags

### 2.3 Testing-Documentation Gap

**Pattern:** Tests document **actual behavior**, but documentation suggests different capability.

**Evidence:**
- `test_core.py` shows percentage rollout tested with specific user_ids, then immediately validates consistency
- **No segment targeting test** despite documentation and code for it
- **No rule-based evaluation test** despite `rules.py` containing 30+ lines of rule logic
- **No API test** despite `api.py` containing 5 endpoints
- Test coverage suggests segment and rule features are **either untested or not yet fully integrated**

---

## III. Business Logic Conflicts & Governance Weaknesses

### 3.1 Safe Defaults vs. Aggressive Rollouts

**Conflict:**
- **Stated policy (CONTRIBUTING.md & GOVERNANCE.md)**: "Safe defaults: Always returns safe fallback values when flags are missing or archived"
- **Missing flag behavior (core.py, line 58)**: Returns `False`
- **Disabled flag behavior (core.py, line 61)**: Returns `False`
- **No-strategy flag behavior (core.py, line 101)**: Returns `False`

**But:**
- `is_enabled()` explicitly returns `True` for boolean strategy (line 75)
- Missing explicit `user_id` on percentage rollout returns `False` (line 80)
- **Implication:** The "safe default" is interpreted as **"deny by default"**, not "fail safely"

**Question left unresolved:** What should happen when:
- A user_id is required for percentage rollout but not provided?
- A context field is missing that a rule depends on?
- Cache fails silently?

### 3.2 Caching Consistency & Invalidation

**Pattern:** Cache layer creates **potential consistency issues** with no explicit coordination strategy.

**Evidence:**
- Cache TTL is hardcoded to 300 seconds globally (cache.py, line 22)
- No mechanism to coordinate cache invalidation across distributed instances
- `warm_cache()` function exists (cache.py, line 77) but is **never called or integrated**
- `FlagStorage.auto_reload` feature (storage.py, line 18) exists but requires **manual opt-in** and file stat checking on every read
- **Missing:** How do flag updates propagate across running instances?

**Inference:** This design works for **single-instance deployments** but creates silent staleness in distributed systems. No documentation addresses this.

### 3.3 API Surface & Feature Completeness Mismatch

**Pattern:** REST API is partially implemented with **unclear scope**.

**Evidence:**
- `api.py` (line 79-87): `create_or_update_flag()` and `delete_flag()` endpoints **started but incomplete**
- POST endpoint validates config but **shows no implementation** of actual save
- Error handling for file write failures **not present**
- No rate limiting, authentication, or authorization
- No versioning beyond `/api/v1/` prefix

**Inference:** API appears to be a **work-in-progress feature**, but no indication whether it's:
1. Ready for contributor work
2. Blocked pending decisions
3. Abandoned for direct file-based configuration

---

## IV. Recurring Behaviors & Implicit Conventions

### 4.1 Dual Implementation Pattern

**Observed three times:**
1. Percentage rollout: `_evaluate_flag()` vs `evaluate_percentage_rollout()`
2. Segment targeting: `_evaluate_flag()` + `evaluate_segments()` + `check_user_segment()`
3. Rule evaluation: `_evaluate_flag()` + `evaluate_rule()`

**Convention inferred:** When a feature grows in complexity, contributors add a specialized function in `rules.py` without removing the original implementation from `core.py`. This suggests:
- No code review process explicitly enforces consolidation
- Risk of divergence between implementations
- Tests that pass against one code path may fail against another

### 4.2 TODO Comments as Decision Placeholders

**Pattern:** TODOs appear in production code without issue linkage.

**Evidence:**
- `rules.py` line 9: `TODO: Add support for date-based rules...`
- `rules.py` line 68: `TODO: Remove in version 1.0.0 after migration...`
- Neither references issues or RFCs
- No tracking mechanism visible

**Inference:** TODOs are **knowledge storage**, not commitments. They're how developers leave notes for their future selves, not how the team coordinates.

### 4.3 Version Numbering as Loose Commitment

**Pattern:** Deprecation timeline referenced in code but version 0.4.1 suggests project is pre-1.0.

**Evidence:**
- Setup.py shows version 0.4.1
- Multiple comments reference "version 1.0.0" for breaking changes
- **Gap:** No changelog documenting what changed in 0.4.0 vs 0.4.1 vs 0.3.x
- **No tags in git visible** to show version history

**Inference:** Version numbers may be **cosmetic** rather than reflecting actual compatibility guarantees. Contributors cannot know if removing something will break existing deployments.

### 4.4 Validator-But-Not-Enforcer Pattern

**Pattern:** Validation functions exist but may not be consistently applied.

**Evidence:**
- `validate_flag_config()` returns **list of errors** (lines 18-51 in validators.py)
- `api.py` calls this and returns 400 if errors exist (line 92-94)
- `core.py` **never calls validation** when loading flags from storage
- Result: File-based config can be invalid; API-based config cannot be

**Inference:** Validation is a **convenience feature for API users** but not a system guarantee. File-based workflows bypass validation entirely.

---

## V. Architectural Inconsistencies

### 5.1 Layered Architecture vs. Reality

**Documented (ARCHITECTURE.md):**
```
Application → Core → Rules/Cache/Validators → Storage
```

**Actual dependency graph:**
- `core.py` imports from: storage, cache, rules, validators
- `rules.py` imports: nothing from project (only hashlib, typing)
- `storage.py` imports: nothing from project
- `cache.py` imports: nothing from project (only time, typing)
- **No dependency inversion**: High-level modules directly instantiate low-level components
- `warm_cache()` in cache.py needs `FeatureFlags` instance (circular dependency implication)

**Implication:** The documented architecture is **descriptive** but not enforced. Contributors could add cross-cutting dependencies without architectural boundaries.

### 5.2 Context vs. Legacy Parameter Interfaces

**Pattern:** The API evolved without fully deprecating old interfaces.

**Evidence:**
- Old interface: `is_enabled(flag_name, user_id)`
- New interface: `is_enabled(flag_name, user_id, context)`
- Both exist simultaneously (core.py, line 40)
- Tests use old interface exclusively (test_core.py)
- Documentation (README.md) shows old interface
- **No migration guide** from old to new

**Inference:** Contributors extending the codebase may not know that **segment targeting requires the new context interface**, not just user_id.

---

## VI. Governance Weaknesses

### 6.1 Undefined Core Team & Authority Gaps

**Weakness:**
- GOVERNANCE.md: "core team of contributors who have demonstrated consistent commitment"
- **No roster**: Who qualifies? What "consistent commitment" looks like?
- **No process**: How do developers join the core team?
- **Result**: Contributors cannot know who to ask for feature approval

### 6.2 Missing Decision Records

**Weakness:**
- No ADR (Architecture Decision Record) or similar mechanism
- Why was MD5 initially chosen for hashing, then SHA256?
- Why is backwards compatibility "indefinite" rather than time-bound?
- Why does the caching layer exist when auto-reload exists?
- **Result**: Decisions become **tribal knowledge** that leaves when people do

### 6.3 Incomplete RFC Process

**Weakness:**
- CONTRIBUTING.md mentions RFC process: "please open an RFC issue first"
- **No RFC template** provided
- **No example RFCs** shown
- **No guidance** on what "strategy changes" requires RFC
- Result: Contributors can't easily propose new strategies

### 6.4 No Deprecation Roadmap

**Weakness:**
- GOVERNANCE.md: "Features must be deprecated for at least one minor version"
- **No changelog** documenting what's deprecated and when removal is planned
- Example: `check_user_segment()` promised for 1.0.0 removal, but project is at 0.4.1 with no removal plan visible
- **Result**: Unclear whether something is truly deprecated or just abandoned

---

## VII. Emerging Friction Points

### 7.1 Cache Invalidation After Updates

**Scenario:** A contributor updates flag configuration via API (or file edit).
- Storage layer changes (storage.py updated)
- **Cache not automatically invalidated** unless `invalidate_cache()` is explicitly called
- Stale values remain for up to 300 seconds
- **No mechanism** to track that updates occurred

**Implicit assumption:** Contributors should understand that calling `save_flag()` requires accompanying `invalidate_cache()`. This is not documented.

### 7.2 Multiple Evaluation Strategies Without Migration Path

**Scenario:** Project has percentage rollout in two implementations (core.py vs rules.py).
- New flag might be defined using `evaluate_percentage_rollout()` from rules.py
- Existing flag uses core.py logic
- Different hashing = different user bucketing for same percentage
- **No migration tool** to unify existing flags

**Implicit assumption:** Contributors should avoid mixing strategies. But this isn't enforced at configuration time.

### 7.3 Segment Targeting Complexity

**Scenario:** New contributor wants to implement segment targeting.
- README shows "segments" in YAML example
- Code shows three different segment evaluation functions
- Tests show zero segment examples
- CONTRIBUTING says "new evaluation methods need RFC"
- **But:** It's unclear if adding a flag using existing segment strategy requires RFC or not

### 7.4 API vs. File-Based Configuration Split Brain

**Scenario:** Production runs with `flags.json` file + auto-reload = ON.
- Operator updates via API: POST to create flag
- File gets updated: `storage.py` writes JSON
- **But:** Does auto-reload see the update immediately? Or is there a race condition?
- Is the API endpoint designed for dynamic configuration or static initialization?

**Implicit assumption:** The API is for server-based deployments; file-based is for single-server. Not documented.

---

## VIII. High-Level Guidelines & Recommendations

### 8.1 Immediate Governance Clarifications Needed

**Define Core Team:**
- Publish roster of core team members
- Create "Maintainer" vs "Contributor" distinction
- Document path to maintainer status

**Create Decision Framework:**
- Establish ADR process for architectural decisions
- Publish RFC template and examples
- Define what "strategy changes" means (new strategy vs. flag update)

**Establish Compatibility Policy:**
- Set explicit end-of-life dates for deprecated features
- Document which versions are actively supported
- Publish deprecation schedule

### 8.2 Architectural Consolidation

**Unify Strategy Evaluation:**
- Consolidate percentage rollout logic (MD5 vs SHA256 decision)
- Move all strategy implementations to `rules.py`
- `core.py` should dispatch to unified interfaces

**Consolidate Segment Logic:**
- Remove redundant functions (`check_user_segment`, `evaluate_segments`)
- Standardize on context-based interface
- Update all tests to use new interface

**Complete API Implementation:**
- Finish POST/DELETE endpoints or remove them
- Add authentication/authorization decision
- Document distributed cache invalidation strategy
- Clarify if API is for initialization or runtime updates

### 8.3 Documentation Corrections

**Update README.md:**
- Show actual field names (use `percentage`, not `rollout_percentage`)
- Document segment targeting with context parameter
- Show rule-based evaluation example
- Add migration guide from legacy user_id to context interface

**Create Configuration Schema:**
- Formal schema (JSON Schema or dataclass) for flag configurations
- Document all required vs. optional fields per strategy
- Show all valid field name aliases (percentage/rollout)

**Create Deployment Guide:**
- Document single-instance vs. distributed deployment patterns
- Explain cache TTL implications
- Explain auto-reload behavior and performance
- Clarify when to use file-based vs. API-based configuration

### 8.4 Testing & Quality Standards

**Establish Test Coverage Baseline:**
- Add segment targeting tests
- Add rule evaluation tests  
- Add API endpoint tests
- Add error condition tests (missing user_id, invalid config, etc.)

**Add Integration Tests:**
- Test cache invalidation flows
- Test auto-reload behavior
- Test API + storage interaction

**Implement CI/CD Checks:**
- Enforce test coverage minimum
- Lint for TODO comments without issues
- Validate that validators are called where needed

### 8.5 Code Organization Standards

**Establish Deprecation Pattern:**
- Use `@deprecated` decorator or DeprecationWarning
- Document removal version in deprecation marker
- Enforce no new code using deprecated features
- Link to migration guide in deprecation message

**Establish Code Review Checklist:**
- Verify no duplicate implementations
- Check that validators are called
- Ensure cache invalidation is handled
- Require backwards compatibility discussion for API changes

### 8.6 Implicit Conventions Should Be Made Explicit

**Create ARCHITECTURE.md Addendum:**
- Document actual vs. idealized architecture
- Explain known technical debt (dual implementations)
- Roadmap for consolidation

**Create DECISION_LOG.md:**
- Why MD5 initially, then SHA256?
- Why infinite backwards compatibility?
- Why cache + auto-reload both exist?
- Timeline for addressing technical debt

**Create CONTRIBUTION_WORKFLOW.md:**
- When to open issue vs. RFC vs. PR
- How to propose new strategy
- Code review process and expectations
- How conflicts between contributors are resolved

---

## IX. Summary of Key Findings

| Pattern | Severity | Impact |
|---------|----------|--------|
| **Parallel strategy implementations** | High | Silent behavior divergence, harder to maintain |
| **Implicit vs. explicit coordination** | High | Friction for new contributors, tribal knowledge |
| **Incomplete API surface** | Medium | Unclear scope, may trap new contributors |
| **Validator-but-not-enforcer** | Medium | Configuration validity depends on access method |
| **Missing deprecation roadmap** | Medium | Deprecated code feels like abandoned code |
| **Dual configuration interfaces** | Medium | Contributes to confusion about context parameter |
| **Cache + auto-reload coexistence** | Low | Works but unclear which to use when |
| **Documentation-code mismatch** | Medium | Field names, examples, capability gaps |

### Core Issue: **The project has outgrown informal coordination mechanisms.**

- Documentation describes an **idealized project** (clear governance, safe defaults, backwards compatibility)
- Code reveals an **emerging project** (multiple valid approaches coexisting, inconsistent interfaces, unfinished features)
- Contributors are likely operating with **different assumptions** about what's correct

The repository would benefit from **explicit decision records** and **finishing in-progress consolidations** more than adding new features.

---

## X. Recommendations Priority Order

1. **IMMEDIATE (Week 1-2):** Create core team roster and RFC template
2. **SHORT-TERM (Month 1):** Consolidate percentage rollout implementations; update README with correct field names
3. **MEDIUM-TERM (Month 2-3):** Finalize API surface (complete or remove); create ADR process
4. **ONGOING:** Maintain decision log; require deprecation markers for all deprecated code; establish test coverage baselines

