# Project Context — Autonomous Swagger Test Generator

This file captures the full context, requirements, constraints, and design decisions
for this project. It is intended to onboard new contributors, resume work after a break,
or export context to any tool or AI assistant.

---

## What This Project Is

A **Python CLI tool** that reads a Swagger/OpenAPI specification file and automatically
generates a complete [Karate](https://github.com/karatelabs/karate) test suite.

- **Input**: A Swagger 2.0 or OpenAPI 3.x file (JSON or YAML)
- **Output**: Karate `.feature` files covering functional, contract, schema, security, and auth tests
- **Execution**: Optionally runs the generated tests via Karate and produces reports
- **No AI**: Pure deterministic code generation from the spec — no LLMs involved

---

## Why This Project Exists

### Problem
Enterprise APIs change frequently. Writing and maintaining test suites manually is:
- Expensive (engineering time)
- Error-prone (tests drift from the actual spec)
- Slow (tests are often written after bugs are found, not before)

### Solution
Treat the **Swagger/OpenAPI spec as the single source of truth**.
Any time the spec changes, re-run the tool → a fresh, complete test suite is generated instantly.

### Why Karate?
- Karate is a widely adopted API testing framework in enterprise Java/Spring environments
- `.feature` files are human-readable (Gherkin syntax)
- Karate has built-in JSON Schema matching via `match`
- No additional test framework setup needed — Karate runs as a standalone JAR
- Karate supports parallel execution and produces HTML/JSON/JUnit reports natively

---

## Key Design Decisions

### 1. No AI / LLM Involvement
Tests are generated **deterministically** from the spec.
- Pros: Reproducible, fast, no API cost, works offline, fully auditable
- Cons: Cannot infer implicit business logic not described in the spec
- Mitigation: Business rules can be explicitly configured in `.swaggertester.yaml`

### 2. Python for Generation, Java (Karate) for Execution
- Python: Best ecosystem for parsing YAML/JSON, templating (Jinja2), CLI tooling
- Karate: Battle-tested enterprise API testing framework, produces standard reports
- The two are decoupled: the Python tool generates `.feature` files; Karate runs them

### 3. Jinja2 Templates for Feature Files
- Templates are user-overridable — teams can customize the output format
- Separates generation logic from rendering logic
- Easy to inspect and modify without changing Python code

### 4. One Feature File Per Tag (Default)
- Swagger tags map to API resource groups (e.g. `users`, `orders`, `products`)
- One `.feature` file per tag keeps files focused and manageable
- Configurable: can generate one file per endpoint or one file for everything

### 5. Static Constraint Extraction Before Generation
- All schema constraints (min/max, pattern, enum, required) are extracted into
  `ParameterConstraint` objects before any test scenario is generated
- This separates "what to test" (validation engine) from "how to write the test" (generator)
- Makes each generator simpler and independently testable

### 6. Exit Codes for CI/CD
- Tool returns non-zero exit codes on failure so CI pipelines fail correctly
- Code 0 = all pass, 1 = test failures, 2 = spec error, 3 = config error, 4 = runtime error

---

## Requirements

### Functional Requirements

| ID | Requirement |
|---|---|
| FR-01 | Parse OpenAPI 2.0 (Swagger) JSON and YAML files |
| FR-02 | Parse OpenAPI 3.0.x and 3.1.x JSON and YAML files |
| FR-03 | Resolve `$ref` references (local file and remote URL) |
| FR-04 | Flatten `allOf`, `oneOf`, `anyOf` schemas |
| FR-05 | Generate functional (happy path) test scenarios |
| FR-06 | Generate contract (response schema match) test scenarios |
| FR-07 | Generate schema validation (boundary/constraint) test scenarios |
| FR-08 | Generate security/fuzz test scenarios |
| FR-09 | Generate authentication test scenarios |
| FR-10 | Write generated tests as Karate `.feature` files |
| FR-11 | Execute generated tests via Karate JAR (optional) |
| FR-12 | Produce HTML, JSON, and JUnit XML reports |
| FR-13 | Support multi-environment configuration (local, staging, prod) |
| FR-14 | Support custom business rule validators via plugin system |
| FR-15 | Support tag-based filtering (include/exclude) |
| FR-16 | Support `--dry-run` mode for preview without writing files |
| FR-17 | Return non-zero exit code on test failure |
| FR-18 | Download Karate JAR automatically on first run |
| FR-19 | Support auth schemes: Bearer, API Key (header/query), OAuth2, Basic |
| FR-20 | Support parallel Karate test execution |

### Non-Functional Requirements

| ID | Requirement |
|---|---|
| NFR-01 | Parse a 1,000-endpoint spec in under 5 seconds |
| NFR-02 | Generated tests must be human-readable (valid Gherkin) |
| NFR-03 | Tool must work offline (after JAR is downloaded) |
| NFR-04 | All modules must have unit test coverage ≥ 80% |
| NFR-05 | Tool must not call any external API during generation phase |
| NFR-06 | Must run on macOS, Linux, and Windows |
| NFR-07 | Must support Python 3.10, 3.11, 3.12 |
| NFR-08 | Must support Java 11, 17, 21 |
| NFR-09 | Configuration must be fully documented with examples |
| NFR-10 | Plugin API must be stable (no breaking changes within major version) |

---

## Constraints

| Constraint | Detail |
|---|---|
| No AI / LLM calls | Generation is purely deterministic from the spec |
| No database | Tool does not persist state; all output is files |
| No web server | CLI-only tool, no HTTP server component |
| Java required at runtime | Only needed when `--run` flag is used; not for generation |
| Karate JAR is external | Downloaded from GitHub Releases, not bundled |
| No test data management | Tool does not seed databases or manage test data lifecycle |

---

## Test Coverage Strategy

### What the Tool Tests

For each API endpoint, the tool generates tests across 5 dimensions:

```
Endpoint: POST /users
│
├── Functional
│   └── Valid request → 201 Created, response fields present
│
├── Contract
│   └── Valid request → Response shape matches spec schema exactly
│
├── Schema Validation
│   ├── email: missing @ → 400
│   ├── age: 17 (below minimum 18) → 400
│   ├── age: 18 (at boundary) → 201
│   ├── name: empty string (violates minLength: 1) → 400
│   ├── name: 256 chars (exceeds maxLength: 255) → 400
│   └── role: "unknown" (not in enum) → 400
│
├── Security
│   ├── name: "' OR 1=1 --" → status != 500
│   ├── name: "<script>alert(1)</script>" → status != 500, not reflected
│   ├── email: 10,000 chars → 400 or 413
│   ├── missing body entirely → 400
│   └── body is null → 400
│
└── Auth
    ├── No Authorization header → 401
    ├── Authorization: Bearer invalid → 401
    └── Authorization: Bearer user_token (needs admin scope) → 403
```

### What the Tool Does NOT Test
- Performance / load testing (out of scope for this tool)
- UI / frontend testing
- Database state assertions (no DB access)
- End-to-end business workflows spanning multiple services
- WebSocket or GraphQL APIs (REST/HTTP only)

---

## Data Models

### Endpoint
```python
@dataclass
class Endpoint:
    path: str                          # e.g. /users/{id}
    method: str                        # GET | POST | PUT | DELETE | PATCH
    operation_id: str                  # e.g. getUserById
    summary: str
    description: str
    tags: list[str]                    # Swagger tags for grouping
    parameters: list[Parameter]        # Path, query, header, cookie params
    request_body: RequestBody | None   # JSON body schema
    responses: dict[str, Response]     # Status code → response schema
    security: list[SecurityRequirement]
    deprecated: bool
```

### Parameter
```python
@dataclass
class Parameter:
    name: str
    location: str                      # path | query | header | cookie
    required: bool
    description: str
    schema: SchemaNode
    example: Any | None
    examples: dict | None
```

### SchemaNode
```python
@dataclass
class SchemaNode:
    type: str                          # string | integer | number | boolean | array | object
    format: str | None                 # date | date-time | email | uuid | uri | ...
    minimum: float | None
    maximum: float | None
    exclusive_minimum: bool
    exclusive_maximum: bool
    min_length: int | None
    max_length: int | None
    pattern: str | None
    enum: list | None
    required: list[str]
    properties: dict[str, SchemaNode]
    items: SchemaNode | None           # For array types
    min_items: int | None
    max_items: int | None
    unique_items: bool
    nullable: bool
    default: Any | None
    example: Any | None
    all_of: list[SchemaNode]
    one_of: list[SchemaNode]
    any_of: list[SchemaNode]
    ref: str | None                    # Original $ref before resolution
```

### Scenario
```python
@dataclass
class Scenario:
    name: str
    test_type: str                     # functional | contract | schema | security | auth
    endpoint: Endpoint
    steps: list[str]                   # Karate Gherkin steps
    is_outline: bool                   # True → Scenario Outline with Examples
    examples: list[dict] | None        # For Scenario Outline tables
    tags: list[str]                    # @functional, @security, etc.
```

---

## Fuzz Payload Library

The following payloads are applied to all string fields in security test generation.
Located in `src/swagger_tester/data/fuzz_payloads.py`.

### SQL Injection
```python
SQL_INJECTION = [
    "' OR 1=1 --",
    "'; DROP TABLE users; --",
    "\" OR \"\"=\"",
    "' UNION SELECT null, null, null --",
    "admin'--",
    "1; SELECT * FROM users",
]
```

### XSS
```python
XSS = [
    "<script>alert(1)</script>",
    "\"><img src=x onerror=alert(1)>",
    "javascript:alert(1)",
    "<svg onload=alert(1)>",
    "';alert(1)//",
]
```

### Path Traversal
```python
PATH_TRAVERSAL = [
    "../../etc/passwd",
    "%2e%2e%2f%2e%2e%2fetc%2fpasswd",
    "..\\..\\windows\\system32\\cmd.exe",
    "%252e%252e%252f",
]
```

### Command Injection
```python
COMMAND_INJECTION = [
    "; ls -la",
    "| cat /etc/passwd",
    "`whoami`",
    "$(id)",
    "& dir",
]
```

### Oversized Inputs
```python
OVERSIZED = [
    "A" * 1000,
    "A" * 10000,
    "A" * 100000,
]
```

### Null / Empty
```python
NULL_INPUTS = [
    None,
    "",
    "null",
    "undefined",
    "\x00",
    "\r\n",
]
```

### Type Confusion
```python
TYPE_CONFUSION = {
    "string": [0, True, [], {}],
    "integer": ["not_a_number", None, [], {}],
    "boolean": ["yes", 0, 1, "true", None],
    "array": ["not_an_array", 0, None, {}],
    "object": ["not_an_object", 0, None, []],
}
```

---

## Configuration Reference

Full list of all supported `.swaggertester.yaml` keys:

```yaml
# Test types to generate
test_types: [functional, contract, schema_validation, security, auth]

# Output
output:
  features_dir: output/features          # Where .feature files are written
  reports_dir: output/reports            # Where reports are written
  report_formats: [html, json, junit]    # Formats to generate
  feature_file_grouping: tag             # tag | endpoint | all-in-one

# Karate
karate:
  jar_path: karate/karate.jar
  jar_version: "1.4.1"                   # Karate version to download
  jar_checksum: "<sha256>"               # SHA-256 of the JAR (verified after download)
  parallel_threads: 4

# Environments
environments:
  <name>:
    base_url: <url>
    auth_token: <token or ${ENV_VAR}>
    headers:
      <Header-Name>: <value>

# Spec validation
validation:
  strict_mode: true                      # Fail on additionalProperties
  fail_on_missing_examples: false        # Warn if no example values in spec
  fail_on_missing_response_schema: true  # Fail if endpoint has no response schema
  fail_on_invalid_spec: true             # Fail if spec is not valid OpenAPI

# Security test config
security:
  sql_injection: true
  xss: true
  path_traversal: true
  command_injection: true
  oversized_inputs: true
  null_injection: true
  type_confusion: true
  crlf_injection: true
  max_payload_length: 10000

# Business rule validators
business_rules:
  - endpoint: "<METHOD> <path>"          # e.g. "POST /users"
    rules:
      - field: <field_name>
        rule: <rule_id>                  # Built-in or custom plugin rule

# Tag overrides
tag_overrides:
  <tag_name>:
    skip: false
    auth_required: true
    auth_header: Authorization
    types: [functional, contract]        # Override test types for this tag

# Custom plugins
plugins:
  - path: <path_to_python_file>

# Template overrides
templates_dir: null                      # Path to custom templates directory
```

---

## File Naming Convention

| File | Pattern |
|---|---|
| Feature files (by tag) | `output/features/<tag>.feature` |
| Feature files (by endpoint) | `output/features/<method>_<path_slug>.feature` |
| HTML report | `output/reports/karate-summary.html` |
| JSON summary | `output/reports/summary.json` |
| JUnit XML | `output/reports/junit.xml` |
| Karate JSON (raw) | `output/reports/karate/` (Karate native output) |

---

## Error Handling Strategy

| Error Type | Behavior |
|---|---|
| Invalid Swagger file (not parseable) | Exit code 2, clear error message |
| `$ref` points to missing file/path | Exit code 2, show broken ref path |
| Remote `$ref` unreachable | Exit code 2 (or warning if `--lenient`) |
| Missing required spec fields | Exit code 2 if `--strict`, warning otherwise |
| Karate JAR download failure | Exit code 4, suggest manual download |
| Java not installed | Exit code 4, show install instructions |
| Karate test failure | Exit code 1 |
| Configuration file invalid | Exit code 3, show validation errors |
| Plugin import error | Exit code 3, show import traceback |

---

## Glossary

| Term | Definition |
|---|---|
| **Swagger** | Informal name for OpenAPI 2.0 specification |
| **OpenAPI** | REST API description standard (versions 2.0, 3.0, 3.1) |
| **Karate** | Open-source API testing framework using Gherkin syntax |
| **Feature file** | A `.feature` file containing Karate/Gherkin test scenarios |
| **Scenario** | A single test case within a feature file |
| **Scenario Outline** | A parameterized scenario with an Examples table |
| **`$ref`** | JSON Pointer used in OpenAPI to reference schema definitions |
| **allOf** | OpenAPI schema combiner: merged schema of all listed schemas |
| **oneOf** | OpenAPI schema combiner: schema must match exactly one |
| **anyOf** | OpenAPI schema combiner: schema must match at least one |
| **Contract test** | Test that verifies API response shape matches its documented schema |
| **Fuzz test** | Test using unexpected/malformed inputs to find edge case failures |
| **Boundary test** | Test using values at or just outside defined min/max limits |
| **Business rule** | Domain-specific validation logic beyond what JSON Schema can express |
| **ParameterConstraint** | Internal model capturing all validation rules for a single parameter |

---

## Open Questions / Future Considerations

| # | Question | Status |
|---|---|---|
| 1 | Should the tool support GraphQL specs? | Out of scope for v1 |
| 2 | Should the tool support Postman Collection import? | Out of scope for v1 |
| 3 | Should the tool support OpenAPI overlays (3.1 feature)? | Investigate for v2 |
| 4 | Should multi-step workflow tests be supported (e.g. create → get → delete)? | Planned for v2 |
| 5 | Should there be a web UI for report viewing? | Optional, low priority |
| 6 | Should there be a watch mode (re-generate on spec file change)? | Nice to have |

---

## Contributor Notes

- All new generators must extend `BaseGenerator` in `src/swagger_tester/generators/base.py`
- All new validators must register via `@register_rule` in `src/swagger_tester/validation/registry.py`
- Feature file templates live in `src/swagger_tester/templates/` — use Jinja2 syntax
- Unit tests for generators must use fixtures from `tests/fixtures/` — do not create inline specs
- Run `pytest tests/unit/` before opening a PR — 80% coverage is the minimum bar
- Use `black` and `ruff` for formatting and linting before committing

---

## Session Log

### 2026-03-21 — Live API Run (Swagger Petstore v3)

**What was done:**
- Fetched a fresh OpenAPI 3.0.4 spec from `https://petstore3.swagger.io/api/v3/openapi.json`
- Saved to `tests/fixtures/petstore_v3_live.json`
- Ran `swagger-tester` against the live spec targeting `https://petstore3.swagger.io/api/v3`
- Generated **678 test scenarios** across 19 endpoints (3 tags: pet, store, user)
- Output: `output/features/pet.feature`, `output/features/store.feature`, `output/features/user.feature`
- Test types used: `functional`, `contract`, `schema`, `security`

**Bugs fixed:**
1. `src/swagger_tester/cli.py:74` — `selected_types` referenced before assignment in `log.debug()` call; moved the debug log line after the variable is defined.
2. `src/swagger_tester/writer/feature_writer.py:48` — `UnicodeEncodeError` caused by surrogate characters injected by fuzz payloads; fixed by adding `errors="replace"` to `write_text()`.

**Spec warnings (23 non-blocking):**
- Most endpoints missing `example` values on path/query parameters (e.g. `petId`, `tags`, `status`)
- Request bodies on `POST /pet` and `PUT /pet` have no example

**Known gap:**
- The petstore run did not use `--run`, so no Karate HTML report was produced for this session.
- Previous petstore Karate reports exist at `output/reports/karate-reports_1774114568496/` (pet, store, user).
- Previous FakeRESTApi Karate reports exist at `output/reports/karate-reports_1774115458540/` (activities, authors, books, coverphotos, users).
