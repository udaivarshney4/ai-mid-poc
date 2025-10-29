# Tasks: AutoFill Prior Authorization Workflow

**Input**: Design documents from `/specs/001-pa-autofill-workflow/`
**Prerequisites**: plan.md (complete), spec.md (complete), research.md (complete), data-model.md (complete), contracts/ (complete)

**Tests**: Tests are NOT explicitly requested in the spec - test tasks omitted per template guidelines

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

Based on plan.md, this is a **web application** with backend microservices and frontend UI:
- Backend services: `services/{service-name}/src/`
- Frontend: `frontend/formcapture-ui/src/`
- Shared: `shared/contracts/` and `shared/schemas/`
- Infrastructure: `infrastructure/kubernetes/` and `infrastructure/terraform/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure for all 5 microservices

- [ ] T001 Create root project structure (services/, frontend/, shared/, infrastructure/, scripts/)
- [ ] T002 [P] Initialize Data Ingestor service with Python 3.11+ and FastAPI in services/data-ingestor/
- [ ] T003 [P] Initialize Agent Orchestrator service with Python 3.11+ and FastAPI in services/agent-orchestrator/
- [ ] T004 [P] Initialize Audit Logger service with Python 3.11+ and FastAPI in services/audit-logger/
- [ ] T005 [P] Initialize Monitoring Dashboard service with Python 3.11+ and FastAPI in services/monitoring-dashboard/
- [ ] T006 [P] Initialize FormCapture UI with React 18+ and TypeScript 4.9+ in frontend/formcapture-ui/
- [ ] T007 [P] Create shared OpenAPI contract schemas in shared/contracts/ (copy from specs/001-pa-autofill-workflow/contracts/)
- [ ] T008 [P] Create shared JSON schemas in shared/schemas/ (pa-request.json, clinical-data.json, ai-suggestion.json)
- [ ] T009 [P] Setup Python workspace with pyproject.toml in root for backend services
- [ ] T010 [P] Setup npm workspace with package.json in root for frontend
- [ ] T011 [P] Configure linting (flake8, black) for Python services
- [ ] T012 [P] Configure linting (ESLint, Prettier) for TypeScript frontend
- [ ] T013 Create database initialization script in scripts/init-db.py
- [ ] T014 Create Docker Compose file for local development in infrastructure/docker-compose.dev.yml (MongoDB, Redis)
- [ ] T015 [P] Setup Terraform configuration for Azure infrastructure in infrastructure/terraform/ (aks.tf, mongodb.tf, openai.tf)
- [ ] T016 [P] Create Kubernetes manifests for each service in infrastructure/kubernetes/{service-name}/

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Database & Storage

- [ ] T017 Create MongoDB connection manager in shared Python library (can be reused across services)
- [ ] T018 Define MongoDB collections and indexes per data-model.md (pa_requests, ai_suggestions, patient_clinical_data, audit_events, payers)
- [ ] T019 Implement MongoDB index creation (compound indexes, TTL indexes) in scripts/init-db.py
- [ ] T020 Seed payer configuration data (UnitedHealthcare, Anthem, Cigna, Aetna, Blue Cross) in scripts/init-db.py

### Audit Logger Service (Foundational - All Services Depend On This)

- [ ] T021 Create AuditEvent schema model in services/audit-logger/src/models/audit_event.py
- [ ] T022 Implement audit event handler in services/audit-logger/src/audit_handler.py
- [ ] T023 Implement POST /v1/audit-events endpoint in services/audit-logger/src/api/routes.py
- [ ] T024 Implement GET /v1/audit-events query endpoint in services/audit-logger/src/api/routes.py
- [ ] T025 [P] Implement /health and /ready endpoints in services/audit-logger/src/api/health.py
- [ ] T026 Add structured JSON logging with correlation IDs in services/audit-logger/src/logging_config.py
- [ ] T027 Create audit logger client library in shared/python/audit_client.py (for other services to call audit-logger)

### Shared Infrastructure

- [ ] T028 [P] Implement correlation ID middleware for FastAPI in shared/python/middleware/correlation.py
- [ ] T029 [P] Implement error handling middleware for FastAPI in shared/python/middleware/error_handler.py
- [ ] T030 [P] Create API client base class with retry logic in shared/python/api_client_base.py
- [ ] T031 [P] Implement circuit breaker pattern using tenacity in shared/python/resilience.py
- [ ] T032 [P] Create FHIR data models (Patient, Condition, MedicationRequest, Observation, AllergyIntolerance) in shared/python/fhir_models.py

### Configuration & Secrets

- [ ] T033 Create environment configuration loader in shared/python/config.py
- [ ] T034 Setup Azure Key Vault integration for secrets in shared/python/secrets_manager.py
- [ ] T035 Create .env.example files for all services (Data Ingestor, Agent Orchestrator, Audit Logger, Monitoring Dashboard, FormCapture UI)

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Provider Initiates PA with AI-Suggested Answers (Priority: P1) 🎯 MVP

**Goal**: Enable providers to create PA requests, retrieve patient clinical data from Epic FHIR, generate AI suggestions using Azure OpenAI, and display suggestions in FormCapture UI for review/editing.

**Independent Test**: Initiate a PA request for a GLP-1 medication, verify that patient data is retrieved, AI suggestions appear in the form, and the provider can review/edit them.

### Data Ingestor Service Implementation (US1)

- [ ] T036 [P] [US1] Create PatientClinicalData model in services/data-ingestor/src/models/patient_clinical_data.py
- [ ] T037 [US1] Implement Epic FHIR client with OAuth 2.0 backend authentication in services/data-ingestor/src/fhir_client.py
- [ ] T038 [US1] Implement FHIR resource mapper (raw FHIR → normalized clinical data) in services/data-ingestor/src/data_mapper.py
- [ ] T039 [US1] Implement Redis caching layer (15-minute TTL) in services/data-ingestor/src/cache_manager.py
- [ ] T040 [US1] Implement GET /v1/fhir/patient/{patientId}/clinical-data endpoint in services/data-ingestor/src/api/routes.py
- [ ] T041 [US1] Implement DELETE /v1/fhir/patient/{patientId}/clinical-data/cache endpoint in services/data-ingestor/src/api/routes.py
- [ ] T042 [P] [US1] Implement /health and /ready endpoints in services/data-ingestor/src/api/health.py
- [ ] T043 [US1] Add error handling for FHIR connection failures (circuit breaker, exponential backoff) in services/data-ingestor/src/fhir_client.py
- [ ] T044 [US1] Add audit logging for clinical data access events in services/data-ingestor/src/api/routes.py

### Agent Orchestrator Service Implementation (US1)

- [ ] T045 [P] [US1] Create PriorAuthorizationRequest model in services/agent-orchestrator/src/models/pa_request.py
- [ ] T046 [P] [US1] Create AISuggestion model in services/agent-orchestrator/src/models/ai_suggestion.py
- [ ] T047 [US1] Implement Azure OpenAI client with GPT-4.1 in services/agent-orchestrator/src/openai_client.py
- [ ] T048 [US1] Implement prompt builder for PA form questions in services/agent-orchestrator/src/prompt_builder.py (includes system prompt, chain-of-thought prompting, structured output format)
- [ ] T049 [US1] Implement AI suggestion engine in services/agent-orchestrator/src/suggestion_engine.py (orchestrates OpenAI calls, handles temperature 0.3, max tokens ~4000)
- [ ] T050 [US1] Implement POST /v1/pa-requests endpoint in services/agent-orchestrator/src/api/pa_requests.py (creates new PA request)
- [ ] T051 [US1] Implement GET /v1/pa-requests/{requestId} endpoint in services/agent-orchestrator/src/api/pa_requests.py
- [ ] T052 [US1] Implement PATCH /v1/pa-requests/{requestId} endpoint in services/agent-orchestrator/src/api/pa_requests.py (updates form data, status)
- [ ] T053 [US1] Implement POST /v1/pa-requests/{requestId}/suggestions endpoint in services/agent-orchestrator/src/api/suggestions.py (generates AI suggestions)
- [ ] T054 [US1] Implement POST /v1/pa-requests/{requestId}/suggestions/{suggestionId}/feedback endpoint in services/agent-orchestrator/src/api/suggestions.py
- [ ] T055 [P] [US1] Implement /health and /ready endpoints in services/agent-orchestrator/src/api/health.py
- [ ] T056 [US1] Add retry logic and error handling for Azure OpenAI calls in services/agent-orchestrator/src/openai_client.py
- [ ] T057 [US1] Add audit logging for PA creation, AI suggestion generation, and form field edits in services/agent-orchestrator/src/api/
- [ ] T058 [US1] Implement draft saving logic (isDraft=true, draftExpiresAt=90 days) in services/agent-orchestrator/src/api/pa_requests.py

### FormCapture UI Implementation (US1)

- [ ] T059 [P] [US1] Create PAForm component in frontend/formcapture-ui/src/components/PAForm/PAForm.tsx
- [ ] T060 [P] [US1] Create AISuggestion component in frontend/formcapture-ui/src/components/AISuggestion/AISuggestionCard.tsx (displays suggestion with confidence indicator)
- [ ] T061 [P] [US1] Create FormField component in frontend/formcapture-ui/src/components/PAForm/FormField.tsx (handles text, textarea, select, radio, checkbox, date inputs)
- [ ] T062 [US1] Implement API client for Agent Orchestrator in frontend/formcapture-ui/src/services/api-client.ts (uses TanStack Query for caching)
- [ ] T063 [US1] Implement state management for PA form data in frontend/formcapture-ui/src/services/state-manager.ts (React Context)
- [ ] T064 [US1] Create PA request initiation page in frontend/formcapture-ui/src/pages/PARequestPage.tsx
- [ ] T065 [US1] Implement form field population with AI suggestions in frontend/formcapture-ui/src/components/PAForm/PAForm.tsx
- [ ] T066 [US1] Implement provider edit/override functionality in frontend/formcapture-ui/src/components/PAForm/FormField.tsx (tracks source: ai_suggestion vs provider_entry)
- [ ] T067 [US1] Add visual distinction for AI-suggested vs provider-entered content (FR-006) in frontend/formcapture-ui/src/components/AISuggestion/AISuggestionCard.tsx
- [ ] T068 [US1] Implement therapeutic area selection (GLP-1 vs CGRP) in frontend/formcapture-ui/src/components/PAForm/TherapeuticAreaSelector.tsx
- [ ] T069 [US1] Add loading states and error handling for FHIR data retrieval in frontend/formcapture-ui/src/components/PAForm/PAForm.tsx
- [ ] T070 [US1] Implement draft saving button and auto-save functionality in frontend/formcapture-ui/src/components/PAForm/PAForm.tsx

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently. Provider can create PA requests, see AI suggestions, edit them, and save as draft.

---

## Phase 4: User Story 2 - Submit Completed PA to Payer (Priority: P2)

**Goal**: Enable providers to submit completed PA requests to payers (API or EDI) and receive submission confirmation with tracking reference.

**Independent Test**: Prepare a completed PA form (with or without AI suggestions) and verify successful submission to the payer system with confirmation receipt.

### Agent Orchestrator Service Enhancements (US2)

- [ ] T071 [P] [US2] Create Payer model in services/agent-orchestrator/src/models/payer.py
- [ ] T072 [US2] Implement payer adapter registry (maps payer ID to submission adapter) in services/agent-orchestrator/src/payers/adapter_registry.py
- [ ] T073 [P] [US2] Implement API submission adapter for UnitedHealthcare in services/agent-orchestrator/src/payers/api_adapters/uhc_adapter.py
- [ ] T074 [P] [US2] Implement API submission adapter for Anthem in services/agent-orchestrator/src/payers/api_adapters/anthem_adapter.py
- [ ] T075 [P] [US2] Implement API submission adapter for Cigna in services/agent-orchestrator/src/payers/api_adapters/cigna_adapter.py
- [ ] T076 [P] [US2] Implement EDI submission adapter (X12 278) for Aetna in services/agent-orchestrator/src/payers/edi_adapters/aetna_adapter.py (uses pyx12 library)
- [ ] T077 [US2] Implement payer-specific form format translator in services/agent-orchestrator/src/payers/format_translator.py (FR-020: standardized internal → payer-specific)
- [ ] T078 [US2] Implement PA form validation (required fields check) in services/agent-orchestrator/src/validators/pa_form_validator.py
- [ ] T079 [US2] Implement POST /v1/pa-requests/{requestId}/submit endpoint in services/agent-orchestrator/src/api/submissions.py
- [ ] T080 [US2] Add submission retry logic (exponential backoff for failures) in services/agent-orchestrator/src/api/submissions.py
- [ ] T081 [US2] Update PA request state transitions (pending_submission → submitted → failed) in services/agent-orchestrator/src/models/pa_request.py
- [ ] T082 [US2] Store submission tracking (submittedAt, trackingReference, submissionAttempts, lastError) in services/agent-orchestrator/src/api/submissions.py
- [ ] T083 [US2] Add audit logging for PA submission events in services/agent-orchestrator/src/api/submissions.py

### FormCapture UI Enhancements (US2)

- [ ] T084 [US2] Create submission confirmation dialog in frontend/formcapture-ui/src/components/PAForm/SubmissionConfirmationDialog.tsx
- [ ] T085 [US2] Implement submit button with validation in frontend/formcapture-ui/src/components/PAForm/SubmitButton.tsx (checks required fields before submission)
- [ ] T086 [US2] Display submission status and tracking reference in frontend/formcapture-ui/src/components/PAForm/SubmissionStatus.tsx
- [ ] T087 [US2] Implement PA request history view in frontend/formcapture-ui/src/pages/PARequestHistory.tsx (displays submission timestamp, payer, status)
- [ ] T088 [US2] Add error messaging for submission failures in frontend/formcapture-ui/src/components/PAForm/SubmissionErrorDialog.tsx (actionable guidance, retry option)
- [ ] T089 [US2] Implement resubmission functionality for failed PAs in frontend/formcapture-ui/src/components/PAForm/SubmitButton.tsx

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently. Provider can create PA requests with AI suggestions AND submit them to payers with confirmation.

---

## Phase 5: User Story 3 - Handle Missing or Incomplete EHR Data (Priority: P3)

**Goal**: Gracefully handle scenarios where patient clinical data is incomplete or missing from the EHR by indicating missing fields and allowing manual data entry.

**Independent Test**: Initiate a PA for a patient with sparse EHR data and verify that the system clearly indicates missing information and allows manual data entry without blocking the workflow.

### Data Ingestor Service Enhancements (US3)

- [ ] T090 [US3] Add missing data detection logic in services/data-ingestor/src/data_mapper.py (identifies which required fields are absent)
- [ ] T091 [US3] Enhance GET /v1/fhir/patient/{patientId}/clinical-data response to include missing data indicators in services/data-ingestor/src/api/routes.py

### Agent Orchestrator Service Enhancements (US3)

- [ ] T092 [US3] Update AI suggestion engine to handle missing data gracefully in services/agent-orchestrator/src/suggestion_engine.py (returns empty suggestion with guidance text)
- [ ] T093 [US3] Add missing data indicators to AI suggestion response in services/agent-orchestrator/src/api/suggestions.py (FR-013)
- [ ] T094 [US3] Implement validation that accepts manual entry without EHR source data in services/agent-orchestrator/src/validators/pa_form_validator.py

### FormCapture UI Enhancements (US3)

- [ ] T095 [US3] Display missing data indicators in FormField component in frontend/formcapture-ui/src/components/PAForm/FormField.tsx (e.g., "No EHR data available - manual entry required")
- [ ] T096 [US3] Add guidance text for fields lacking EHR data in frontend/formcapture-ui/src/components/PAForm/FormField.tsx (explains what information is needed)
- [ ] T097 [US3] Enhance validation error messages to clearly indicate which required fields are missing in frontend/formcapture-ui/src/components/PAForm/ValidationErrors.tsx
- [ ] T098 [US3] Implement pre-submission validation that prevents submission with actionable feedback in frontend/formcapture-ui/src/components/PAForm/SubmitButton.tsx

**Checkpoint**: All user stories 1, 2, and 3 should now be independently functional. System handles incomplete EHR data gracefully.

---

## Phase 6: User Story 4 - Review AI Suggestion Rationale and Source Data (Priority: P3)

**Goal**: Provide transparency by allowing providers to view clinical rationale and source data references for AI suggestions to verify clinical appropriateness.

**Independent Test**: View AI suggestions and access the supporting rationale/source data references to verify traceability and clinical relevance.

### Agent Orchestrator Service Enhancements (US4)

- [ ] T099 [US4] Enhance AI suggestion engine to include detailed sourceReferences in services/agent-orchestrator/src/suggestion_engine.py (sourceType, resourceId, displayText, date, value)
- [ ] T100 [US4] Implement GET /v1/pa-requests/{requestId}/suggestions/{suggestionId}/rationale endpoint in services/agent-orchestrator/src/api/suggestions.py (lazy-loaded for performance)

### FormCapture UI Enhancements (US4)

- [ ] T101 [US4] Create RationalePopover component in frontend/formcapture-ui/src/components/AISuggestion/RationalePopover.tsx (displays when provider clicks/hovers on suggestion)
- [ ] T102 [US4] Create SourceDataReference component in frontend/formcapture-ui/src/components/AISuggestion/SourceDataReference.tsx (shows original clinical data: lab result, diagnosis, medication)
- [ ] T103 [US4] Display AI confidence level indicator in frontend/formcapture-ui/src/components/AISuggestion/ConfidenceIndicator.tsx (low/medium/high, encourages review if low)
- [ ] T104 [US4] Implement click/hover interaction to show rationale in frontend/formcapture-ui/src/components/AISuggestion/AISuggestionCard.tsx
- [ ] T105 [US4] Display source data references in rationale popover in frontend/formcapture-ui/src/components/AISuggestion/RationalePopover.tsx

**Checkpoint**: All 4 user stories should now be independently functional. Providers can review AI rationale and source data for transparency.

---

## Phase 7: Monitoring Dashboard Service (Cross-Cutting Observability)

**Purpose**: Provide PA-specific metrics, service health monitoring, and log aggregation for all services

- [ ] T106 [P] Create metrics collector in services/monitoring-dashboard/src/metrics_collector.py (queries MongoDB for PA metrics)
- [ ] T107 [P] Create log aggregator in services/monitoring-dashboard/src/log_aggregator.py (aggregates logs from all services)
- [ ] T108 [P] Implement GET /v1/metrics/pa-workflow endpoint in services/monitoring-dashboard/src/api/metrics.py
- [ ] T109 [P] Implement GET /v1/metrics/ai-suggestions endpoint in services/monitoring-dashboard/src/api/metrics.py
- [ ] T110 [P] Implement GET /v1/metrics/fhir-integration endpoint in services/monitoring-dashboard/src/api/metrics.py
- [ ] T111 [P] Implement GET /v1/metrics/payer-submissions endpoint in services/monitoring-dashboard/src/api/metrics.py
- [ ] T112 [P] Implement GET /v1/services/status endpoint in services/monitoring-dashboard/src/api/health_status.py (polls all services)
- [ ] T113 [P] Implement GET /v1/logs endpoint in services/monitoring-dashboard/src/api/logs.py (search and filter logs)
- [ ] T114 [P] Implement /health and /ready endpoints in services/monitoring-dashboard/src/api/health.py

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories and production readiness

### Security & Compliance

- [ ] T115 [P] Implement JWT authentication middleware for all backend services in shared/python/middleware/auth.py
- [ ] T116 [P] Implement RBAC for provider access control in shared/python/middleware/rbac.py
- [ ] T117 Add PHI de-identification in logs (no patient identifiers, correlation IDs only) across all services
- [ ] T118 Implement 15-minute idle session timeout in frontend/formcapture-ui/src/services/session-manager.ts
- [ ] T119 Add HIPAA compliance validation (encryption at rest/in transit, audit trails) across all services

### Performance & Reliability

- [ ] T120 [P] Implement request rate limiting for all API endpoints in shared/python/middleware/rate_limiter.py
- [ ] T121 [P] Add metrics instrumentation (Prometheus format) for all services in shared/python/metrics.py
- [ ] T122 Optimize MongoDB queries with explain() analysis and add missing indexes
- [ ] T123 Implement connection pooling for MongoDB and Redis across all services
- [ ] T124 Add health check probes (liveness, readiness) to all Kubernetes manifests in infrastructure/kubernetes/

### Deployment & Infrastructure

- [ ] T125 [P] Create Kubernetes deployment manifests for Data Ingestor in infrastructure/kubernetes/data-ingestor/deployment.yaml
- [ ] T126 [P] Create Kubernetes deployment manifests for Agent Orchestrator in infrastructure/kubernetes/agent-orchestrator/deployment.yaml
- [ ] T127 [P] Create Kubernetes deployment manifests for Audit Logger in infrastructure/kubernetes/audit-logger/deployment.yaml
- [ ] T128 [P] Create Kubernetes deployment manifests for Monitoring Dashboard in infrastructure/kubernetes/monitoring-dashboard/deployment.yaml
- [ ] T129 [P] Create Kubernetes deployment manifests for FormCapture UI in infrastructure/kubernetes/formcapture-ui/deployment.yaml
- [ ] T130 [P] Configure Kubernetes Ingress (NGINX) with TLS termination in infrastructure/kubernetes/ingress.yaml
- [ ] T131 [P] Create Helm charts for each service in infrastructure/helm/{service-name}/
- [ ] T132 Setup ArgoCD for GitOps continuous deployment in infrastructure/argocd/

### Documentation & Testing Infrastructure

- [ ] T133 [P] Update README.md with quickstart instructions (run quickstart.md validation)
- [ ] T134 [P] Create API documentation using Swagger UI for all services (served at /docs endpoints)
- [ ] T135 [P] Setup pytest configuration and test fixtures in services/{service}/tests/conftest.py
- [ ] T136 [P] Setup Jest configuration and test utilities in frontend/formcapture-ui/tests/setup.ts
- [ ] T137 [P] Create Pact contract test setup for Data Ingestor → Agent Orchestrator in services/agent-orchestrator/tests/contract/
- [ ] T138 [P] Create Pact contract test setup for Agent Orchestrator → FormCapture UI in frontend/formcapture-ui/tests/pact/
- [ ] T139 Setup CI/CD pipeline (GitHub Actions) for all services in .github/workflows/ci.yml

### Code Quality & Cleanup

- [ ] T140 Run security vulnerability scan (Dependabot, Snyk) on all dependencies
- [ ] T141 Perform code review and refactoring across all services (DRY, SOLID principles)
- [ ] T142 Add comprehensive docstrings and type hints to all Python modules
- [ ] T143 Add JSDoc comments to all TypeScript modules
- [ ] T144 Run performance profiling and optimize critical paths (FHIR retrieval, AI generation)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup (Phase 1) - BLOCKS all user stories
- **User Stories (Phases 3-6)**: All depend on Foundational phase completion
  - User Story 1 (Phase 3): Can start after Foundational (Phase 2) - No dependencies on other stories
  - User Story 2 (Phase 4): Can start after Foundational (Phase 2) - Builds on US1 but should be independently testable
  - User Story 3 (Phase 5): Can start after Foundational (Phase 2) - Enhances US1 but should be independently testable
  - User Story 4 (Phase 6): Can start after Foundational (Phase 2) - Enhances US1 but should be independently testable
- **Monitoring Dashboard (Phase 7)**: Depends on at least US1 completion (needs PA workflow to monitor)
- **Polish (Phase 8)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: CRITICAL PATH - Required for MVP
  - Can start after Foundational (Phase 2)
  - No dependencies on other stories
  - Implements core PA workflow: create request, retrieve FHIR data, generate AI suggestions, display in UI

- **User Story 2 (P2)**: Completes business workflow
  - Can start after Foundational (Phase 2)
  - Builds on US1 (extends Agent Orchestrator, FormCapture UI)
  - Adds payer submission capability
  - Should be independently testable (can test submission with manually created PA)

- **User Story 3 (P3)**: Robustness enhancement
  - Can start after Foundational (Phase 2)
  - Enhances US1 (graceful handling of missing data)
  - Should be independently testable (test with incomplete patient data)

- **User Story 4 (P3)**: Transparency enhancement
  - Can start after Foundational (Phase 2)
  - Enhances US1 (adds rationale/source data display)
  - Should be independently testable (test rationale retrieval and display)

### Within Each User Story

- Services before UI (backend endpoints must exist before frontend can call them)
- Models before services (data structures before business logic)
- Core functionality before enhancements
- All tasks within a story phase must complete before moving to next story

### Parallel Opportunities

**Phase 1: Setup**
- ALL tasks marked [P] can run in parallel (T002-T006, T007-T008, T009-T012, T015-T016)
- Different services can be initialized simultaneously

**Phase 2: Foundational**
- Database tasks (T017-T020) sequential
- Audit Logger tasks (T021-T027) sequential within service
- Shared infrastructure tasks (T028-T032) can run in parallel [P]
- Configuration tasks (T033-T035) can run in parallel [P]

**User Story 1 (Phase 3)**
- Data Ingestor models (T036) and Agent Orchestrator models (T045, T046) can run in parallel [P]
- FormCapture UI components (T059, T060, T061) can run in parallel [P]
- Services can be developed in parallel by different team members (Data Ingestor, Agent Orchestrator, FormCapture UI)

**User Story 2 (Phase 4)**
- Payer adapters (T073-T076) can run in parallel [P]
- Frontend components can be developed in parallel with backend adapters

**User Story 3 & 4 (Phases 5-6)**
- Can be developed in parallel by different team members (different files, no conflicts)

**Phase 7: Monitoring Dashboard**
- All metrics endpoints (T106-T113) can run in parallel [P]

**Phase 8: Polish**
- Most security, performance, deployment, and documentation tasks can run in parallel [P]

---

## Parallel Example: User Story 1

```bash
# Launch Data Ingestor, Agent Orchestrator, and FormCapture UI development in parallel:

# Team Member A: Data Ingestor Service
Task T036: [P] [US1] Create PatientClinicalData model
Task T037-T044: Implement FHIR client, mapper, endpoints

# Team Member B: Agent Orchestrator Service
Task T045: [P] [US1] Create PriorAuthorizationRequest model
Task T046: [P] [US1] Create AISuggestion model
Task T047-T058: Implement OpenAI client, suggestion engine, endpoints

# Team Member C: FormCapture UI
Task T059: [P] [US1] Create PAForm component
Task T060: [P] [US1] Create AISuggestion component
Task T061: [P] [US1] Create FormField component
Task T062-T070: Implement API client, state management, pages

# All three streams converge when US1 is integrated and tested
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T016)
2. Complete Phase 2: Foundational (T017-T035) - **CRITICAL BLOCKER**
3. Complete Phase 3: User Story 1 (T036-T070)
4. **STOP and VALIDATE**: Test User Story 1 independently
   - Initiate PA request for GLP-1 medication
   - Verify FHIR data retrieval from Epic sandbox
   - Verify AI suggestions generated by Azure OpenAI
   - Verify provider can review and edit suggestions in UI
   - Verify draft saving works
5. Deploy to staging environment
6. Demo to stakeholders

**Estimated MVP Task Count**: 70 tasks (Setup + Foundational + User Story 1)

### Incremental Delivery

1. **Foundation** (T001-T035): Setup + Foundational → Infrastructure ready
2. **MVP** (T036-T070): Add User Story 1 → Test independently → Deploy/Demo
   - **Value delivered**: Providers can create PA requests with AI suggestions, reducing data entry time by 50%
3. **Business Complete** (T071-T089): Add User Story 2 → Test independently → Deploy/Demo
   - **Value delivered**: Complete PA workflow end-to-end, submit to payers
4. **Robustness** (T090-T098): Add User Story 3 → Test independently → Deploy/Demo
   - **Value delivered**: System works with incomplete EHR data
5. **Transparency** (T099-T105): Add User Story 4 → Test independently → Deploy/Demo
   - **Value delivered**: Providers trust AI suggestions with source data visibility
6. **Observability** (T106-T114): Add Monitoring Dashboard → Production-ready
7. **Polish** (T115-T144): Security, performance, documentation → Production hardening

Each increment adds measurable value without breaking previous functionality.

### Parallel Team Strategy

With 3+ developers:

1. **Week 1-2**: Entire team completes Setup + Foundational together (T001-T035)
2. **Week 3-6**: Once Foundational is done, split into parallel workstreams:
   - **Developer A**: Data Ingestor Service (T036-T044)
   - **Developer B**: Agent Orchestrator Service (T045-T058)
   - **Developer C**: FormCapture UI (T059-T070)
3. **Week 7**: Integration testing of User Story 1, demo MVP
4. **Week 8-10**: Parallel workstreams again:
   - **Developer A**: User Story 2 backend (T071-T083)
   - **Developer B**: User Story 2 frontend (T084-T089)
   - **Developer C**: User Story 3 (T090-T098) or User Story 4 (T099-T105)
5. **Week 11**: Integration testing, production deployment prep
6. **Week 12**: Polish and monitoring (T106-T144)

---

## Task Summary

**Total Task Count**: 144 tasks

**Task Count by Phase**:
- Phase 1 (Setup): 16 tasks
- Phase 2 (Foundational): 19 tasks (CRITICAL BLOCKER)
- Phase 3 (User Story 1 - P1 MVP): 35 tasks
- Phase 4 (User Story 2 - P2): 19 tasks
- Phase 5 (User Story 3 - P3): 9 tasks
- Phase 6 (User Story 4 - P3): 7 tasks
- Phase 7 (Monitoring Dashboard): 9 tasks
- Phase 8 (Polish): 30 tasks

**Parallelizable Tasks**: 67 tasks marked [P] (46% can run in parallel with proper team coordination)

**MVP Scope** (Recommended): Phases 1-3 only (70 tasks, User Story 1 complete)
- Delivers core value: AI-powered PA form suggestions
- Independently testable and deployable
- Can gather user feedback before building full workflow

**Independent Test Criteria**:
- **US1**: Initiate PA, verify FHIR retrieval, AI suggestions, provider editing, draft saving
- **US2**: Submit completed PA form, verify payer submission, tracking reference, status updates
- **US3**: Test with incomplete patient data, verify missing data indicators, manual entry allowed
- **US4**: View AI suggestions, access rationale, verify source data references displayed

**Format Validation**: ✅ All 144 tasks follow strict checklist format (checkbox, ID, optional [P], optional [Story], description with file paths)

---

## Notes

- [P] tasks = different files, no dependencies - can run in parallel
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Foundational phase (Phase 2) BLOCKS all user stories - must complete first
- MVP recommendation: Stop after User Story 1, validate, then proceed
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- All file paths are absolute based on project structure in plan.md
- Tests omitted per template guidelines (not explicitly requested in spec)
