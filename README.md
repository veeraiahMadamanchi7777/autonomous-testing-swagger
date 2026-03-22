# Autonomous Swagger Test Generator

An enterprise-grade Python CLI tool that ingests a Swagger/OpenAPI specification and
autonomously generates, validates, and executes comprehensive [Karate](https://github.com/karatelabs/karate)
test suites — covering functional, contract, schema, security, and custom validation scenarios.

No AI. No manual test writing. Deterministic, spec-driven test generation.

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [System Design](#system-design)
4. [Project Structure](#project-structure)
5. [Installation](#installation)
6. [Configuration](#configuration)
7. [CLI Reference](#cli-reference)
8. [Test Types](#test-types)
   - [Functional Tests](#functional-tests)
   - [Contract Tests](#contract-tests)
   - [Schema Validation Tests](#schema-validation-tests)
   - [Customer / Business Logic Validation](#customer--business-logic-validation)
   - [Security / Fuzz Tests](#security--fuzz-tests)
   - [Authentication Tests](#authentication-tests)
9. [Swagger Parsing](#swagger-parsing)
10. [Validation Engine](#validation-engine)
11. [Template System](#template-system)
12. [Karate Integration](#karate-integration)
13. [Reporting](#reporting)
14. [Test Data Management](#test-data-management)
15. [CI/CD Integration](#cicd-integration)
16. [Extending the Tool](#extending-the-tool)
17. [Development Guide](#development-guide)
18. [Testing](#testing)
19. [Dependencies](#dependencies)
20. [Development Phases](#development-phases)

---

## Overview

### Purpose

Enterprise APIs evolve rapidly. Manual test maintenance is expensive and error-prone.
This tool eliminates both by treating the Swagger/OpenAPI spec as the single source of truth
and generating a complete, runnable Karate test suite automatically on every spec change.

### Goals

- Generate tests from spec with zero manual intervention
- Cover all validation layers: schema, contract, business rules, security
- Integrate into CI/CD pipelines with non-zero exit codes on failure
- Produce machine-readable and human-readable reports
- Support multi-environment execution (dev, staging, prod)
- Be fully extensible via custom validators and generators

### Non-Goals

- Not a mocking/stubbing tool
- Not an API gateway or proxy
- Does not generate application code
- Does not manage test data lifecycle (database seeding)

---

## Architecture

### High-Level Components

```
┌──────────────────────────────────────────────────────────────────────────┐
│                              CLI Layer                                    │
│  swagger-tester <file> --types all --env staging --run --report html     │
└─────────────────────────────────┬────────────────────────────────────────┘
                                  │
              ┌───────────────────▼────────────────────┐
              │           Configuration Manager          │
              │  • .swaggertester.yaml                  │
              │  • Environment profiles                  │
              │  • Per-tag overrides                     │
              └───────────────────┬────────────────────┘
                                  │
              ┌───────────────────▼────────────────────┐
              │             Swagger Parser               │
              │  • OpenAPI 2.0 (Swagger)                │
              │  • OpenAPI 3.0 / 3.1                    │
              │  • $ref resolution (local + remote)     │
              │  • allOf / oneOf / anyOf flattening      │
              │  • discriminator support                 │
              └───────────────────┬────────────────────┘
                                  │
              ┌───────────────────▼────────────────────┐
              │            Endpoint Model               │
              │  Endpoint, Parameter, RequestBody,      │
              │  Response, Schema, SecurityScheme       │
              └──────┬────────────┬────────────┬───────┘
                     │            │            │
          ┌──────────▼──┐  ┌──────▼──┐  ┌─────▼──────────┐
          │  Functional  │  │Contract │  │ Schema / Fuzz  │
          │  Generator   │  │Generator│  │   Generator    │
          └──────┬───────┘  └──────┬──┘  └─────┬──────────┘
                 │                 │             │
          ┌──────▼─────────────────▼─────────────▼──────────┐
          │              Validation Engine                    │
          │  • JSON Schema validator                         │
          │  • Parameter constraint checker                  │
          │  • Business rule evaluator                       │
          │  • Custom validator registry                     │
          └──────────────────────┬───────────────────────────┘
                                 │
          ┌──────────────────────▼───────────────────────────┐
          │              Feature Writer                       │
          │  • Jinja2 template engine                        │
          │  • One .feature file per tag or per endpoint     │
          │  • Background, Scenario, Scenario Outline        │
          └──────────────────────┬───────────────────────────┘
                                 │
          ┌──────────────────────▼───────────────────────────┐
          │              Karate Runner                        │
          │  • Downloads karate.jar if missing               │
          │  • Runs via subprocess                           │
          │  • Parallel execution support                    │
          │  • Environment variable injection                │
          └──────────────────────┬───────────────────────────┘
                                 │
          ┌──────────────────────▼───────────────────────────┐
          │              Report Aggregator                    │
          │  • Parses Karate JSON output                     │
          │  • Generates HTML, JUnit XML, JSON summary       │
          │  • Exit code: 0 = pass, 1 = fail                 │
          └──────────────────────────────────────────────────┘
```

---

## System Design

### Data Flow

```
Input: swagger.json / swagger.yaml
          │
          ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 1: PARSE                                                   │
│  swagger_parser.py                                               │
│  ├── Detect version (2.0 / 3.x)                                 │
│  ├── Load file (JSON or YAML)                                    │
│  ├── Resolve all $ref pointers (local file + remote URL)        │
│  ├── Flatten allOf / oneOf / anyOf schemas                       │
│  └── Build list[Endpoint] internal model                        │
└─────────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 2: VALIDATE SPEC                                           │
│  spec_validator.py                                               │
│  ├── Validate spec is well-formed OpenAPI                       │
│  ├── Warn on missing examples, missing descriptions             │
│  ├── Warn on endpoints with no defined response schemas         │
│  └── Fail fast on invalid spec (configurable)                   │
└─────────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 3: GENERATE TEST SCENARIOS                                 │
│  Per endpoint, per test type:                                    │
│                                                                  │
│  functional.py                                                   │
│  ├── Build valid request from schema + examples                 │
│  ├── Assert expected status code                                 │
│  └── Assert key response fields present                         │
│                                                                  │
│  contract.py                                                     │
│  ├── Call endpoint with valid request                            │
│  ├── Assert response matches defined JSON schema                 │
│  └── Assert required fields, types, enum values                 │
│                                                                  │
│  schema_validation.py                                            │
│  ├── Boundary value tests (min/max, minLength/maxLength)        │
│  ├── Pattern validation tests (regex fields)                    │
│  ├── Format validation (date, date-time, email, uuid)           │
│  └── Enum exhaustion tests                                       │
│                                                                  │
│  security.py                                                     │
│  ├── Missing required fields → expect 4xx                       │
│  ├── SQL injection payloads                                      │
│  ├── XSS payloads                                                │
│  ├── Oversized inputs                                            │
│  ├── Wrong data types                                            │
│  ├── Null values for required fields                            │
│  └── Authentication bypass attempts                             │
│                                                                  │
│  auth.py                                                         │
│  ├── Missing auth header → expect 401                           │
│  ├── Invalid token → expect 401/403                             │
│  └── Insufficient scope → expect 403                            │
└─────────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 4: RENDER FEATURE FILES                                    │
│  feature_writer.py                                               │
│  ├── Load Jinja2 templates                                       │
│  ├── Render one .feature file per tag (or per endpoint)         │
│  └── Write to output/features/                                  │
└─────────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 5: EXECUTE (optional --run flag)                           │
│  karate_runner.py                                                │
│  ├── Verify Java is available                                    │
│  ├── Download karate.jar if missing                              │
│  ├── Inject environment variables (baseUrl, auth tokens)        │
│  ├── Run: java -jar karate.jar output/features/                 │
│  └── Capture exit code and report path                          │
└─────────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 6: REPORT                                                  │
│  report_aggregator.py                                            │
│  ├── Parse Karate JSON results                                   │
│  ├── Generate HTML report                                        │
│  ├── Generate JUnit XML (for CI systems)                        │
│  ├── Print summary to stdout                                     │
│  └── Exit code 0 (all pass) or 1 (any failure)                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
autonomous-sass-tool-planning/
│
├── README.md                                  # This file
├── CONTEXT.md                                 # Project context, decisions, constraints
├── .gitignore
├── pyproject.toml                             # Package config + CLI entrypoint
├── requirements.txt                           # Runtime dependencies
├── requirements-dev.txt                       # Dev/test dependencies
├── .swaggertester.yaml                        # Default tool configuration
│
├── src/
│   └── swagger_tester/
│       ├── __init__.py
│       ├── cli.py                             # CLI entry point (click)
│       ├── config.py                          # Configuration loader + validator
│       │
│       ├── models/
│       │   ├── __init__.py
│       │   ├── endpoint.py                    # Endpoint, Parameter, Response dataclasses
│       │   ├── schema.py                      # SchemaNode, Property, Constraint dataclasses
│       │   └── scenario.py                    # Scenario, Step dataclasses (generator output)
│       │
│       ├── parser/
│       │   ├── __init__.py
│       │   ├── swagger_parser.py              # Entry: detects version, delegates
│       │   ├── openapi2.py                    # OpenAPI 2.0 specific parsing
│       │   ├── openapi3.py                    # OpenAPI 3.x specific parsing
│       │   ├── ref_resolver.py                # $ref resolution (local + remote)
│       │   ├── schema_flattener.py            # allOf/oneOf/anyOf flattening
│       │   └── spec_validator.py              # Validate spec is well-formed
│       │
│       ├── generators/
│       │   ├── __init__.py
│       │   ├── base.py                        # Abstract BaseGenerator
│       │   ├── functional.py                  # Happy path test generator
│       │   ├── contract.py                    # Response schema match generator
│       │   ├── schema_validation.py           # Boundary/constraint/format generators
│       │   ├── security.py                    # Injection, fuzz, negative generators
│       │   └── auth.py                        # Authentication scenario generator
│       │
│       ├── validation/
│       │   ├── __init__.py
│       │   ├── engine.py                      # Validation orchestrator
│       │   ├── json_schema.py                 # JSON Schema draft-07 validator
│       │   ├── parameter_validator.py         # Param constraints: min, max, pattern, enum
│       │   ├── business_rules.py              # Custom business rule evaluator
│       │   ├── format_validator.py            # date, date-time, email, uuid, uri
│       │   └── registry.py                    # Custom validator plugin registry
│       │
│       ├── data/
│       │   ├── __init__.py
│       │   ├── example_builder.py             # Build request examples from schema
│       │   ├── fuzz_payloads.py               # Fuzz/injection payload library
│       │   └── boundary_builder.py            # Min/max/boundary value generator
│       │
│       ├── templates/
│       │   ├── feature.j2                     # Root .feature file template
│       │   ├── background.j2                  # Karate Background block
│       │   ├── functional_scenario.j2         # Functional test scenario
│       │   ├── contract_scenario.j2           # Contract test scenario
│       │   ├── schema_scenario.j2             # Schema validation scenario
│       │   ├── security_scenario.j2           # Security/fuzz scenario
│       │   └── auth_scenario.j2               # Auth test scenario
│       │
│       ├── writer/
│       │   ├── __init__.py
│       │   └── feature_writer.py              # Renders Jinja2 → .feature files
│       │
│       ├── runner/
│       │   ├── __init__.py
│       │   ├── karate_runner.py               # Subprocess: java -jar karate.jar
│       │   └── jar_manager.py                 # Download + verify karate.jar
│       │
│       └── reporter/
│           ├── __init__.py
│           ├── report_aggregator.py           # Parse Karate JSON output
│           ├── html_reporter.py               # Generate HTML report
│           └── junit_reporter.py              # Generate JUnit XML report
│
├── tests/
│   ├── unit/
│   │   ├── test_swagger_parser.py
│   │   ├── test_ref_resolver.py
│   │   ├── test_schema_flattener.py
│   │   ├── test_functional_generator.py
│   │   ├── test_contract_generator.py
│   │   ├── test_schema_validation_generator.py
│   │   ├── test_security_generator.py
│   │   ├── test_auth_generator.py
│   │   ├── test_parameter_validator.py
│   │   ├── test_example_builder.py
│   │   └── test_boundary_builder.py
│   ├── integration/
│   │   ├── test_full_pipeline_v2.py           # Full run with OpenAPI 2.0 spec
│   │   └── test_full_pipeline_v3.py           # Full run with OpenAPI 3.x spec
│   └── fixtures/
│       ├── petstore_v2.json                   # OpenAPI 2.0 PetStore
│       ├── petstore_v3.yaml                   # OpenAPI 3.x PetStore
│       ├── petstore_with_auth.yaml            # Spec with OAuth2 / Bearer security
│       ├── complex_refs.yaml                  # Spec with nested $ref chains
│       └── allof_oneof.yaml                   # Spec with allOf/oneOf schemas
│
├── output/                                    # git-ignored
│   ├── features/                              # Generated .feature files
│   └── reports/                               # Karate HTML/JSON/JUnit reports
│
└── karate/
    ├── karate.jar                             # Downloaded on first run
    └── karate-config.js                       # Global Karate config
```

---

## Installation

### Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | 3.10+ | 3.11+ recommended |
| Java | 11+ | Required to execute Karate |
| pip | latest | `pip install --upgrade pip` |

### Setup

```bash
# Clone the repository
git clone <repo-url>
cd autonomous-sass-tool-planning

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate          # macOS / Linux
venv\Scripts\activate             # Windows

# Install runtime dependencies
pip install -r requirements.txt

# Install dev/test dependencies
pip install -r requirements-dev.txt

# Install CLI tool in editable mode
pip install -e .

# Verify installation
swagger-tester --version
java -version
```

---

## Configuration

### Tool Configuration File (`.swaggertester.yaml`)

Place this file at the project root or pass via `--config`.

```yaml
# .swaggertester.yaml

# Default test types to generate
test_types:
  - functional
  - contract
  - schema_validation
  - security
  - auth

# Output paths
output:
  features_dir: output/features
  reports_dir: output/reports
  report_formats:
    - html
    - json
    - junit

# Karate settings
karate:
  jar_path: karate/karate.jar
  jar_version: "1.4.1"
  parallel_threads: 4

# Environment profiles
environments:
  local:
    base_url: http://localhost:8080
    auth_token: ""
  staging:
    base_url: https://staging.api.example.com
    auth_token: "${STAGING_TOKEN}"          # Resolved from env var
  production:
    base_url: https://api.example.com
    auth_token: "${PROD_TOKEN}"

# Schema validation settings
validation:
  strict_mode: true                          # Fail on additional properties
  fail_on_missing_examples: false            # Warn vs fail when no example in spec
  fail_on_missing_response_schema: true

# Security fuzz payloads
security:
  sql_injection: true
  xss: true
  oversized_inputs: true
  null_injection: true
  type_confusion: true
  path_traversal: true
  max_payload_length: 10000

# Custom business rules (per endpoint)
business_rules:
  - endpoint: "POST /users"
    rules:
      - field: email
        rule: must_be_unique
      - field: age
        rule: must_be_18_or_older
  - endpoint: "POST /orders"
    rules:
      - field: quantity
        rule: must_be_positive_integer
      - field: total
        rule: must_match_line_items

# Tag-level overrides
tag_overrides:
  internal:
    skip: true                               # Skip all endpoints tagged 'internal'
  admin:
    auth_required: true
    auth_header: "X-Admin-Token"

# Feature file organization
feature_file_grouping: tag                   # tag | endpoint | all-in-one
```

### Karate Global Config (`karate/karate-config.js`)

```javascript
function fn() {
  var env = karate.env;
  var config = {
    baseUrl: 'http://localhost:8080'
  };

  if (env === 'staging') {
    config.baseUrl = 'https://staging.api.example.com';
  } else if (env === 'production') {
    config.baseUrl = 'https://api.example.com';
  }

  // Default headers applied to all requests
  karate.configure('headers', {
    'Content-Type': 'application/json',
    'Accept': 'application/json'
  });

  // Default timeout: 10 seconds
  karate.configure('connectTimeout', 10000);
  karate.configure('readTimeout', 10000);

  return config;
}
```

---

## CLI Reference

```
Usage: swagger-tester [OPTIONS] SWAGGER_FILE

  Autonomous Swagger → Karate test generator

Arguments:
  SWAGGER_FILE   Path to swagger.json or swagger.yaml (required)

Options:
  --config PATH          Path to .swaggertester.yaml [default: .swaggertester.yaml]
  --env TEXT             Environment profile: local, staging, production [default: local]
  --types TEXT           Comma-separated: functional,contract,schema,security,auth
                         [default: all]
  --output PATH          Output directory for .feature files [default: output/features]
  --base-url TEXT        Override base URL from spec or config
  --auth-token TEXT      Bearer token to inject into auth scenarios
  --tag TEXT             Only generate for endpoints with this Swagger tag (repeatable)
  --exclude-tag TEXT     Skip endpoints with this tag (repeatable)
  --run                  Execute tests with Karate after generation
  --parallel INT         Number of parallel Karate threads [default: 4]
  --report TEXT          Report formats: html,json,junit [default: html,json]
  --dry-run              Print generated feature content, do not write files
  --strict               Fail if spec has warnings (missing examples, schemas)
  --verbose              Verbose logging
  --version              Show version and exit
  --help                 Show this message and exit
```

### Examples

```bash
# Generate all test types, run locally
swagger-tester api/swagger.json --run

# Run against staging environment
swagger-tester api/swagger.json --env staging --run

# Functional + contract tests only, specific tag
swagger-tester api/swagger.json --types functional,contract --tag users --run

# Security tests with verbose output
swagger-tester api/swagger.json --types security --verbose --run

# Override base URL and inject auth token
swagger-tester api/swagger.json \
  --base-url https://staging.api.example.com \
  --auth-token "$STAGING_TOKEN" \
  --run

# Dry run — preview generated content without writing files
swagger-tester api/swagger.json --dry-run

# Generate reports in all formats
swagger-tester api/swagger.json --run --report html,json,junit

# Exclude internal/admin endpoints
swagger-tester api/swagger.json --exclude-tag internal --exclude-tag admin --run

# Strict mode — fail if spec has issues
swagger-tester api/swagger.json --strict --run
```

---

## Test Types

### Functional Tests

Tests the happy path for each endpoint using valid inputs derived from the spec.

**What is generated:**
- One scenario per endpoint per HTTP method
- Request built from `example` values in the spec, or from schema defaults
- Asserts the documented success status code (200, 201, etc.)
- Asserts key response fields are present and non-null

**Generated example:**

```gherkin
Scenario: GET /users/{id} returns 200 with valid id
  Given path '/users/123'
  And header Authorization = 'Bearer ' + authToken
  When method GET
  Then status 200
  And match response.id == '#number'
  And match response.email == '#string'
  And match response.createdAt == '#string'
```

---

### Contract Tests

Validates that actual API responses conform to the response schema defined in the Swagger spec.

**What is generated:**
- One scenario per endpoint per documented response code
- Uses Karate's `match` assertion with full schema shape
- Validates required fields are present
- Validates field data types match the spec
- Validates enum values are within the defined set

**Generated example:**

```gherkin
Scenario: GET /users/{id} response matches schema contract
  Given path '/users/123'
  When method GET
  Then status 200
  And match response ==
    """
    {
      id: '#number',
      email: '#string',
      name: '#string',
      role: '#? _ == "admin" || _ == "user" || _ == "guest"',
      createdAt: '#string',
      updatedAt: '##string'
    }
    """
```

---

### Schema Validation Tests

Tests boundary conditions, format constraints, and enum rules derived from the JSON Schema
properties in the Swagger spec.

**Rules extracted and tested:**

| JSON Schema Keyword | Test Generated |
|---|---|
| `minimum` / `maximum` | Value at boundary, one below minimum, one above maximum |
| `minLength` / `maxLength` | String at boundary length, one below/above |
| `pattern` | Valid match, invalid match (corrupted regex char) |
| `format: date` | Valid date, invalid format (text), out of range date |
| `format: date-time` | Valid ISO 8601, missing timezone, invalid format |
| `format: email` | Valid email, missing @, missing domain |
| `format: uuid` | Valid UUID v4, malformed UUID, empty string |
| `enum` | Each valid enum value, one invalid value |
| `required` | Each required field omitted individually |
| `minItems` / `maxItems` | Array at boundary size, one below/above |
| `uniqueItems` | Duplicate items when uniqueItems: true |
| `nullable: true` | Null value accepted |
| `nullable: false` | Null value rejected (expect 4xx) |

**Generated example:**

```gherkin
Scenario Outline: POST /users - age field boundary validation
  Given path '/users'
  And request { "name": "Test User", "email": "test@example.com", "age": <age> }
  When method POST
  Then status <expected_status>

  Examples:
    | age | expected_status |
    | 0   | 400             |
    | 17  | 400             |
    | 18  | 201             |
    | 120 | 201             |
    | 121 | 400             |
    | -1  | 400             |
```

---

### Customer / Business Logic Validation

Validates endpoint-specific business rules defined in `.swaggertester.yaml` under `business_rules`.
These rules go beyond JSON Schema and encode domain-specific constraints.

**Supported Built-in Rules:**

| Rule | Description |
|---|---|
| `must_be_unique` | Field value must not already exist (e.g. unique email) |
| `must_be_positive_integer` | Integer must be > 0 |
| `must_be_18_or_older` | Age field >= 18 |
| `must_match_line_items` | Calculated field must equal sum of sub-items |
| `must_not_be_past_date` | Date field must be today or future |
| `must_be_iso_currency_code` | String must be valid ISO 4217 currency code |
| `must_be_valid_country_code` | String must be valid ISO 3166-1 alpha-2 code |
| `must_be_valid_phone` | String must match E.164 phone format |

**Custom Rule Plugin:** Implement `BaseRule` and register in `registry.py` (see [Extending the Tool](#extending-the-tool)).

**Generated example:**

```gherkin
Scenario: POST /users - email must be unique
  # First create user with email
  Given path '/users'
  And request { "name": "User One", "email": "duplicate@example.com" }
  When method POST
  Then status 201

  # Attempt to create second user with same email
  Given path '/users'
  And request { "name": "User Two", "email": "duplicate@example.com" }
  When method POST
  Then status 409
  And match response.error contains 'already exists'
```

---

### Security / Fuzz Tests

Generates adversarial inputs for every parameter and request body field to detect improper
input handling, injection vulnerabilities, and missing validation.

**Payload Categories:**

| Category | Example Payloads |
|---|---|
| SQL Injection | `' OR 1=1 --`, `'; DROP TABLE users; --`, `" OR ""="` |
| XSS | `<script>alert(1)</script>`, `"><img src=x onerror=alert(1)>` |
| Path Traversal | `../../etc/passwd`, `%2e%2e%2f%2e%2e%2fetc%2fpasswd` |
| Command Injection | `; ls -la`, `\| cat /etc/passwd` |
| Oversized Input | 10,000 character string, 100MB payload |
| Null Injection | `null`, `\0`, empty string for required fields |
| Type Confusion | String where int expected, array where string expected |
| Integer Overflow | `9999999999999999999`, `-9999999999999999999` |
| Unicode / Encoding | `\u0000`, RTL override chars, emoji in ID fields |
| CRLF Injection | `\r\n`, `%0d%0a` in header values |

**Expected Behavior Assertions:**
- Status code must not be 500 (server errors indicate unhandled exceptions)
- Response must not expose stack traces or internal paths
- Response must not reflect injected payload verbatim (XSS)

**Generated example:**

```gherkin
Scenario: POST /users - SQL injection in name field
  Given path '/users'
  And request { "name": "' OR 1=1 --", "email": "test@example.com" }
  When method POST
  Then status != 500
  And match response !contains 'stack'
  And match response !contains 'exception'

Scenario: POST /users - oversized name field
  Given path '/users'
  And def bigString = 'A'.repeat(10001)
  And request { "name": bigString, "email": "test@example.com" }
  When method POST
  Then status == 400 || status == 413 || status == 422
```

---

### Authentication Tests

Generates scenarios for every endpoint that has a defined `security` requirement in the spec.

**Scenarios Generated:**

| Scenario | Expected Result |
|---|---|
| No auth header / token | 401 Unauthorized |
| Malformed token (not JWT format) | 401 Unauthorized |
| Expired token | 401 Unauthorized |
| Valid token, insufficient scope/role | 403 Forbidden |
| Valid token, correct scope | Expected success status |
| Token in wrong header (e.g. query param) | 401 Unauthorized |

**Supported Auth Schemes (from spec `securitySchemes`):**

| Scheme | Handling |
|---|---|
| `http: bearer` | Injects `Authorization: Bearer <token>` header |
| `apiKey: header` | Injects custom header e.g. `X-API-Key` |
| `apiKey: query` | Injects query param e.g. `?api_key=` |
| `oauth2` | Uses provided token; tests scope-based 403 |
| `http: basic` | Encodes username:password as Base64 |

**Generated example:**

```gherkin
Scenario: GET /admin/users - returns 401 without auth
  Given path '/admin/users'
  When method GET
  Then status 401

Scenario: GET /admin/users - returns 403 with insufficient scope
  Given path '/admin/users'
  And header Authorization = 'Bearer ' + userToken
  When method GET
  Then status 403

Scenario: GET /admin/users - returns 200 with admin token
  Given path '/admin/users'
  And header Authorization = 'Bearer ' + adminToken
  When method GET
  Then status 200
```

---

## Swagger Parsing

### Supported Spec Features

| Feature | Supported |
|---|---|
| OpenAPI 2.0 (Swagger) | Yes |
| OpenAPI 3.0.x | Yes |
| OpenAPI 3.1.x | Yes |
| JSON format | Yes |
| YAML format | Yes |
| Local `$ref` resolution | Yes |
| Remote `$ref` resolution (URL) | Yes |
| `allOf` schema merging | Yes |
| `oneOf` / `anyOf` (generates tests for each variant) | Yes |
| `discriminator` | Yes |
| `nullable` (OAS 2.x extension) | Yes |
| `x-` vendor extensions | Ignored (warning logged) |
| Path parameters | Yes |
| Query parameters | Yes |
| Header parameters | Yes |
| Cookie parameters | Yes (OAS 3.x) |
| Form data body | Yes |
| JSON body | Yes |
| Multipart / file upload | Partial (generates placeholder scenario) |
| `securitySchemes` | Yes |
| Multiple security schemes per endpoint | Yes |

---

## Validation Engine

The validation engine runs before test generation to analyze the spec and produce
the full set of constraints to test. It does **not** call the API — it statically
analyzes the schema.

### Parameter Constraint Extraction

For every parameter and request body field, the engine extracts:

```python
@dataclass
class ParameterConstraint:
    name: str
    location: str           # path | query | header | body | cookie
    required: bool
    type: str               # string | integer | number | boolean | array | object
    format: str | None      # date | date-time | email | uuid | uri | etc.
    minimum: float | None
    maximum: float | None
    exclusive_minimum: bool
    exclusive_maximum: bool
    min_length: int | None
    max_length: int | None
    pattern: str | None
    enum: list | None
    min_items: int | None
    max_items: int | None
    unique_items: bool
    nullable: bool
    default: Any | None
    example: Any | None
```

### JSON Schema Validation

After the API runs (in `--run` mode), each response body is validated against
the response schema defined in the spec using `jsonschema` (Draft 7).

Validation checks:
- Required fields present
- Field types match
- String formats valid
- Enum values within set
- Numeric values within range
- Array lengths within bounds
- No additional properties (if `additionalProperties: false`)

---

## Template System

All generated Karate `.feature` files are produced from Jinja2 templates
in `src/swagger_tester/templates/`.

### Template Variables Available

| Variable | Type | Description |
|---|---|---|
| `feature_name` | str | e.g. `Users API` |
| `base_url_var` | str | e.g. `baseUrl` |
| `endpoint` | Endpoint | Full endpoint model |
| `scenarios` | list[Scenario] | All scenarios for this feature |
| `background_headers` | dict | Headers injected in Background block |
| `auth_token_var` | str | Variable name for auth token |

### Customizing Templates

Override any template by placing a file with the same name in a local `templates/`
directory and specifying it via config:

```yaml
# .swaggertester.yaml
templates_dir: ./my-templates
```

---

## Karate Integration

### Karate JAR Management

On first run, if `karate/karate.jar` is not present, the tool downloads the
configured version from the Karate GitHub releases. SHA-256 checksum is verified
after download.

```bash
# Force re-download
swagger-tester --download-karate
```

### Running Karate

```bash
java -jar karate/karate.jar \
  output/features/ \
  --output output/reports/ \
  --threads 4 \
  -e staging                          # Environment name → karate-config.js
```

Environment variables injected into the Karate process:

| Variable | Source |
|---|---|
| `KARATE_ENV` | `--env` flag |
| `BASE_URL` | `--base-url` or config |
| `AUTH_TOKEN` | `--auth-token` or env var |
| `ADMIN_TOKEN` | Config or `ADMIN_TOKEN` env var |

---

## Reporting

### Report Types

| Format | File | Use Case |
|---|---|---|
| HTML | `output/reports/karate-summary.html` | Human review |
| JSON | `output/reports/summary.json` | Programmatic consumption |
| JUnit XML | `output/reports/junit.xml` | CI/CD systems (GitHub Actions, Jenkins) |
| stdout | Terminal | Quick feedback |

### JSON Summary Schema

```json
{
  "generated_at": "2026-03-21T10:00:00Z",
  "spec_file": "api/swagger.json",
  "environment": "staging",
  "total_scenarios": 142,
  "passed": 138,
  "failed": 4,
  "skipped": 0,
  "duration_seconds": 18.4,
  "test_types": {
    "functional": { "total": 42, "passed": 42, "failed": 0 },
    "contract": { "total": 42, "passed": 40, "failed": 2 },
    "schema_validation": { "total": 31, "passed": 30, "failed": 1 },
    "security": { "total": 21, "passed": 20, "failed": 1 },
    "auth": { "total": 6, "passed": 6, "failed": 0 }
  },
  "failures": [
    {
      "feature": "output/features/users.feature",
      "scenario": "GET /users/{id} response matches schema contract",
      "error": "$.role: value 'superadmin' not in enum [admin, user, guest]"
    }
  ]
}
```

### Exit Codes

| Code | Meaning |
|---|---|
| 0 | All tests passed |
| 1 | One or more tests failed |
| 2 | Spec parsing error |
| 3 | Configuration error |
| 4 | Karate execution error (Java not found, JAR error) |

---

## Test Data Management

By default, swagger-tester auto-generates test values from your schema (examples, defaults, random values). For customer-centric or enterprise testing, you can inject your own data via a `test-data.yaml` file.

```bash
swagger-tester api/swagger.json --data test-data.yaml
```

### Test Data File Structure

```yaml
# test-data.yaml

# Named, reusable datasets referenced by any endpoint
profiles:
  enterprise_customer:
    name: "Acme Corp"
    email: "qa@acmecorp.com"
    plan: "enterprise"
    seats: 500

  free_user:
    name: "John Doe"
    email: "john@gmail.com"
    plan: "free"
    seats: 1

# Per-endpoint overrides — choose one mode per endpoint
overrides:
  "POST /users":
    profiles: [enterprise_customer, free_user]   # 2 scenarios

  "POST /subscriptions":
    matrix:                                       # 3×2 = 6 scenarios
      plan: [free, pro, enterprise]
      billing_cycle: [monthly, annual]

  "POST /orders":
    rows:                                         # 3 exact scenarios
      - { customer_id: "ACME-001", quantity: 500 }
      - { customer_id: "FREE-042", quantity: 1   }
      - { customer_id: "INTL-001", quantity: 10  }
```

### Three Modes

| Mode | How | Scenarios Generated | Best For |
|---|---|---|---|
| `profiles` | Named complete datasets | One per profile | Customer personas, user types |
| `matrix` | Cartesian product of field values | Product of all value counts | Plan × billing × region combos |
| `rows` | Explicit list of dicts | One per row | Exact business scenarios |

### Generated Output

When test data is provided, swagger-tester generates a **`Scenario Outline`** with a Karate `Examples:` table — each row runs as a separate test with individual pass/fail tracking:

```gherkin
@functional @data-driven
Scenario Outline: POST /users — customer data (4 data rows)
  Given path '/users'
  And request {"name": <name>, "email": <email>, "plan": <plan>, "seats": <seats>}
  When method POST
  Then status >= 200
  And status < 300

  Examples:
    | name              | email              | plan       | seats |
    | Acme Corp         | qa@acmecorp.com    | enterprise | 500   |
    | John Doe          | john@gmail.com     | free       | 1     |
    | A                 | x@y.io             | pro        | 0     |
    | 株式会社テスト     | test@example.jp    | enterprise | 100   |
```

### Value Resolution Priority

When generating test values, swagger-tester uses this priority order:

| Priority | Source | Description |
|---|---|---|
| 1 (highest) | `rows` / `matrix` / `profiles` | Your test-data.yaml |
| 2 | `x-test-value` in spec | Annotated in Swagger field |
| 3 | `example:` in spec | Swagger example value |
| 4 | Schema `default:` | Swagger default value |
| 5 (lowest) | Auto-generated | Random value from schema type/constraints |

---

## CI/CD Integration

### GitHub Actions

```yaml
# .github/workflows/api-tests.yml
name: API Contract Tests

on:
  pull_request:
  push:
    branches: [main]

jobs:
  api-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Set up Java
        uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: "17"

      - name: Install swagger-tester
        run: pip install -e .

      - name: Run API tests
        env:
          STAGING_TOKEN: ${{ secrets.STAGING_TOKEN }}
        run: |
          swagger-tester api/swagger.json \
            --env staging \
            --types functional,contract,schema \
            --report junit,json \
            --run

      - name: Publish Test Report
        uses: mikepenz/action-junit-report@v4
        if: always()
        with:
          report_paths: output/reports/junit.xml
```

### Jenkins

```groovy
stage('API Tests') {
  steps {
    sh '''
      swagger-tester api/swagger.json \
        --env staging \
        --run \
        --report junit,json
    '''
  }
  post {
    always {
      junit 'output/reports/junit.xml'
    }
  }
}
```

---

## Extending the Tool

### Custom Validator Plugin

```python
# my_validators/must_be_positive.py
from swagger_tester.validation.registry import BaseRule, register_rule

@register_rule("must_be_positive_integer")
class MustBePositiveInteger(BaseRule):
    def generate_scenarios(self, endpoint, field) -> list[Scenario]:
        return [
            Scenario(
                name=f"{endpoint.method} {endpoint.path} - {field.name} must be positive",
                steps=[
                    f"Given path '{endpoint.path}'",
                    f"And request {{ \"{field.name}\": -1 }}",
                    f"When method {endpoint.method}",
                    f"Then status 400"
                ]
            )
        ]
```

Register in `.swaggertester.yaml`:

```yaml
plugins:
  - path: my_validators/must_be_positive.py
```

### Custom Generator

Extend `BaseGenerator` to add entirely new test types:

```python
from swagger_tester.generators.base import BaseGenerator

class PerformanceGenerator(BaseGenerator):
    def generate(self, endpoint) -> list[Scenario]:
        # Return performance/load test scenarios
        ...
```

---

## Development Guide

### Running Locally

```bash
# Install in editable mode
pip install -e .

# Generate tests from a local spec (no execution)
swagger-tester tests/fixtures/petstore_v2.json --dry-run

# Generate + run against local server
swagger-tester tests/fixtures/petstore_v2.json --base-url http://localhost:8080 --run
```

### Code Style

```bash
# Format
black src/ tests/

# Lint
ruff check src/ tests/

# Type check
mypy src/
```

---

## Testing

```bash
# Run all unit tests
pytest tests/unit/ -v

# Run with coverage report
pytest tests/unit/ --cov=src/swagger_tester --cov-report=html

# Run integration tests (requires running API)
pytest tests/integration/ -v

# Run specific test file
pytest tests/unit/test_swagger_parser.py -v
```

---

## Dependencies

### Runtime

| Package | Version | Purpose |
|---|---|---|
| `click` | ^8.0 | CLI framework |
| `pyyaml` | ^6.0 | Parse YAML Swagger files |
| `jsonschema` | ^4.0 | JSON Schema validation (Draft 7) |
| `jinja2` | ^3.0 | Template engine for .feature files |
| `requests` | ^2.0 | Download Karate JAR |
| `rich` | ^13.0 | Terminal output formatting |
| `pydantic` | ^2.0 | Configuration model validation |

### Dev / Test

| Package | Purpose |
|---|---|
| `pytest` | Test runner |
| `pytest-cov` | Coverage reporting |
| `black` | Code formatter |
| `ruff` | Linter |
| `mypy` | Static type checker |

### System

| Requirement | Purpose |
|---|---|
| Java 11+ | Karate test execution |

---

## Development Phases

- [x] Project structure and documentation
- [ ] **Phase 1** — Swagger parser (OpenAPI 2.0 + 3.x, `$ref` resolution, `allOf`/`oneOf` flattening)
- [ ] **Phase 2** — Endpoint model and validation engine (constraint extraction, format checks)
- [ ] **Phase 3** — Generators (functional, contract, schema validation, security, auth)
- [ ] **Phase 4** — Jinja2 template system + feature writer
- [ ] **Phase 5** — CLI (`click`) + configuration loader
- [ ] **Phase 6** — Karate runner + JAR manager
- [ ] **Phase 7** — Report aggregator (HTML, JSON, JUnit XML)
- [ ] **Phase 8** — Custom validator plugin registry
- [ ] **Phase 9** — CI/CD integration + documentation

---

## License

MIT
