# Implementation Plan: AutoFill Prior Authorization Workflow

**Branch**: `001-pa-autofill-workflow` | **Date**: 2025-10-22 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-pa-autofill-workflow/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Build an AI-powered prior authorization workflow for GLP-1 and CGRP medications that retrieves patient clinical data from Epic EHR via FHIR, generates AI suggestions using Azure OpenAI (GPT-4.1), presents suggestions in FormCapture UI for provider review and editing, and submits completed forms to payers. The system supports draft saving, handles missing data gracefully, and uses a standardized internal form format with payer-specific translation at submission time.

## Technical Context

**Language/Version**: Python 3.11+ (backend services), TypeScript 4.9+ (FormCapture UI)
**Primary Dependencies**: Azure OpenAI SDK (GPT-4.1), FHIR Client Library, FastAPI (API layer), React (FormCapture UI)
**Storage**: MongoDB (PA request state, drafts, AI suggestions, audit logs)
**Container Orchestration**: Azure Kubernetes Service (AKS)
**Testing**: pytest (backend unit/integration), Jest (frontend unit), Pact (contract testing)
**Target Platform**: Azure cloud infrastructure (Linux containers on AKS)
**Project Type**: Web application (backend microservices + frontend UI)
**EHR Integration**: Epic EHR via FHIR R4 API
**AI Service**: Azure OpenAI Service (GPT-4.1)
**Performance Goals**: <5 sec FHIR data retrieval (95th percentile), <10 sec AI suggestion generation, 1000 concurrent provider sessions
**Constraints**: HIPAA compliance required, <200ms UI response time (p95), zero data loss on failures, 99.9% uptime SLA
**Scale/Scope**: Support 500+ concurrent providers, 10K+ PA requests per day, GLP-1 and CGRP therapeutic areas initially

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### I. Monorepo Architecture
- ✅ **PASS**: All modules (Data Ingestor, Agent Orchestrator, FormCapture UI, Audit Logging Service, Monitoring Dashboard) will reside in single repository
- ✅ Workspace structure will use Python/TypeScript workspace mechanisms
- ✅ Unified versioning and coordinated releases across all services

### II. Modular Design
- ✅ **PASS**: Architecture defines 5 discrete modules with clear boundaries:
  - Data Ingestor (FHIR integration)
  - Agent Orchestrator (AI suggestion generation)
  - FormCapture UI (provider interface)
  - Audit Logging Service (compliance tracking)
  - Monitoring Dashboard (observability)
- ✅ Each module has single responsibility and explicit dependencies
- ✅ Modules can be tested independently

### III. Testing Standards
- ✅ **PASS**: Testing strategy defined:
  - pytest for backend unit/integration tests
  - Jest for frontend unit tests
  - Pact for contract tests between services
  - Target 80%+ coverage for critical paths
- ✅ CI/CD will run all tests on every commit

### IV. Integration Testing
- ✅ **PASS**: Contract tests mandatory for:
  - Data Ingestor → Agent Orchestrator (clinical data contracts)
  - Agent Orchestrator → FormCapture UI (suggestion presentation)
  - FormCapture UI → Audit Logging Service (audit events)
  - All modules → Monitoring Dashboard (metrics/logs)
- ✅ Pact framework will be used for consumer-driven contracts

### V. Observability
- ✅ **PASS**: All modules will implement:
  - Structured JSON logging with consistent schema
  - Correlation IDs for request tracing across services
  - Metrics exposure (latency, error rates, throughput)
  - No PII/PHI in logs (HIPAA compliance)
- ✅ Monitoring Dashboard provides centralized observability

### VI. Versioning & Breaking Changes
- ✅ **PASS**: Semantic versioning will be followed
- ✅ API contracts versioned and stored in repository
- ✅ Breaking changes documented with migration guides
- ✅ Deprecation warnings before removal

### VII. Simplicity & YAGNI
- ⚠️ **REVIEW REQUIRED**: 5 modules for initial feature may exceed YAGNI principle
  - **Justification needed**: Why separate Audit Logging Service vs embedded logging?
  - **Justification needed**: Why separate Monitoring Dashboard vs existing CMM platform monitoring?
  - **Alternative**: Start with 3 modules (Data Ingestor, Agent Orchestrator, FormCapture UI) and add observability modules only when scale demands it

**GATE STATUS (Initial)**: ⚠️ CONDITIONAL PASS - Proceed to Phase 0 research, but must justify module count in Complexity Tracking

---

### Constitution Check Re-Evaluation (Post-Phase 1 Design)

**Re-check Date**: 2025-10-22 (after data-model.md, contracts/, quickstart.md generated)

#### Updated Assessment:

**I. Monorepo Architecture**: ✅ **CONFIRMED PASS**
- Project structure in plan.md shows all 5 services in single repository under `services/` and `frontend/`
- Shared contracts in `shared/contracts/` directory
- Workspace configuration will use Python/TypeScript workspace tooling

**II. Modular Design**: ✅ **CONFIRMED PASS**
- OpenAPI contracts define clear module boundaries (data-ingestor.yaml, agent-orchestrator.yaml, audit-logger.yaml, monitoring-dashboard.yaml)
- Data model shows explicit relationships between entities with foreign keys
- Each service has independent deployment manifests in `infrastructure/kubernetes/`

**III. Testing Standards**: ✅ **CONFIRMED PASS**
- Quickstart.md documents pytest for backend, Jest for frontend, Pact for contract tests
- Test directory structure defined in project layout (`tests/unit/`, `tests/integration/`, `tests/contract/`)
- CI/CD gates documented in constitution compliance section

**IV. Integration Testing**: ✅ **CONFIRMED PASS**
- Pact contracts specified in all OpenAPI specs (shared schemas in `components/schemas`)
- Contract test workflow documented in quickstart.md (generate consumer contracts, verify provider contracts)
- API versioning in all contracts (`/v1` path prefix)

**V. Observability**: ✅ **CONFIRMED PASS**
- All OpenAPI contracts include `X-Correlation-ID` header parameter
- Health check endpoints (`/health`, `/ready`) defined for all services
- Monitoring Dashboard API provides centralized metrics aggregation
- Structured logging with correlation IDs documented in research.md

**VI. Versioning & Breaking Changes**: ✅ **CONFIRMED PASS**
- All API contracts versioned (`/v1` paths)
- OpenAPI specs stored in `shared/contracts/` directory for versioning
- Breaking change protocol documented in constitution.md (followed in this plan)

**VII. Simplicity & YAGNI**: ✅ **PASS WITH JUSTIFICATION**
- Complexity Tracking table documents justification for 5 services
- HIPAA compliance requires isolated Audit Logging Service (regulatory requirement)
- 99.9% SLA requires dedicated Monitoring Dashboard with PA-specific metrics
- Justification accepted: Regulatory and SLA requirements override YAGNI preference for 3 modules

**FINAL GATE STATUS**: ✅ **FULL PASS** - All constitutional principles satisfied with documented justifications

**Ready to proceed to**: Phase 2 - Task Generation (`/speckit.tasks`)

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
services/
├── data-ingestor/              # FHIR integration service
│   ├── src/
│   │   ├── fhir_client.py
│   │   ├── data_mapper.py
│   │   └── api/
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   └── contract/
│   └── pyproject.toml
│
├── agent-orchestrator/         # AI suggestion generation service
│   ├── src/
│   │   ├── openai_client.py
│   │   ├── suggestion_engine.py
│   │   ├── prompt_builder.py
│   │   └── api/
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   └── contract/
│   └── pyproject.toml
│
├── audit-logger/               # Audit logging service
│   ├── src/
│   │   ├── audit_handler.py
│   │   ├── event_schema.py
│   │   └── api/
│   ├── tests/
│   └── pyproject.toml
│
└── monitoring-dashboard/       # Observability dashboard
    ├── src/
    │   ├── metrics_collector.py
    │   ├── log_aggregator.py
    │   └── api/
    ├── tests/
    └── pyproject.toml

frontend/
└── formcapture-ui/            # Provider interface
    ├── src/
    │   ├── components/
    │   │   ├── PAForm/
    │   │   ├── AISuggestion/
    │   │   └── DataSource/
    │   ├── services/
    │   │   ├── api-client.ts
    │   │   └── state-manager.ts
    │   └── pages/
    ├── tests/
    │   ├── unit/
    │   └── integration/
    └── package.json

shared/
├── contracts/                 # API contracts (OpenAPI specs)
│   ├── data-ingestor.yaml
│   ├── agent-orchestrator.yaml
│   ├── audit-logger.yaml
│   └── monitoring.yaml
└── schemas/                   # Shared data schemas
    ├── pa-request.json
    ├── clinical-data.json
    └── ai-suggestion.json

infrastructure/
├── kubernetes/                # AKS deployment manifests
│   ├── data-ingestor/
│   ├── agent-orchestrator/
│   ├── audit-logger/
│   ├── monitoring-dashboard/
│   └── formcapture-ui/
└── terraform/                 # Azure infrastructure
    ├── aks.tf
    ├── mongodb.tf
    └── openai.tf
```

**Structure Decision**: Web application structure with backend microservices and frontend UI. Five services deployed as independent containers on AKS, with shared contract definitions and schemas. This aligns with the user-specified module architecture (Data Ingestor, Agent Orchestrator, FormCapture UI, Audit Logging Service, Monitoring Dashboard).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| 5 services (exceeds typical 3-module pattern) | HIPAA compliance requires isolated Audit Logging Service for regulatory requirements. Monitoring Dashboard needed for 99.9% SLA observability at scale (500+ concurrent providers, 10K+ daily PA requests). | Embedded logging insufficient: HIPAA audit trails require tamper-proof, immutable storage separate from application databases. Existing CMM monitoring insufficient: PA-specific metrics (AI accuracy, FHIR latency, payer submission success rates) require domain-specific dashboards. |
