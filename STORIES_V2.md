# Story Board — Autonomous Swagger Test Generator · V2
**Role:** Product Manager
**Project:** Autonomous Swagger → Karate Test Generator
**Version:** 2.0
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

## V2 Epics Overview

| # | Epic | Description | Status |
|---|---|---|---|
| E-18 | OAuth & Token Lifecycle | Real token acquisition, JWT attack scenarios, scope escalation | ⬜ |
| E-19 | mTLS & Certificate Management | Client certs, CA bundles, TLS version enforcement, cert pinning | ⬜ |
| E-20 | Multi-step Workflow Generator | CRUD chain detection, ID capture/injection, lifecycle scenarios | ⬜ |
| E-21 | State Machine Testing | Enum-based state detection, valid/invalid transitions | ⬜ |
| E-22 | Idempotency Testing | PUT/DELETE idempotency, duplicate request detection | ⬜ |
| E-23 | Pagination Coverage | Offset, cursor, boundary, and negative pagination scenarios | ⬜ |
| E-24 | Data Setup & Teardown | Setup/teardown feature files, dependency graph, data cleanup | ⬜ |
| E-25 | Contract Drift Detection | Live response capture, schema diff, drift report | ⬜ |
| E-26 | Mock-First Mode | Prism/WireMock integration, mock lifecycle, offline CI testing | ⬜ |
| E-27 | Rate Limit & Resilience | Rate limit testing, Retry-After, timeout behaviour | ⬜ |
| E-28 | CORS & Security Headers | OPTIONS preflight, security response headers, CORS policy | ⬜ |

---

---

## E-18 · OAuth & Token Lifecycle Testing

> As a QA engineer testing APIs secured with OAuth2, I need the tool to acquire real tokens,
> manipulate JWT claims, and test the full token lifecycle so I catch auth vulnerabilities
> that static Bearer token tests miss.

**Goal:** Elevate auth testing from "does it reject a fake token" to "does it correctly enforce
token expiry, scope, audience, revocation, and signature validity."

---

### STR-050 · OAuth client_credentials token acquisition
**Size:** `M` | **Status:** ⬜

**Story:**
As a QA engineer, I want the tool to automatically obtain a real OAuth2 access token
using the client_credentials flow so tests run against live APIs with valid credentials.

**Acceptance Criteria:**
- [ ] Tool reads `token_url`, `client_id`, `client_secret` from `.swaggertester.yaml` or env vars
- [ ] Performs `POST {token_url}` with `grant_type=client_credentials` before test run
- [ ] Injects `access_token` into Karate's `karate-config.js` as a reusable variable
- [ ] Token is refreshed automatically if it expires mid-run
- [ ] Supports `scope` parameter in token request
- [ ] If token acquisition fails, exits with code 3 and shows the error response

**Tasks:**
- [ ] Write `auth/oauth_client.py:fetch_token(config)` → `TokenResponse`
- [ ] Write `auth/token_injector.py:inject_to_karate_config(token, output_dir)`
- [ ] Add `oauth` section to `.swaggertester.yaml` schema
- [ ] Add `--oauth-token-url`, `--oauth-client-id`, `--oauth-client-secret` CLI flags
- [ ] Handle token expiry: store `expires_in`, refresh before Karate run if < 60s remain
- [ ] Write unit tests: successful token fetch, failed fetch, expired token refresh

---

### STR-051 · JWT claim manipulation attack scenarios
**Size:** `L` | **Status:** ⬜

**Story:**
As a security tester, I want the tool to generate scenarios that send JWTs with
tampered claims so I can verify the API correctly rejects malformed tokens.

**Acceptance Criteria:**
- [ ] Scenario: expired `exp` claim → 401
- [ ] Scenario: `exp` set to past timestamp → 401
- [ ] Scenario: wrong `aud` (audience mismatch) → 401
- [ ] Scenario: wrong `iss` (issuer mismatch) → 401
- [ ] Scenario: missing `sub` claim → 401
- [ ] Scenario: `alg: none` (unsigned token) → 401
- [ ] Scenario: signature tampered (last 3 chars replaced) → 401
- [ ] Scenario: `scope` claim missing required scope → 403
- [ ] Each scenario clearly documents what claim was modified
- [ ] Scenarios only generated when endpoint has `bearerAuth` or `oauth2` security

**Tasks:**
- [ ] Write `auth/jwt_attacker.py:generate_attack_tokens(base_token)` → `list[JWTAttack]`
- [ ] Implement claim manipulation: decode header.payload (no verify), modify, re-encode with bad sig
- [ ] Generate one Karate scenario per attack type
- [ ] Add `jwt_attacks: true/false` to security config section
- [ ] Write unit tests: each attack type produces correct modified token

---

### STR-052 · Token revocation and replay testing
**Size:** `M` | **Status:** ⬜

**Story:**
As a security tester, I want the tool to generate a scenario that revokes a token
then replays it, verifying the API rejects the replayed token.

**Acceptance Criteria:**
- [ ] Tool detects revocation endpoint from spec (path contains `/revoke` or `operationId` contains `revoke`)
- [ ] Generates a chained scenario: acquire token → revoke it → replay it → expect 401
- [ ] If no revocation endpoint found in spec, logs a warning and skips
- [ ] Scenario clearly documents the token replay intent

**Tasks:**
- [ ] Write `auth/revocation_detector.py:find_revoke_endpoint(endpoints)` → `Endpoint | None`
- [ ] Write workflow scenario template for revoke + replay chain
- [ ] Add revocation scenario to `AuthGenerator`
- [ ] Write unit tests: spec with revoke endpoint, spec without

---

### STR-053 · Scope escalation testing
**Size:** `M` | **Status:** ⬜

**Story:**
As a security tester, I want the tool to generate scenarios where tokens with
reduced scopes attempt to access endpoints requiring broader scopes,
verifying the API enforces scope boundaries.

**Acceptance Criteria:**
- [ ] Tool reads all OAuth2 scopes defined across all endpoints in spec
- [ ] For each endpoint requiring scope X, generates a scenario using a token with only scope Y (where Y ≠ X)
- [ ] Each scenario expects 403
- [ ] Scope matrix is logged in verbose mode (which endpoint needs which scopes)
- [ ] If client_credentials config is present, tool requests a limited-scope token for these tests

**Tasks:**
- [ ] Write `auth/scope_matrix.py:build_scope_matrix(endpoints)` → `dict[scope, list[Endpoint]]`
- [ ] Generate scope escalation scenarios per endpoint
- [ ] Add `scope_escalation: true/false` to config
- [ ] Write unit tests: single scope, multi-scope, overlapping scopes

---

### STR-054 · PKCE flow scaffolding
**Size:** `S` | **Status:** ⬜

**Story:**
As a developer, I want the tool to generate the PKCE setup steps as a documented
Karate scenario so teams can complete the browser step manually and run the rest automatically.

**Acceptance Criteria:**
- [ ] Detects `authorizationCode` flow with `codeChallengeMethod: S256` in spec
- [ ] Generates `code_verifier` and `code_challenge` values
- [ ] Outputs a Karate scenario with the authorization URL pre-filled and the token exchange steps ready
- [ ] Browser step is clearly marked as `# MANUAL STEP` in the feature file
- [ ] Token exchange and downstream API calls are fully automated

**Tasks:**
- [ ] Write `auth/pkce.py:generate_pkce_pair()` → `(code_verifier, code_challenge)`
- [ ] Write Karate scenario template for PKCE scaffolding
- [ ] Detect PKCE in OpenAPI 3.x `securitySchemes`
- [ ] Write unit tests: PKCE pair generation, S256 hash correctness

---

---

## E-19 · mTLS & Certificate Management

> As a QA engineer testing enterprise APIs, I need the tool to support mutual TLS authentication,
> custom certificate authorities, and TLS configuration tests so I can test APIs that go beyond
> Bearer token auth.

**Goal:** Full TLS lifecycle support — present client certs, trust custom CAs, verify TLS version enforcement.

---

### STR-055 · mTLS client certificate support
**Size:** `M` | **Status:** ⬜

**Story:**
As a QA engineer, I want to provide a client certificate and private key so the tool
injects them into Karate's SSL configuration and all generated scenarios use mTLS.

**Acceptance Criteria:**
- [ ] `--client-cert <path>` and `--client-key <path>` CLI flags accepted
- [ ] Certificates can be PEM or PKCS12 format (auto-detected by extension)
- [ ] Certificate injected into Karate's `configure ssl` block in `karate-config.js`
- [ ] If cert file not found, exits with code 3 and clear error
- [ ] If cert is expired, warns (does not block — API may still accept it for test purposes)
- [ ] Config file equivalent: `ssl.client_cert` and `ssl.client_key`

**Tasks:**
- [ ] Write `tls/cert_loader.py:load_cert(path)` → `CertInfo` (format, expiry, subject)
- [ ] Write `tls/karate_ssl_config.py:build_ssl_block(cert, key)` → Karate config string
- [ ] Inject SSL block into `karate-config.js` generator
- [ ] Add `ssl` section to `.swaggertester.yaml`
- [ ] Write unit tests: PEM load, PKCS12 load, missing file, expired cert warning

---

### STR-056 · Custom CA bundle support
**Size:** `S` | **Status:** ⬜

**Story:**
As a QA engineer testing internal APIs with private CAs, I want to provide a custom
CA bundle so the tool trusts self-signed or internally-signed server certificates.

**Acceptance Criteria:**
- [ ] `--ca-bundle <path>` CLI flag accepted
- [ ] CA bundle path injected into Karate's SSL trust store configuration
- [ ] `--insecure` flag disables SSL verification entirely (with a visible warning)
- [ ] Config file equivalent: `ssl.ca_bundle` and `ssl.insecure`

**Tasks:**
- [ ] Extend `tls/karate_ssl_config.py` with CA bundle and insecure options
- [ ] Add visible console warning when `--insecure` is used
- [ ] Write unit tests: CA bundle path injection, insecure flag warning

---

### STR-057 · TLS version enforcement test generation
**Size:** `M` | **Status:** ⬜

**Story:**
As a security tester, I want the tool to generate scenarios that attempt connections
using deprecated TLS versions so I can verify the API rejects them.

**Acceptance Criteria:**
- [ ] Generates scenarios attempting TLS 1.0 and TLS 1.1 connections
- [ ] Each scenario expects a connection failure (SSL handshake error)
- [ ] Generates a scenario verifying TLS 1.2 and 1.3 succeed
- [ ] Scenarios are written as Karate Java interop calls (since Karate uses Java's SSL stack)
- [ ] TLS test scenarios grouped into a dedicated `tls_enforcement.feature` file

**Tasks:**
- [ ] Write `generators/tls_generator.py:TLSGenerator`
- [ ] Generate Karate Java interop snippet for TLS version control
- [ ] Add `tls` to `--types` option
- [ ] Write unit tests: scenario structure correctness

---

### STR-058 · Certificate pinning verification
**Size:** `S` | **Status:** ⬜

**Story:**
As a security tester, I want to specify the expected server certificate fingerprint
in config so the tool generates a scenario verifying the server presents the expected cert.

**Acceptance Criteria:**
- [ ] `ssl.pin_fingerprint: <sha256>` accepted in config
- [ ] Generates a Karate scenario that connects, captures server cert fingerprint, and asserts it matches
- [ ] Mismatch fails the test and reports the actual vs expected fingerprint
- [ ] If no fingerprint configured, scenario is skipped

**Tasks:**
- [ ] Write `generators/tls_generator.py:generate_pinning_scenario(fingerprint)`
- [ ] Generate Karate Java interop to extract server cert fingerprint
- [ ] Write unit tests: fingerprint match, mismatch

---

---

## E-20 · Multi-step Workflow Generator

> As a QA engineer, I need the tool to detect CRUD relationships between endpoints and
> generate chained test scenarios that create a resource, operate on it, and clean it up —
> the way a human tester would.

**Goal:** Go beyond isolated per-endpoint tests to full resource lifecycle scenarios.

---

### STR-059 · CRUD chain detection
**Size:** `L` | **Status:** ⬜

**Story:**
As the tool, I need to detect when a group of endpoints form a CRUD pattern so I can
generate a lifecycle scenario instead of isolated tests.

**Acceptance Criteria:**
- [ ] Detects CRUD groups: endpoints sharing the same base path (e.g. `/pets` and `/pets/{id}`)
- [ ] Maps: `POST /resource` → create, `GET /resource/{id}` → read, `PUT /resource/{id}` → update, `DELETE /resource/{id}` → delete
- [ ] Partial groups supported (e.g. no DELETE is fine — workflow ends at update)
- [ ] Groups logged in verbose mode
- [ ] `--no-workflows` flag disables workflow generation

**Tasks:**
- [ ] Write `analysis/crud_detector.py:detect_crud_groups(endpoints)` → `list[CRUDGroup]`
- [ ] Handle path parameter naming variations (`{id}`, `{petId}`, `{userId}`)
- [ ] Handle nested resources (e.g. `/orders/{id}/items/{itemId}`)
- [ ] Write unit tests: full CRUD, partial CRUD, nested CRUD, no match

---

### STR-060 · Resource ID capture and injection
**Size:** `L` | **Status:** ⬜

**Story:**
As the workflow generator, I need to capture the ID returned by a POST response and
inject it into subsequent GET/PUT/DELETE path parameters so the workflow operates on a real resource.

**Acceptance Criteria:**
- [ ] Detects ID field in POST response schema (field named `id`, `{resource}Id`, or first integer field)
- [ ] Generates Karate `def id = response.id` capture step after POST
- [ ] Injects `id` into path of subsequent steps: `Given path '/pets/' + id`
- [ ] Handles nested IDs (e.g. `response.data.id`)
- [ ] If no ID field detected, uses a placeholder with a comment explaining manual setup needed

**Tasks:**
- [ ] Write `analysis/id_extractor.py:find_id_field(response_schema)` → `str | None`
- [ ] Generate ID capture step in workflow template
- [ ] Generate ID injection in path steps
- [ ] Write unit tests: top-level id, nested id, no id, custom field name

---

### STR-061 · Workflow teardown
**Size:** `M` | **Status:** ⬜

**Story:**
As a QA engineer, I want workflow scenarios to clean up after themselves so test runs
are idempotent and don't leave stale data in the target environment.

**Acceptance Criteria:**
- [ ] If a DELETE endpoint exists for the resource, a teardown step is appended to the workflow
- [ ] Teardown runs even if a mid-workflow step fails (Karate `@AfterScenario` hook)
- [ ] Teardown verifies DELETE returns 200 or 404
- [ ] If no DELETE endpoint, logs a warning about manual cleanup needed
- [ ] `--no-teardown` flag skips teardown steps

**Tasks:**
- [ ] Generate Karate `@AfterScenario` block with DELETE call
- [ ] Handle 404 as acceptable teardown response (resource may already be gone)
- [ ] Write unit tests: teardown generated, teardown skipped when no DELETE

---

---

## E-21 · State Machine Testing

> As a QA engineer, I need the tool to detect status/state fields that follow a workflow
> and generate tests for both valid and invalid state transitions.

**Goal:** Catch APIs that allow illegal state transitions (e.g. cancelling a delivered order).

---

### STR-062 · State field detection
**Size:** `M` | **Status:** ⬜

**Story:**
As the tool, I need to identify fields in response schemas that represent workflow state
so I can generate state machine tests for them.

**Acceptance Criteria:**
- [ ] Detects fields named `status`, `state`, `phase`, `stage` with `enum` type
- [ ] Detects fields where the enum values suggest a workflow (e.g. `pending`, `processing`, `complete`, `cancelled`)
- [ ] Builds a state graph from known transition keyword patterns
- [ ] Logs detected state machines in verbose mode
- [ ] Handles multiple state fields in the same schema

**Tasks:**
- [ ] Write `analysis/state_detector.py:detect_states(endpoints)` → `list[StateMachine]`
- [ ] Define known state keyword sets (order states, payment states, approval states)
- [ ] Build `StateMachine(field, states, transitions)` model
- [ ] Write unit tests: order lifecycle, payment lifecycle, custom states, non-state enum

---

### STR-063 · Valid state transition scenarios
**Size:** `M` | **Status:** ⬜

**Story:**
As a QA engineer, I want the tool to generate scenarios for all valid state transitions
so I verify the happy path through each workflow state.

**Acceptance Criteria:**
- [ ] One scenario per valid transition (e.g. `pending → processing`, `processing → shipped`)
- [ ] Scenario PUTs/PATCHes the resource with the new state value
- [ ] Verifies response contains the updated state
- [ ] Scenarios grouped into `{resource}_state_machine.feature`

**Tasks:**
- [ ] Write `generators/state_machine_generator.py:StateGenerator`
- [ ] Generate Karate scenario for each valid transition
- [ ] Write unit tests: linear workflow, branching workflow

---

### STR-064 · Invalid state transition scenarios
**Size:** `M` | **Status:** ⬜

**Story:**
As a security/QA tester, I want the tool to generate scenarios attempting illegal state
transitions so I verify the API rejects them with 400 or 422.

**Acceptance Criteria:**
- [ ] Attempts reverse transitions (e.g. `delivered → pending`) → expects 400 or 422
- [ ] Attempts skipped transitions (e.g. `pending → delivered` skipping intermediate states) → expects 400 or 422
- [ ] Attempts transitions from terminal states (e.g. `cancelled → processing`) → expects 400 or 422
- [ ] Each scenario documents which transition is being attempted and why it is invalid

**Tasks:**
- [ ] Derive invalid transitions: reverse of valid edges + cross-jumps + from terminal nodes
- [ ] Generate Karate scenarios expecting 400 or 422
- [ ] Write unit tests: reverse transition, skip transition, terminal state transition

---

---

## E-22 · Idempotency Testing

> As a QA engineer, I need the tool to generate scenarios that send identical requests
> multiple times to verify that PUT and DELETE behave idempotently as the HTTP spec requires.

**Goal:** Catch APIs where double-PUT changes state or double-DELETE returns 500 instead of 404.

---

### STR-065 · PUT idempotency scenarios
**Size:** `S` | **Status:** ⬜

**Story:**
As a QA engineer, I want the tool to generate a scenario that sends the same PUT request
twice and verifies both responses are identical and the resource state is unchanged.

**Acceptance Criteria:**
- [ ] Generated for all `PUT` endpoints
- [ ] Sends the same request body twice in sequence
- [ ] Verifies both responses have the same status code (200 or 204)
- [ ] Verifies both responses have the same body (if not 204)
- [ ] Verifies a subsequent GET returns the same state as after the first PUT

**Tasks:**
- [ ] Add idempotency scenarios to `FunctionalGenerator` or a dedicated `IdempotencyGenerator`
- [ ] Write Karate scenario: PUT → capture response → PUT again → assert match → GET → assert match
- [ ] Write unit tests: scenario structure, 204 handling

---

### STR-066 · DELETE idempotency scenarios
**Size:** `S` | **Status:** ⬜

**Story:**
As a QA engineer, I want the tool to generate a scenario that deletes a resource twice
and verifies the second DELETE returns 404, not 500.

**Acceptance Criteria:**
- [ ] Generated for all `DELETE` endpoints
- [ ] First DELETE expects 200 or 204
- [ ] Second DELETE (same resource) expects 404
- [ ] Subsequent GET on deleted resource expects 404
- [ ] Scenario notes that a pre-existing resource ID is required (links to setup feature)

**Tasks:**
- [ ] Generate DELETE idempotency scenario
- [ ] Reference setup feature file for resource creation
- [ ] Write unit tests: scenario structure, link to setup

---

---

## E-23 · Pagination Coverage

> As a QA engineer, I need the tool to detect pagination parameters and generate boundary
> scenarios so I catch off-by-one errors, negative page bugs, and cursor mishandling.

**Goal:** Systematic pagination testing covering normal, boundary, and invalid cases.

---

### STR-067 · Pagination parameter detection
**Size:** `S` | **Status:** ⬜

**Story:**
As the tool, I need to detect which endpoints support pagination and what style they use
(offset/limit, page/pageSize, or cursor-based) so I can generate appropriate scenarios.

**Acceptance Criteria:**
- [ ] Detects `offset` + `limit` parameter pattern → offset pagination
- [ ] Detects `page` + `pageSize` (or `per_page`, `size`) → page pagination
- [ ] Detects `cursor` or `after` or `before` parameter → cursor pagination
- [ ] Detects `next`, `nextPage`, `nextCursor` fields in response schema → confirms pagination
- [ ] Logs detected pagination style per endpoint in verbose mode

**Tasks:**
- [ ] Write `analysis/pagination_detector.py:detect_pagination(endpoint)` → `PaginationStyle | None`
- [ ] Define `PaginationStyle` enum: OFFSET, PAGE, CURSOR, NONE
- [ ] Write unit tests: each style, no pagination, ambiguous params

---

### STR-068 · Offset and page pagination scenarios
**Size:** `M` | **Status:** ⬜

**Story:**
As a QA engineer, I want the tool to generate boundary scenarios for offset/limit and
page-based pagination so I catch common edge case bugs.

**Acceptance Criteria:**
- [ ] `offset=0, limit=1` → first record, valid response
- [ ] `offset=0, limit=max` → all records (if max defined in spec, else use 100)
- [ ] `offset=very_large, limit=10` → empty array, not error
- [ ] `limit=0` → 400 or empty array
- [ ] `limit=-1` → 400
- [ ] `page=1` → first page
- [ ] `page=0` → 400 or treated as page 1 (document actual behaviour)
- [ ] `page=-1` → 400

**Tasks:**
- [ ] Write `generators/pagination_generator.py:PaginationGenerator`
- [ ] Generate scenarios per pagination style
- [ ] Write unit tests: each boundary case

---

### STR-069 · Cursor-based pagination scenarios
**Size:** `M` | **Status:** ⬜

**Story:**
As a QA engineer, I want the tool to generate cursor pagination scenarios including
cursor extraction from first page and injection into second page request.

**Acceptance Criteria:**
- [ ] First request: no cursor → returns first page + `next_cursor`
- [ ] Second request: `cursor = next_cursor from step 1` → returns second page
- [ ] Request with invalid cursor string → 400 or 422
- [ ] Request with cursor from a different resource type → 400 or 422
- [ ] End of data: response has no `next_cursor` → scenario documents pagination end

**Tasks:**
- [ ] Detect cursor field name from response schema
- [ ] Generate chained Karate scenario: page 1 → extract cursor → page 2
- [ ] Generate invalid cursor scenario
- [ ] Write unit tests: cursor extraction, chained request

---

---

## E-24 · Data Setup & Teardown Scaffolding

> As a QA engineer, I need the tool to generate setup and teardown feature files that
> create and clean up test data so generated tests can run against live APIs reliably.

**Goal:** Make generated tests self-sufficient — no manual data seeding required.

---

### STR-070 · Setup feature file generation
**Size:** `L` | **Status:** ⬜

**Story:**
As a QA engineer, I want a `_setup.feature` file generated that creates all the
prerequisite data other test features depend on.

**Acceptance Criteria:**
- [ ] `_setup.feature` created in the output directory
- [ ] Creates one instance of each resource type (by calling POST endpoints)
- [ ] Captures returned IDs and writes them to a shared Karate `karate-setup-data.js` file
- [ ] Setup feature is tagged `@setup` and excluded from normal test runs
- [ ] Run with `--setup` flag before main test run
- [ ] If a POST endpoint requires auth, uses token from `karate-config.js`

**Tasks:**
- [ ] Write `scaffolding/setup_generator.py:SetupGenerator`
- [ ] Generate Karate `callSingle` pattern to share setup data across features
- [ ] Write `karate-setup-data.js` template
- [ ] Add `--setup` CLI flag that runs `_setup.feature` before main features
- [ ] Write unit tests: setup generation for single resource, multi-resource, nested resource

---

### STR-071 · Teardown feature file generation
**Size:** `M` | **Status:** ⬜

**Story:**
As a QA engineer, I want a `_teardown.feature` file that deletes all resources
created during setup so the environment is clean after a test run.

**Acceptance Criteria:**
- [ ] `_teardown.feature` deletes resources in reverse creation order (children before parents)
- [ ] Uses IDs captured by setup feature
- [ ] Accepts 404 as valid response (resource may already be deleted)
- [ ] Tagged `@teardown` and excluded from normal test runs
- [ ] Run with `--teardown` flag after main test run
- [ ] `--run` flag automatically runs setup → tests → teardown in sequence

**Tasks:**
- [ ] Write `scaffolding/teardown_generator.py:TeardownGenerator`
- [ ] Determine teardown order from resource dependency graph
- [ ] Update `--run` CLI flow: setup → karate run → teardown
- [ ] Write unit tests: teardown order correctness, 404 handling

---

### STR-072 · Resource dependency graph
**Size:** `M` | **Status:** ⬜

**Story:**
As the setup/teardown generator, I need to understand which resources depend on others
(e.g. an Order depends on a User and a Product) so I create them in the right order.

**Acceptance Criteria:**
- [ ] Detects foreign key fields in request body schemas (fields named `{resource}Id`)
- [ ] Builds a directed dependency graph: Order → User, Order → Product
- [ ] Topological sort produces correct creation order
- [ ] Circular dependencies detected and warned (user creates manually)
- [ ] Graph visualised in verbose mode

**Tasks:**
- [ ] Write `analysis/dependency_graph.py:build_dependency_graph(endpoints)` → `DependencyGraph`
- [ ] Implement topological sort (Kahn's algorithm)
- [ ] Detect cycles and warn
- [ ] Write unit tests: linear chain, branching, cycle detection

---

---

## E-25 · Contract Drift Detection

> As a QA engineer running against live APIs, I need the tool to compare actual API
> responses to the spec and report divergences so I catch spec drift before it causes incidents.

**Goal:** Automated spec-vs-reality comparison with a structured drift report.

---

### STR-073 · Live response capture
**Size:** `M` | **Status:** ⬜

**Story:**
As the drift detector, I need to send a request to each GET endpoint and capture
the actual response so I can compare it to the spec.

**Acceptance Criteria:**
- [ ] `--drift` flag enables drift detection mode
- [ ] Sends one GET request per endpoint (with example/default parameters)
- [ ] Captures: status code, response headers, response body
- [ ] Stores captured responses in `output/drift/captured/{endpoint_slug}.json`
- [ ] Skips endpoints that require request bodies (POST/PUT/PATCH) unless setup data available
- [ ] Handles network errors gracefully: log and continue

**Tasks:**
- [ ] Write `drift/response_capturer.py:capture_responses(endpoints, base_url, auth)` → `list[CapturedResponse]`
- [ ] Add `--drift` CLI flag
- [ ] Write captured response JSON format spec
- [ ] Write unit tests: successful capture, 4xx handling, network error

---

### STR-074 · Schema diff engine
**Size:** `L` | **Status:** ⬜

**Story:**
As the drift detector, I need to compare captured responses against the spec schema
and produce a structured list of differences.

**Acceptance Criteria:**
- [ ] Detects: field present in response but missing from spec (`undocumented_field`)
- [ ] Detects: field in spec but absent from response (`missing_field`)
- [ ] Detects: field type mismatch (spec says `integer`, response has `string`)
- [ ] Detects: field format mismatch (spec says `date-time`, response is plain string)
- [ ] Detects: enum value in response not listed in spec enum
- [ ] Detects: required field missing from response
- [ ] Nested objects and arrays traversed recursively
- [ ] Severity assigned: `critical` (type mismatch, required missing) vs `warning` (undocumented field)

**Tasks:**
- [ ] Write `drift/schema_diff.py:diff(spec_schema, actual_response)` → `list[DriftItem]`
- [ ] Implement recursive property comparison
- [ ] Implement type comparison with coercion awareness (JSON numbers vs spec integer)
- [ ] Assign severity levels
- [ ] Write unit tests: each drift type, nested objects, arrays

---

### STR-075 · Drift report generation
**Size:** `M` | **Status:** ⬜

**Story:**
As a QA engineer, I want a human-readable drift report showing every divergence
between the live API and its spec so I can file bugs or update the spec.

**Acceptance Criteria:**
- [ ] HTML drift report: one row per drift item with endpoint, field path, drift type, severity
- [ ] JSON drift report: machine-readable for CI pipelines
- [ ] Summary counts: total drift items, critical, warnings, clean endpoints
- [ ] Exits with code 1 if any `critical` drift items found (configurable)
- [ ] Report saved to `output/reports/drift-report.html` and `drift-report.json`

**Tasks:**
- [ ] Write `drift/drift_reporter.py:generate_report(drift_items)` → HTML + JSON
- [ ] Write HTML template for drift report
- [ ] Add drift summary to console output
- [ ] Add `drift.fail_on_critical: true` to config
- [ ] Write unit tests: report generation, exit code logic

---

---

## E-26 · Mock-First Mode

> As a QA engineer, I need the tool to work without a live API by generating a mock server
> from the spec and running tests against it — making the tool fully self-contained for CI.

**Goal:** Zero-dependency testing: spec in → Karate tests out → mock server up → tests pass.

---

### STR-076 · Prism mock server integration
**Size:** `L` | **Status:** ⬜

**Story:**
As a QA engineer, I want `--mock` mode to automatically start a Prism mock server
from the spec, run tests against it, and shut it down when done.

**Acceptance Criteria:**
- [ ] `--mock` flag enables mock mode
- [ ] Tool checks if Prism CLI is installed (`prism --version`); if not, shows install instructions
- [ ] Starts `prism mock <spec_file>` as a subprocess on a free port
- [ ] Waits for Prism to be ready (health check loop with timeout)
- [ ] Overrides `--base-url` with Prism's `http://localhost:{port}`
- [ ] After test run, sends SIGTERM to Prism process and waits for clean exit
- [ ] If Prism crashes mid-run, logs error and exits with code 4

**Tasks:**
- [ ] Write `mock/prism_manager.py:PrismManager` (start, wait_ready, stop)
- [ ] Free port detection
- [ ] Health check loop with configurable timeout
- [ ] Process lifecycle management (SIGTERM, SIGKILL fallback)
- [ ] Write unit tests: start/stop mocked subprocess, port detection, health check

---

### STR-077 · WireMock stub generation
**Size:** `XL` | **Status:** ⬜

**Story:**
As a QA engineer using a Java/Spring environment, I want the tool to generate WireMock
stub mappings from the spec so I can use WireMock instead of Prism for mocking.

**Acceptance Criteria:**
- [ ] `--mock-engine wiremock` flag selects WireMock stub generation
- [ ] Generates `output/wiremock/mappings/*.json` stub files from spec
- [ ] Each stub returns the example response from the spec (or a generated one if no example)
- [ ] Stubs match on: method, URL path pattern, content-type header
- [ ] Generates `output/wiremock/__files/` directory for response body files > 1KB
- [ ] Optionally starts WireMock standalone JAR (downloaded like Karate JAR)

**Tasks:**
- [ ] Write `mock/wiremock_generator.py:WireMockGenerator`
- [ ] Write WireMock mapping JSON template
- [ ] Generate response body from spec example or `ExampleBuilder`
- [ ] WireMock JAR download + management (similar to Karate JAR manager)
- [ ] Write unit tests: mapping generation, URL pattern matching, body file splitting

---

### STR-078 · Mock lifecycle management
**Size:** `M` | **Status:** ⬜

**Story:**
As the tool, I need to manage the mock server lifecycle reliably so mock mode works
correctly even when the test run fails or is interrupted.

**Acceptance Criteria:**
- [ ] Mock server stopped on: normal completion, test failure, SIGINT (Ctrl+C), SIGTERM
- [ ] Port released after mock stop
- [ ] `--mock-port <n>` allows specifying a fixed port (default: auto-select free port)
- [ ] `--mock-keep-alive` flag keeps mock running after test run for debugging
- [ ] Mock server logs written to `output/logs/mock-server.log`

**Tasks:**
- [ ] Register `atexit` handler to stop mock on Python process exit
- [ ] Register `signal.SIGINT` and `signal.SIGTERM` handlers
- [ ] Write mock server log to file
- [ ] Write unit tests: clean shutdown, forced shutdown, signal handling

---

---

## E-27 · Rate Limit & Resilience Testing

> As a QA engineer, I need the tool to generate scenarios that verify rate limiting,
> retry behaviour, and timeout handling so I catch missing or broken rate limit enforcement.

**Goal:** Verify APIs enforce rate limits, return correct 429 headers, and handle timeouts gracefully.

---

### STR-079 · Rate limit detection and scenario generation
**Size:** `M` | **Status:** ⬜

**Story:**
As a QA engineer, I want the tool to detect rate limit documentation in the spec and
generate scenarios that trigger and verify rate limit enforcement.

**Acceptance Criteria:**
- [ ] Detects `429` response defined on an endpoint → generates rate limit scenario
- [ ] Detects `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset` headers in spec
- [ ] Generates a scenario that sends N+1 requests (where N = rate limit from spec or config)
- [ ] Verifies the (N+1)th response is 429
- [ ] Verifies `X-RateLimit-Remaining: 0` header is present
- [ ] `rate_limit.requests_per_window` configurable in `.swaggertester.yaml`
- [ ] `--no-rate-limit-tests` flag disables these scenarios

**Tasks:**
- [ ] Write `generators/rate_limit_generator.py:RateLimitGenerator`
- [ ] Detect 429 response and rate limit headers from endpoint spec
- [ ] Generate Karate loop scenario
- [ ] Write unit tests: 429 detected, headers detected, N+1 scenario structure

---

### STR-080 · Retry-After header verification
**Size:** `S` | **Status:** ⬜

**Story:**
As a QA engineer, I want the tool to generate a scenario that verifies the API returns
a `Retry-After` header on 429 responses and that the value is a positive integer.

**Acceptance Criteria:**
- [ ] After triggering a 429, verifies `Retry-After` header is present
- [ ] Verifies `Retry-After` value is a positive integer (seconds) or HTTP date
- [ ] If `Retry-After` absent, test fails with a clear message
- [ ] Scenario generated only when 429 response is defined in spec

**Tasks:**
- [ ] Add `Retry-After` assertion to rate limit scenario
- [ ] Handle both integer and HTTP date formats
- [ ] Write unit tests: integer format, date format, missing header

---

### STR-081 · Timeout behaviour testing
**Size:** `M` | **Status:** ⬜

**Story:**
As a QA engineer, I want the tool to generate scenarios with very short client-side
timeouts to verify the API handles slow/timeout scenarios without returning 500.

**Acceptance Criteria:**
- [ ] Generates a scenario with `configure readTimeout = 100` (100ms)
- [ ] Sends a valid request and asserts that either the response arrives or a timeout occurs
- [ ] If timeout occurs, verifies no 5xx was received (connection closed gracefully)
- [ ] `timeout.read_ms` configurable in `.swaggertester.yaml`
- [ ] Scenarios only generated for `GET` endpoints (idempotent)

**Tasks:**
- [ ] Write `generators/resilience_generator.py:ResilienceGenerator`
- [ ] Generate Karate `configure readTimeout` scenario
- [ ] Write unit tests: scenario structure, GET-only enforcement

---

---

## E-28 · CORS & Security Headers

> As a QA engineer, I need the tool to generate scenarios that verify CORS preflight
> handling and security response headers so I catch misconfigured API gateway settings.

**Goal:** Verify CORS is locked down and standard security headers are present on every response.

---

### STR-082 · OPTIONS preflight scenario generation
**Size:** `M` | **Status:** ⬜

**Story:**
As a QA engineer, I want the tool to generate an OPTIONS preflight scenario for each
endpoint so I verify CORS is correctly configured.

**Acceptance Criteria:**
- [ ] Generates `OPTIONS {path}` scenario per endpoint
- [ ] Sends `Origin: https://evil.com` and `Access-Control-Request-Method: {method}`
- [ ] Verifies `Access-Control-Allow-Origin` is NOT `*` for authenticated endpoints
- [ ] Verifies `Access-Control-Allow-Methods` contains the expected methods
- [ ] Verifies `Access-Control-Allow-Headers` contains `Authorization` (for auth endpoints)
- [ ] Verifies response status is 200 or 204

**Tasks:**
- [ ] Write `generators/cors_generator.py:CORSGenerator`
- [ ] Generate OPTIONS Karate scenario per endpoint
- [ ] Add CORS assertions based on endpoint security requirements
- [ ] Write unit tests: authenticated endpoint assertions, unauthenticated endpoint assertions

---

### STR-083 · Security response header verification
**Size:** `M` | **Status:** ⬜

**Story:**
As a security tester, I want the tool to generate scenarios that verify standard security
headers are present on every API response.

**Acceptance Criteria:**
- [ ] Verifies `X-Content-Type-Options: nosniff` present
- [ ] Verifies `X-Frame-Options: DENY` or `SAMEORIGIN` present
- [ ] Verifies `Strict-Transport-Security` present and `max-age` ≥ 31536000
- [ ] Verifies `Content-Security-Policy` present (warning only if absent — not all APIs need it)
- [ ] Verifies `Content-Type` matches spec-defined response content type
- [ ] Verifies `Server` header does NOT reveal version (e.g. `nginx/1.2.3` → fail)
- [ ] Header assertions added to existing functional scenarios (not separate scenarios)
- [ ] `security_headers` section in config allows enabling/disabling each check

**Tasks:**
- [ ] Write `generators/security_headers_generator.py:SecurityHeadersGenerator`
- [ ] Add header assertions as extra steps to functional generator output
- [ ] Add `security_headers` config section
- [ ] Write unit tests: each header assertion, config toggle

---

### STR-084 · CORS policy validation
**Size:** `S` | **Status:** ⬜

**Story:**
As a security tester, I want the tool to generate scenarios that verify the API rejects
cross-origin requests from unknown origins.

**Acceptance Criteria:**
- [ ] Sends request with `Origin: https://attacker.com` for each authenticated endpoint
- [ ] Verifies response does NOT include `Access-Control-Allow-Origin: https://attacker.com`
- [ ] Verifies response does NOT include `Access-Control-Allow-Credentials: true` with wildcard origin
- [ ] Configurable allowed origins list: `cors.allowed_origins` in `.swaggertester.yaml`
- [ ] Skipped for public (unauthenticated) endpoints

**Tasks:**
- [ ] Add origin rejection assertions to `CORSGenerator`
- [ ] Add `cors.allowed_origins` to config
- [ ] Write unit tests: rejected origin, allowed origin, wildcard misconfiguration

---

---

## V2 Summary

| Epic | Stories | Total Size |
|---|---|---|
| E-18: OAuth & Token Lifecycle | 5 stories | ~2 days |
| E-19: mTLS & Certificate Management | 4 stories | ~1.5 days |
| E-20: Multi-step Workflow Generator | 3 stories | ~2 days |
| E-21: State Machine Testing | 3 stories | ~1.5 days |
| E-22: Idempotency Testing | 2 stories | ~0.5 days |
| E-23: Pagination Coverage | 3 stories | ~1 day |
| E-24: Data Setup & Teardown | 3 stories | ~1.5 days |
| E-25: Contract Drift Detection | 3 stories | ~1.5 days |
| E-26: Mock-First Mode | 3 stories | ~2.5 days |
| E-27: Rate Limit & Resilience | 3 stories | ~1 day |
| E-28: CORS & Security Headers | 3 stories | ~1 day |
| **Total** | **35 stories** | **~16 days** |
