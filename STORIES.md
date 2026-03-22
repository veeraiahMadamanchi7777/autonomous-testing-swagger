# Story Board — Autonomous Swagger Test Generator
**Role:** Product Manager
**Project:** Autonomous Swagger → Karate Test Generator
**Version:** 1.0
**Last Updated:** 2026-03-21

---

## Legend

| Symbol | Meaning |
|---|---|
| 🟢 | Ready to start |
| 🔵 | In progress |
| ✅ | Done |
| 🔴 | Blocked |
| ⬜ | Not started |
| `S` | Small (1–2 hrs) |
| `M` | Medium (3–5 hrs) |
| `L` | Large (1 day) |
| `XL` | X-Large (2+ days) |

---

## Epics Overview

| # | Epic | Description | Status |
|---|---|---|---|
| E-01 | Project Setup | Repo structure, environment, tooling | ✅ |
| E-02 | Swagger Parser | Parse OpenAPI 2.0 + 3.x, resolve refs | ⬜ |
| E-03 | Endpoint Model | Internal data model for endpoints | ⬜ |
| E-04 | Validation Engine | Extract constraints from schema | ⬜ |
| E-05 | Functional Generator | Happy path test generation | ⬜ |
| E-06 | Contract Generator | Response schema match generation | ⬜ |
| E-07 | Schema Validation Generator | Boundary, format, enum test generation | ⬜ |
| E-08 | Security Generator | Fuzz, injection, negative test generation | ⬜ |
| E-09 | Auth Generator | Authentication test generation | ⬜ |
| E-10 | Template System | Jinja2 templates for .feature files | ⬜ |
| E-11 | Feature Writer | Render templates → write .feature files | ⬜ |
| E-12 | CLI | Click-based command-line interface | ⬜ |
| E-13 | Configuration | .swaggertester.yaml loader + validator | ⬜ |
| E-14 | Karate Runner | Execute Karate JAR via subprocess | ⬜ |
| E-15 | Reporting | HTML, JSON, JUnit XML reports | ⬜ |
| E-16 | Plugin System | Custom validator + generator plugins | ⬜ |
| E-17 | CI/CD Integration | GitHub Actions workflow + docs | ⬜ |

---

---

## E-01 · Project Setup

> As a developer, I want the project scaffolded and ready to develop so I can start building immediately.

**Goal:** Working repo structure, virtual env, tooling, and packaging configured.

---

### STR-001 · Initialize project structure
**Size:** `M` | **Status:** ✅

**Story:**
As a developer, I want the folder structure created so every component has a home.

**Acceptance Criteria:**
- [ ] All directories from project structure in README exist
- [ ] All `__init__.py` files created
- [ ] `src/swagger_tester/` is the main package
- [ ] `tests/unit/` and `tests/fixtures/` exist

**Tasks:**
- [x] Create `src/swagger_tester/` package tree
- [x] Create `tests/unit/` and `tests/fixtures/`
- [x] Create `output/features/` and `output/reports/`
- [x] Create `karate/` directory
- [x] Add `.gitignore` (ignore `venv/`, `output/`, `*.jar`, `__pycache__`)

---

### STR-002 · Configure packaging and CLI entrypoint
**Size:** `S` | **Status:** ⬜

**Story:**
As a developer, I want `pip install -e .` to work and expose the `swagger-tester` CLI command.

**Acceptance Criteria:**
- [ ] `pyproject.toml` defines package metadata
- [ ] `pyproject.toml` defines `[project.scripts]` with `swagger-tester = swagger_tester.cli:main`
- [ ] Running `pip install -e .` succeeds
- [ ] Running `swagger-tester --help` prints usage without error

**Tasks:**
- [ ] Write `pyproject.toml` with name, version, dependencies, scripts
- [ ] Write `requirements.txt` (click, pyyaml, jsonschema, jinja2, requests, rich, pydantic)
- [ ] Write `requirements-dev.txt` (pytest, pytest-cov, black, ruff, mypy)
- [ ] Verify `pip install -e .` installs cleanly in venv

---

### STR-003 · Add sample Swagger fixtures
**Size:** `S` | **Status:** ⬜

**Story:**
As a developer, I want sample Swagger/OpenAPI files available so all tests and manual runs have real data to work with.

**Acceptance Criteria:**
- [ ] `tests/fixtures/petstore_v2.json` exists (OpenAPI 2.0 PetStore)
- [ ] `tests/fixtures/petstore_v3.yaml` exists (OpenAPI 3.x PetStore)
- [ ] `tests/fixtures/petstore_with_auth.yaml` exists (spec with Bearer + OAuth2 security)
- [ ] `tests/fixtures/complex_refs.yaml` exists (spec with nested `$ref` chains)
- [ ] `tests/fixtures/allof_oneof.yaml` exists (spec with `allOf`/`oneOf` schemas)

**Tasks:**
- [ ] Download PetStore v2 JSON from official OpenAPI repo
- [ ] Download PetStore v3 YAML from official OpenAPI repo
- [ ] Craft `petstore_with_auth.yaml` with `securitySchemes` (Bearer + OAuth2 scopes)
- [ ] Craft `complex_refs.yaml` with 3-level `$ref` chains
- [ ] Craft `allof_oneof.yaml` with `allOf` merge and `oneOf` variants

---

---

## E-02 · Swagger Parser

> As the tool, I need to read any valid Swagger/OpenAPI file and produce a normalized internal representation so generators can work without caring about spec version or format.

**Goal:** Reliable, version-agnostic parser that handles all real-world OpenAPI edge cases.

---

### STR-004 · Detect and load spec file
**Size:** `S` | **Status:** ⬜

**Story:**
As a user, I want to pass any `.json` or `.yaml` file and have the tool load it correctly without me specifying the format.

**Acceptance Criteria:**
- [ ] Tool auto-detects JSON vs YAML by file extension and content
- [ ] Both `.json` and `.yaml` / `.yml` extensions supported
- [ ] Clear error message if file does not exist
- [ ] Clear error message if file is not valid JSON or YAML
- [ ] OpenAPI version detected from `swagger: "2.0"` or `openapi: "3.x.x"` field
- [ ] Clear error if version is not 2.0 or 3.x

**Tasks:**
- [ ] Write `swagger_parser.py:load_file(path)` — reads and parses JSON/YAML
- [ ] Write `swagger_parser.py:detect_version(raw_spec)` — returns `"2.0"` or `"3.x"`
- [ ] Handle `FileNotFoundError`, `json.JSONDecodeError`, `yaml.YAMLError` with user-friendly messages
- [ ] Write unit tests: valid JSON, valid YAML, missing file, invalid JSON, invalid YAML

---

### STR-005 · Resolve `$ref` references
**Size:** `L` | **Status:** ⬜

**Story:**
As the parser, I need to follow and resolve all `$ref` pointers so downstream components work with complete, inline schemas instead of references.

**Acceptance Criteria:**
- [ ] Local `$ref` (e.g. `#/definitions/User`) resolved correctly
- [ ] File `$ref` (e.g. `./models/user.yaml`) resolved correctly
- [ ] Remote `$ref` (e.g. `https://...`) resolved with HTTP GET
- [ ] Circular `$ref` detected and handled without infinite loop
- [ ] Nested `$ref` chains (A → B → C) fully resolved
- [ ] Error raised if `$ref` target does not exist

**Tasks:**
- [ ] Write `ref_resolver.py:resolve(spec, base_path)` — recursively resolves all refs
- [ ] Implement local JSON Pointer resolution (`#/definitions/X`)
- [ ] Implement relative file path resolution (`./models/X.yaml`)
- [ ] Implement remote URL resolution (`https://...`) using `requests`
- [ ] Implement circular reference detection using a visited set
- [ ] Write unit tests: local ref, nested ref, circular ref, missing ref, remote ref (mocked)

---

### STR-006 · Parse OpenAPI 2.0 endpoints
**Size:** `L` | **Status:** ⬜

**Story:**
As the parser, I need to extract all endpoint definitions from an OpenAPI 2.0 spec into `Endpoint` objects.

**Acceptance Criteria:**
- [ ] All paths and HTTP methods extracted
- [ ] Path parameters extracted with schema
- [ ] Query parameters extracted with schema
- [ ] Header parameters extracted with schema
- [ ] Body parameter extracted with schema (OpenAPI 2.0 `in: body`)
- [ ] `formData` parameters extracted
- [ ] Response schemas extracted per status code
- [ ] Security requirements extracted per operation
- [ ] Tags extracted per operation
- [ ] `operationId` extracted (generated if missing)
- [ ] `deprecated` flag extracted

**Tasks:**
- [ ] Write `openapi2.py:parse(spec)` → `list[Endpoint]`
- [ ] Implement path + method iteration
- [ ] Implement parameter extraction for each location type
- [ ] Implement response schema extraction
- [ ] Implement security requirement extraction
- [ ] Generate stable `operationId` if missing (method + path slug)
- [ ] Write unit tests for each parameter type using PetStore v2 fixture

---

### STR-007 · Parse OpenAPI 3.x endpoints
**Size:** `L` | **Status:** ⬜

**Story:**
As the parser, I need to extract all endpoint definitions from an OpenAPI 3.x spec into `Endpoint` objects.

**Acceptance Criteria:**
- [ ] All paths and HTTP methods extracted
- [ ] Path, query, header, cookie parameters extracted
- [ ] `requestBody` with `application/json` content extracted
- [ ] `requestBody` with `multipart/form-data` flagged as partial support
- [ ] Response schemas extracted per status code and content type
- [ ] Security requirements extracted per operation and globally
- [ ] `servers` list parsed for base URL
- [ ] Tags extracted per operation

**Tasks:**
- [ ] Write `openapi3.py:parse(spec)` → `list[Endpoint]`
- [ ] Implement `requestBody` extraction (JSON + form data)
- [ ] Implement `servers` base URL extraction
- [ ] Implement cookie parameter extraction
- [ ] Handle global `security` array (applies to all endpoints unless overridden)
- [ ] Write unit tests using PetStore v3 fixture

---

### STR-008 · Flatten `allOf` / `oneOf` / `anyOf`
**Size:** `M` | **Status:** ⬜

**Story:**
As the parser, I need to flatten composite schemas (`allOf`, `oneOf`, `anyOf`) into concrete schemas so generators can iterate over properties directly.

**Acceptance Criteria:**
- [ ] `allOf`: schemas merged into single flat schema (properties union)
- [ ] `oneOf`: each variant kept as separate schema option (generates tests per variant)
- [ ] `anyOf`: each variant kept as separate schema option
- [ ] `discriminator` field used to label `oneOf`/`anyOf` variants when present
- [ ] Nested `allOf` within `allOf` fully flattened
- [ ] Conflicting properties in `allOf` detected and warned

**Tasks:**
- [ ] Write `schema_flattener.py:flatten_all_of(schemas)` → merged SchemaNode
- [ ] Write `schema_flattener.py:expand_one_of(schemas)` → list[SchemaNode]
- [ ] Write `schema_flattener.py:expand_any_of(schemas)` → list[SchemaNode]
- [ ] Handle `discriminator` mapping
- [ ] Write unit tests using `allof_oneof.yaml` fixture

---

### STR-009 · Validate spec quality
**Size:** `S` | **Status:** ⬜

**Story:**
As a user running in `--strict` mode, I want the tool to warn me about spec quality issues so I can improve the spec before test generation.

**Acceptance Criteria:**
- [ ] Warning logged when endpoint has no `operationId`
- [ ] Warning logged when parameter has no `example` or `default`
- [ ] Warning logged when response has no defined schema
- [ ] Warning logged when endpoint has no `tags`
- [ ] In `--strict` mode, warnings become errors and tool exits with code 2

**Tasks:**
- [ ] Write `spec_validator.py:validate(endpoints, strict=False)` → list[Warning]
- [ ] Implement each warning check
- [ ] Print warnings as formatted table using `rich`
- [ ] Exit with code 2 in strict mode if warnings found
- [ ] Write unit tests for each warning condition

---

---

## E-03 · Endpoint Model

> As the tool, I need a clean, typed internal representation of every endpoint so all generators work from the same data structure.

---

### STR-010 · Define Endpoint and Parameter dataclasses
**Size:** `M` | **Status:** ⬜

**Story:**
As a developer, I want typed dataclasses for all parsed spec data so generators can access spec information with type safety and autocomplete.

**Acceptance Criteria:**
- [ ] `Endpoint` dataclass defined with all fields from Context doc
- [ ] `Parameter` dataclass defined
- [ ] `RequestBody` dataclass defined
- [ ] `Response` dataclass defined
- [ ] `SecurityRequirement` dataclass defined
- [ ] `SchemaNode` dataclass defined with all JSON Schema fields
- [ ] All fields have type annotations
- [ ] Dataclasses are frozen (immutable) where appropriate

**Tasks:**
- [ ] Write `models/endpoint.py` with `Endpoint`, `Parameter`, `RequestBody`, `Response`, `SecurityRequirement`
- [ ] Write `models/schema.py` with `SchemaNode`, `Property`, `Constraint`
- [ ] Write `models/scenario.py` with `Scenario`, `Step`
- [ ] Add `__repr__` and `__eq__` to key models
- [ ] Write unit tests: construction, equality, repr

---

---

## E-04 · Validation Engine

> As the generator, I need all constraints for every parameter pre-extracted so I can produce the right test scenarios without re-parsing the schema in every generator.

---

### STR-011 · Extract parameter constraints
**Size:** `M` | **Status:** ⬜

**Story:**
As the validation engine, I need to read a `SchemaNode` and produce a flat list of `ParameterConstraint` objects so generators can iterate and produce test scenarios.

**Acceptance Criteria:**
- [ ] `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum` extracted
- [ ] `minLength`, `maxLength` extracted
- [ ] `pattern` extracted
- [ ] `format` extracted (date, date-time, email, uuid, uri)
- [ ] `enum` values extracted
- [ ] `required` list extracted from object schemas
- [ ] `minItems`, `maxItems`, `uniqueItems` extracted from array schemas
- [ ] `nullable` extracted
- [ ] `default` and `example` extracted

**Tasks:**
- [ ] Write `validation/parameter_validator.py:extract_constraints(schema)` → `ParameterConstraint`
- [ ] Handle nested object schemas (extract constraints for each property)
- [ ] Handle array item schemas
- [ ] Write unit tests for each constraint type

---

### STR-012 · Format validator
**Size:** `M` | **Status:** ⬜

**Story:**
As the schema validation generator, I need a library of valid and invalid examples for each OpenAPI `format` type so I can generate realistic test inputs.

**Acceptance Criteria:**
- [ ] `date`: valid example `"2026-01-15"`, invalid `"not-a-date"`, out-of-range `"2026-13-45"`
- [ ] `date-time`: valid ISO 8601 with TZ, missing TZ, invalid format
- [ ] `email`: valid, missing `@`, missing domain, empty string
- [ ] `uuid`: valid UUID v4, malformed (wrong length), empty string
- [ ] `uri`: valid URL, missing scheme, plain text
- [ ] `int32` / `int64`: within range, overflow values
- [ ] `float` / `double`: valid, NaN string, Infinity string

**Tasks:**
- [ ] Write `validation/format_validator.py` with `VALID_EXAMPLES` and `INVALID_EXAMPLES` dicts keyed by format
- [ ] Cover all formats listed above
- [ ] Write unit tests asserting correct examples per format

---

### STR-013 · Business rule evaluator
**Size:** `L` | **Status:** ⬜

**Story:**
As a QA engineer, I want to define custom business rules in config so the tool generates tests for domain-specific constraints that are not expressible in JSON Schema.

**Acceptance Criteria:**
- [ ] Built-in rules: `must_be_unique`, `must_be_positive_integer`, `must_be_18_or_older`, `must_match_line_items`, `must_not_be_past_date`, `must_be_iso_currency_code`, `must_be_valid_country_code`, `must_be_valid_phone`
- [ ] Rules loaded from `business_rules` section of `.swaggertester.yaml`
- [ ] Each rule generates at least one passing and one failing scenario
- [ ] Unknown rule ID logs a warning and skips (does not crash)

**Tasks:**
- [ ] Write `validation/business_rules.py` with each built-in rule as a class
- [ ] Write `validation/engine.py:apply_rules(endpoint, rules_config)` → list[Scenario]
- [ ] Write unit tests for each built-in rule
- [ ] Write unit test for unknown rule ID handling

---

---

## E-05 · Functional Generator

> As a QA engineer, I want happy path tests generated for every endpoint so I know the API works correctly for valid inputs.

---

### STR-014 · Build valid request examples from schema
**Size:** `M` | **Status:** ⬜

**Story:**
As the functional generator, I need to construct a valid request body or parameter set for any endpoint so I can build a realistic happy path scenario.

**Acceptance Criteria:**
- [ ] If spec has `example` at field level → use it
- [ ] If spec has `examples` at operation level → use first one
- [ ] If no example: use `default` value if present
- [ ] If no default: generate a sensible value from type + format + constraints
  - `string` → `"example_string"` (or `"test@example.com"` for email format)
  - `integer` → `1` (or `minimum` value if defined)
  - `number` → `1.0`
  - `boolean` → `true`
  - `array` → single-element array with valid item
  - `object` → recurse for each required property
- [ ] Path parameters filled with valid example values
- [ ] Query parameters included if required

**Tasks:**
- [ ] Write `data/example_builder.py:build_example(schema)` → `Any`
- [ ] Implement type-based default generation per type
- [ ] Implement format-aware generation (email, uuid, date, etc.)
- [ ] Implement recursive object building
- [ ] Implement path parameter substitution
- [ ] Write unit tests: each type, each format, nested object, array

---

### STR-015 · Generate functional scenarios
**Size:** `M` | **Status:** ⬜

**Story:**
As a QA engineer, I want one happy path scenario generated per endpoint so I can verify the API's basic contract.

**Acceptance Criteria:**
- [ ] One `Scenario` generated per endpoint + HTTP method
- [ ] Scenario name format: `{METHOD} {path} returns {status_code} with valid payload`
- [ ] Path params substituted with example values
- [ ] Query params included if required
- [ ] Request body included for POST/PUT/PATCH
- [ ] `Authorization` header included if endpoint has security requirement
- [ ] Assert expected success status code (200, 201, 204, etc.)
- [ ] Assert top-level response fields are non-null (for non-204 responses)
- [ ] Scenario tagged `@functional`

**Tasks:**
- [ ] Write `generators/functional.py:FunctionalGenerator.generate(endpoint)` → `list[Scenario]`
- [ ] Use `example_builder.py` for request construction
- [ ] Use first documented success response code as expected status
- [ ] Generate field presence assertions for required response fields
- [ ] Write unit tests using PetStore fixtures (GET /pets, POST /pets, DELETE /pets/{id})

---

---

## E-06 · Contract Generator

> As an API consumer, I want contract tests generated so I know the API response shape hasn't changed in a way that would break my integration.

---

### STR-016 · Generate contract scenarios
**Size:** `M` | **Status:** ⬜

**Story:**
As a QA engineer, I want contract tests that validate the full response schema shape so API changes that break consumers are caught immediately.

**Acceptance Criteria:**
- [ ] One `Scenario` per endpoint per documented response status code
- [ ] Scenario uses Karate `match response == { ... }` syntax
- [ ] Each required field in the schema mapped to a Karate type matcher
  - `string` → `'#string'`
  - `integer` → `'#number'`
  - `boolean` → `'#boolean'`
  - `array` → `'#array'`
  - `object` → recursive inline object
  - `enum` → `'#? _ == "val1" || _ == "val2"'`
  - `nullable: true` field → `'##string'` (optional with hash-hash)
- [ ] Scenario tagged `@contract`
- [ ] Handles `oneOf`/`anyOf` by generating one scenario per variant

**Tasks:**
- [ ] Write `generators/contract.py:ContractGenerator.generate(endpoint)` → `list[Scenario]`
- [ ] Write `contract.py:_schema_to_karate_matcher(schema)` → string
- [ ] Handle nullable with `##type` syntax
- [ ] Handle enum with `#? _ == ...` syntax
- [ ] Handle nested objects recursively
- [ ] Handle `oneOf` / `anyOf` variants
- [ ] Write unit tests for each type mapping and for nested schemas

---

---

## E-07 · Schema Validation Generator

> As a QA engineer, I want boundary and constraint tests generated so the API correctly rejects inputs that violate the spec's defined rules.

---

### STR-017 · Generate boundary value scenarios
**Size:** `L` | **Status:** ⬜

**Story:**
As a QA engineer, I want tests at and just outside every `minimum`/`maximum`/`minLength`/`maxLength` boundary so the API's validation is confirmed to be precise.

**Acceptance Criteria:**
- [ ] For `minimum: N` → test N (valid), N-1 (invalid → 400)
- [ ] For `maximum: N` → test N (valid), N+1 (invalid → 400)
- [ ] For `exclusiveMinimum: N` → test N+1 (valid), N (invalid → 400)
- [ ] For `exclusiveMaximum: N` → test N-1 (valid), N (invalid → 400)
- [ ] For `minLength: N` → test N chars (valid), N-1 chars (invalid → 400)
- [ ] For `maxLength: N` → test N chars (valid), N+1 chars (invalid → 400)
- [ ] Uses `Scenario Outline` with `Examples` table when multiple boundary values
- [ ] Scenarios tagged `@schema`

**Tasks:**
- [ ] Write `data/boundary_builder.py:build_boundary_cases(constraint)` → list[dict]
- [ ] Write `generators/schema_validation.py:SchemaValidationGenerator.generate(endpoint)` → `list[Scenario]`
- [ ] Implement Scenario Outline rendering for boundary tables
- [ ] Write unit tests: each boundary type with expected valid/invalid cases

---

### STR-018 · Generate format validation scenarios
**Size:** `M` | **Status:** ⬜

**Story:**
As a QA engineer, I want format validation tests (email, date, UUID, etc.) so the API correctly rejects malformed values.

**Acceptance Criteria:**
- [ ] For each field with a `format` keyword → one valid scenario + one invalid scenario per bad format example
- [ ] Uses `format_validator.py` `INVALID_EXAMPLES` as test inputs
- [ ] Invalid format → expect 400 or 422
- [ ] Scenarios tagged `@schema`

**Tasks:**
- [ ] Extend `SchemaValidationGenerator` to iterate format constraints
- [ ] Generate scenario per invalid format example from `format_validator.py`
- [ ] Write unit tests for each format type

---

### STR-019 · Generate enum and required field scenarios
**Size:** `M` | **Status:** ⬜

**Story:**
As a QA engineer, I want enum and required field tests so the API rejects unknown enum values and missing required fields.

**Acceptance Criteria:**
- [ ] For each `enum` field → one scenario with an invalid value (`"INVALID_VALUE"`) → expect 400
- [ ] For each `required` field → one scenario with that field omitted → expect 400
- [ ] Required field omission tests one field at a time (not all missing at once)
- [ ] Scenarios tagged `@schema`

**Tasks:**
- [ ] Extend `SchemaValidationGenerator` with `_generate_enum_cases` and `_generate_required_cases`
- [ ] Ensure only one required field is removed per scenario (others remain valid)
- [ ] Write unit tests: enum scenario, each required field scenario

---

---

## E-08 · Security Generator

> As a security engineer, I want adversarial input tests generated for every field so the API is tested against injection attacks, oversized inputs, and malformed data.

---

### STR-020 · Build fuzz payload library
**Size:** `S` | **Status:** ⬜

**Story:**
As the security generator, I need a library of adversarial payloads organized by attack category so I can select the right payloads per field type.

**Acceptance Criteria:**
- [ ] `SQL_INJECTION`: minimum 5 payloads
- [ ] `XSS`: minimum 5 payloads
- [ ] `PATH_TRAVERSAL`: minimum 4 payloads
- [ ] `COMMAND_INJECTION`: minimum 4 payloads
- [ ] `OVERSIZED`: strings of 1k, 10k, 100k characters
- [ ] `NULL_INPUTS`: null, empty string, `"null"`, `"\x00"`
- [ ] `TYPE_CONFUSION`: per type, wrong-type values
- [ ] `INTEGER_OVERFLOW`: max int, min int, float as int
- [ ] `UNICODE`: null byte, RTL override, emoji
- [ ] `CRLF`: `\r\n`, `%0d%0a`

**Tasks:**
- [ ] Write `data/fuzz_payloads.py` with all payload categories as module-level constants
- [ ] Organize payloads into categories as shown in CONTEXT.md
- [ ] Write unit test that asserts each category has the minimum required payloads

---

### STR-021 · Generate injection and fuzz scenarios
**Size:** `L` | **Status:** ⬜

**Story:**
As a security engineer, I want injection and fuzz scenarios for every string field in every endpoint so vulnerabilities are caught before production.

**Acceptance Criteria:**
- [ ] SQL injection payloads applied to all `string` fields → `status != 500`
- [ ] XSS payloads applied to all `string` fields → `status != 500` AND response does not reflect payload verbatim
- [ ] Path traversal payloads applied to path and query string params → `status != 500`
- [ ] Command injection payloads applied to string fields → `status != 500`
- [ ] Oversized inputs applied to all `string` fields → `status == 400 or 413`
- [ ] Null inputs applied to all required fields → `status == 400`
- [ ] Type confusion applied to each field (wrong type) → `status == 400 or 422`
- [ ] Response must not contain `stack`, `exception`, `traceback` (no leak)
- [ ] Scenarios tagged `@security`

**Tasks:**
- [ ] Write `generators/security.py:SecurityGenerator.generate(endpoint)` → `list[Scenario]`
- [ ] Implement `_injection_scenarios(field, payloads)` for string fields
- [ ] Implement `_type_confusion_scenarios(field)` for each field type
- [ ] Implement `_null_scenarios(required_fields)` for required fields
- [ ] Assert no server error and no stack trace in response
- [ ] Write unit tests with a multi-field POST endpoint

---

---

## E-09 · Auth Generator

> As a security engineer, I want authentication tests generated for every secured endpoint so missing or invalid tokens are correctly rejected.

---

### STR-022 · Generate auth scenarios
**Size:** `M` | **Status:** ⬜

**Story:**
As a security engineer, I want auth tests for every endpoint with a defined `security` requirement so the API correctly enforces authentication and authorization.

**Acceptance Criteria:**
- [ ] No auth header → expect 401
- [ ] Malformed token (random string) → expect 401
- [ ] Valid token, insufficient scope → expect 403 (only when scopes defined in spec)
- [ ] Valid token, correct scope → expect success status code
- [ ] Scenarios only generated for endpoints with `security` defined
- [ ] Supports Bearer, API Key (header + query), Basic auth schemes
- [ ] Scenarios tagged `@auth`

**Tasks:**
- [ ] Write `generators/auth.py:AuthGenerator.generate(endpoint)` → `list[Scenario]`
- [ ] Implement per-scheme scenario generation (Bearer, API Key, Basic)
- [ ] Skip endpoints with no security requirement
- [ ] Generate 403 scenarios only when `scopes` are defined in spec
- [ ] Write unit tests using `petstore_with_auth.yaml` fixture

---

---

## E-10 · Template System

> As a developer, I want Jinja2 templates for all feature file structures so the rendering is separate from generation logic and easily customizable.

---

### STR-023 · Write core Jinja2 templates
**Size:** `M` | **Status:** ⬜

**Story:**
As a developer, I want Jinja2 templates for each scenario type so generated `.feature` files are well-formatted, valid Karate syntax.

**Acceptance Criteria:**
- [ ] `feature.j2` renders a valid Karate `.feature` file with Feature + Background + Scenarios
- [ ] `background.j2` renders `Background:` block with `* url baseUrl` and any default headers
- [ ] `functional_scenario.j2` renders a functional Scenario block
- [ ] `contract_scenario.j2` renders a contract Scenario block with `match` assertion
- [ ] `schema_scenario.j2` renders a Scenario Outline with Examples table
- [ ] `security_scenario.j2` renders security Scenario with `!=` status assertions
- [ ] `auth_scenario.j2` renders auth Scenario
- [ ] All templates produce valid, indented Gherkin (2-space indent)

**Tasks:**
- [ ] Write each template file in `src/swagger_tester/templates/`
- [ ] Test render output against expected Gherkin strings in unit tests
- [ ] Ensure templates handle empty optional blocks gracefully (e.g. no request body)

---

---

## E-11 · Feature Writer

> As the tool, I need to write generated scenarios to disk as well-organized `.feature` files ready for Karate to execute.

---

### STR-024 · Write feature files to disk
**Size:** `M` | **Status:** ⬜

**Story:**
As a user, I want generated `.feature` files written to the output directory organized by tag so I can easily find and review them.

**Acceptance Criteria:**
- [ ] One `.feature` file per tag (default grouping)
- [ ] File name: `{tag}.feature` (lowercase, spaces replaced with underscores)
- [ ] Output directory created if it does not exist
- [ ] Existing files overwritten on re-generation
- [ ] `--dry-run` prints to stdout instead of writing files
- [ ] File count and path printed to stdout after generation

**Tasks:**
- [ ] Write `writer/feature_writer.py:FeatureWriter.write(scenarios, output_dir, grouping)`
- [ ] Implement grouping strategies: `tag`, `endpoint`, `all-in-one`
- [ ] Implement `--dry-run` mode (print to stdout)
- [ ] Print summary: `Generated N feature files in output/features/`
- [ ] Write unit tests: tag grouping, endpoint grouping, dry-run mode

---

---

## E-12 · CLI

> As a user, I want a clean, well-documented CLI so I can run the tool easily from the terminal and in CI/CD.

---

### STR-025 · Implement CLI with Click
**Size:** `M` | **Status:** ⬜

**Story:**
As a user, I want a `swagger-tester` CLI command with all options documented and validated so I can generate tests with a single command.

**Acceptance Criteria:**
- [ ] `swagger-tester --help` shows all options with descriptions
- [ ] `swagger-tester --version` shows current version
- [ ] All options from CLI Reference in README implemented
- [ ] Invalid `--types` value gives clear error
- [ ] Invalid `--env` value (not in config) gives clear error
- [ ] Missing `SWAGGER_FILE` argument gives clear error
- [ ] Uses `rich` for colored terminal output (green = success, red = error, yellow = warning)

**Tasks:**
- [ ] Write `cli.py` using `click`
- [ ] Wire each option to the correct component (parser, generator, writer, runner)
- [ ] Implement `--verbose` flag (enable debug logging)
- [ ] Implement `--strict` flag (fail on spec warnings)
- [ ] Implement `--dry-run` flag
- [ ] Write integration test: `cli_runner` with `petstore_v2.json` → assert feature files created

---

---

## E-13 · Configuration

> As a user, I want a configuration file so I can set defaults, environment profiles, and business rules without repeating CLI flags.

---

### STR-026 · Implement configuration loader
**Size:** `M` | **Status:** ⬜

**Story:**
As a user, I want `.swaggertester.yaml` auto-discovered in the working directory so my team's settings are applied by default without any extra flags.

**Acceptance Criteria:**
- [ ] `.swaggertester.yaml` loaded from current working directory if present
- [ ] Custom config path supported via `--config`
- [ ] Config validated against Pydantic model on load
- [ ] Clear error with field name if config is invalid
- [ ] All CLI flags override config file values
- [ ] `${ENV_VAR}` syntax in config values resolved from environment variables
- [ ] If no config file, defaults used

**Tasks:**
- [ ] Write `config.py:Config` as Pydantic `BaseModel` with all fields
- [ ] Write `config.py:load_config(path)` → `Config`
- [ ] Implement `${ENV_VAR}` resolution in string config values
- [ ] Implement CLI flag override merging
- [ ] Write unit tests: valid config, invalid config field, env var resolution, missing file (uses defaults)

---

---

## E-14 · Karate Runner

> As a user, I want the tool to run the generated Karate tests for me so I don't need to know how to invoke Karate manually.

---

### STR-027 · Manage Karate JAR
**Size:** `S` | **Status:** ⬜

**Story:**
As a user, I want Karate downloaded automatically on first run so I don't need to manually download or configure it.

**Acceptance Criteria:**
- [ ] On startup with `--run`, check if `karate/karate.jar` exists
- [ ] If not found: download from GitHub Releases (configured version)
- [ ] SHA-256 checksum verified after download
- [ ] Download progress shown in terminal
- [ ] If download fails: clear error with manual download instructions
- [ ] `--download-karate` flag forces re-download

**Tasks:**
- [ ] Write `runner/jar_manager.py:ensure_jar(jar_path, version)`
- [ ] Implement download with `requests` + progress bar using `rich`
- [ ] Implement SHA-256 verification
- [ ] Write unit test with mocked download (assert correct URL and checksum check)

---

### STR-028 · Execute Karate tests
**Size:** `M` | **Status:** ⬜

**Story:**
As a user, I want Karate tests executed automatically when I pass `--run` so I get test results without any extra steps.

**Acceptance Criteria:**
- [ ] `java -jar karate.jar output/features/ --output output/reports/ --threads N -e ENV` executed
- [ ] Java availability checked before execution (clear error if not found)
- [ ] Environment variables injected: `BASE_URL`, `AUTH_TOKEN`, `KARATE_ENV`
- [ ] Karate stdout/stderr streamed to terminal in real-time
- [ ] Exit code from Karate process propagated (0 = pass, non-zero = fail)
- [ ] Karate report path printed after execution

**Tasks:**
- [ ] Write `runner/karate_runner.py:run(features_dir, config)` → exit_code
- [ ] Check `java` is on PATH with version check (≥ 11)
- [ ] Build subprocess command with all Karate flags
- [ ] Stream stdout/stderr using `subprocess.Popen` with `readline`
- [ ] Write unit test with mocked subprocess (assert command args)

---

---

## E-15 · Reporting

> As a QA lead, I want detailed, well-formatted reports so I can quickly understand which tests passed, which failed, and why.

---

### STR-029 · Parse Karate output and generate JSON summary
**Size:** `M` | **Status:** ⬜

**Story:**
As a QA lead, I want a clean JSON summary of test results so I can consume test results programmatically in dashboards or downstream tooling.

**Acceptance Criteria:**
- [ ] Karate JSON output (in `output/reports/karate/`) parsed after run
- [ ] JSON summary written to `output/reports/summary.json`
- [ ] Summary matches schema defined in README (total, passed, failed, per type, failures)
- [ ] Failure objects include: feature file, scenario name, error message
- [ ] Generation timestamp, spec file, environment included in summary

**Tasks:**
- [ ] Write `reporter/report_aggregator.py:aggregate(karate_output_dir)` → `ReportSummary`
- [ ] Write `reporter/report_aggregator.py:write_json(summary, path)`
- [ ] Write unit tests with sample Karate JSON output files as fixtures

---

### STR-030 · Generate JUnit XML report
**Size:** `S` | **Status:** ⬜

**Story:**
As a DevOps engineer, I want JUnit XML output so GitHub Actions, Jenkins, and other CI systems can natively display test results.

**Acceptance Criteria:**
- [ ] `output/reports/junit.xml` generated from `ReportSummary`
- [ ] Valid JUnit XML schema (compatible with GitHub Actions `junit-report` action)
- [ ] Each Scenario maps to a `<testcase>` element
- [ ] Failed scenarios include `<failure>` element with error message
- [ ] `testsuite` attributes: `tests`, `failures`, `time`

**Tasks:**
- [ ] Write `reporter/junit_reporter.py:write(summary, path)`
- [ ] Use Python stdlib `xml.etree.ElementTree` (no extra deps)
- [ ] Write unit test asserting valid XML structure and content

---

### STR-031 · Print results summary to terminal
**Size:** `S` | **Status:** ⬜

**Story:**
As a developer running tests locally, I want a clear, color-coded pass/fail summary printed to the terminal so I know the result at a glance.

**Acceptance Criteria:**
- [ ] Summary table printed: total scenarios, passed (green), failed (red), duration
- [ ] Per-type breakdown table printed
- [ ] Each failure printed: feature file + scenario name + error
- [ ] Final line: `✅ All tests passed` or `❌ N tests failed`
- [ ] Uses `rich` for color and table formatting

**Tasks:**
- [ ] Write `reporter/report_aggregator.py:print_summary(summary)` using `rich.table.Table`
- [ ] Print failures as red text with scenario name and error
- [ ] Write unit test asserting summary content (capture stdout)

---

---

## E-16 · Plugin System

> As an enterprise user, I want to add custom validators and generators so the tool can enforce our domain-specific business rules.

---

### STR-032 · Implement validator plugin registry
**Size:** `M` | **Status:** ⬜

**Story:**
As a developer, I want a plugin API so I can write custom business rule validators and register them without modifying the tool's source code.

**Acceptance Criteria:**
- [ ] `BaseRule` abstract class defined in `validation/registry.py`
- [ ] `@register_rule("rule_id")` decorator registers a rule class
- [ ] Plugin Python files loaded from `plugins:` list in config
- [ ] After loading, custom rules available in `business_rules.yaml` config
- [ ] If plugin file has import errors → logged as error, tool continues
- [ ] `swagger-tester --list-rules` prints all registered rule IDs

**Tasks:**
- [ ] Write `validation/registry.py` with `BaseRule`, `register_rule`, `REGISTRY` dict
- [ ] Write `config.py` plugin loader: `importlib.import_module` for each plugin file
- [ ] Write `--list-rules` CLI option
- [ ] Write unit tests: register rule, use rule, import error handling

---

---

## E-17 · CI/CD Integration

> As a DevOps engineer, I want the tool documented and tested in a CI/CD pipeline so teams can adopt it in their workflow.

---

### STR-033 · Add GitHub Actions workflow
**Size:** `S` | **Status:** ⬜

**Story:**
As a DevOps engineer, I want a ready-to-use GitHub Actions workflow example so teams can adopt the tool in minutes.

**Acceptance Criteria:**
- [ ] `.github/workflows/api-tests.yml` created
- [ ] Workflow triggers on `push` and `pull_request`
- [ ] Sets up Python 3.11 + Java 17
- [ ] Installs `swagger-tester` from the repo
- [ ] Runs tests against staging environment using secrets
- [ ] Publishes JUnit XML report as check annotations
- [ ] Workflow fails if any test fails (non-zero exit code)

**Tasks:**
- [ ] Write `.github/workflows/api-tests.yml`
- [ ] Document required GitHub secrets (`STAGING_TOKEN`, etc.) in README
- [ ] Test workflow syntax with `actionlint`

---

---

## Backlog (Post v1.0)

| Story | Description | Priority |
|---|---|---|
| STR-034 | Watch mode: re-generate on spec file change | Low |
| STR-035 | Multi-step workflow tests (create → get → delete) | High |
| STR-036 | Postman Collection import support | Medium |
| STR-037 | GraphQL schema support | Low |
| STR-038 | Web UI for report viewing | Low |
| STR-039 | OpenAPI Overlays (3.1) support | Medium |
| STR-040 | Test data seeding hooks (pre/post run scripts) | Medium |

---

## Sprint Plan (Suggested Order)

### Sprint 1 — Foundation
STR-001 · STR-002 · STR-003 · STR-010

### Sprint 2 — Parser Core
STR-004 · STR-005 · STR-006 · STR-007

### Sprint 3 — Parser Advanced + Config
STR-008 · STR-009 · STR-026

### Sprint 4 — Validation Engine + Data Builders
STR-011 · STR-012 · STR-013 · STR-014 · STR-020

### Sprint 5 — Generators
STR-015 · STR-016 · STR-017 · STR-018 · STR-019 · STR-021 · STR-022

### Sprint 6 — Templates + Writer + CLI
STR-023 · STR-024 · STR-025

### Sprint 7 — Runner + Reporting
STR-027 · STR-028 · STR-029 · STR-030 · STR-031

### Sprint 8 — Plugin System + CI/CD
STR-032 · STR-033

---

## Definition of Done (DoD)

A story is **Done** when:
- [ ] All acceptance criteria checked off
- [ ] Unit tests written and passing
- [ ] Code coverage ≥ 80% for the module
- [ ] `black` and `ruff` pass with no errors
- [ ] `mypy` passes with no type errors
- [ ] PR reviewed and merged to main
