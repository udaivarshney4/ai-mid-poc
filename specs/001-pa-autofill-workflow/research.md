# Research & Technical Decisions: AutoFill Prior Authorization Workflow

**Feature**: AutoFill Prior Authorization Workflow for GLP-1 & CGRP
**Date**: 2025-10-22
**Status**: Complete

## Overview

This document captures technical research, decisions, rationale, and alternatives considered for implementing the PA AutoFill workflow on Azure infrastructure with Epic EHR integration.

## Research Areas

### 1. Epic FHIR R4 Integration

**Decision**: Use Epic FHIR R4 API with OAuth 2.0 backend authentication

**Rationale**:
- Epic supports FHIR R4 (latest stable release) for clinical data access
- Backend OAuth 2.0 flow enables secure server-to-server integration without user login
- Epic App Orchard certification streamlines production deployment
- SMART on FHIR specification provides standardized authorization patterns

**Alternatives Considered**:
- **HL7v2/CDA integration**: Rejected due to legacy format, requires custom parsing, lacks modern resource representation
- **Epic Web Services API (Interconnect)**: Rejected due to proprietary format, limited cloud support compared to FHIR
- **FHIR STU3**: Rejected as Epic recommends R4 for new integrations; R4 has better Observation and MedicationRequest resources

**Implementation Notes**:
- Use `fhirclient` Python library (supports Epic FHIR endpoints)
- Required FHIR resources: Patient, Condition (diagnoses), MedicationRequest (current medications), Observation (labs/vitals), AllergyIntolerance
- Epic sandbox available for development testing
- Production requires Epic App Orchard registration and HIPAA BAA

**References**:
- Epic FHIR Documentation: https://fhir.epic.com/
- SMART Backend Services: https://hl7.org/fhir/smart-app-launch/backend-services.html

---

### 2. Azure OpenAI GPT-4.1 for AI Suggestions

**Decision**: Use Azure OpenAI Service with GPT-4.1 (gpt-4-1106-preview or later) deployment

**Rationale**:
- Azure OpenAI provides enterprise SLA, data residency guarantees, and HIPAA compliance
- GPT-4.1 supports 128K token context window (sufficient for full patient history + PA form)
- Azure integration with AKS via managed identity simplifies authentication
- Token-based pricing predictable for budget planning
- Azure Content Safety filters protect against inappropriate AI output

**Alternatives Considered**:
- **OpenAI API (public)**: Rejected due to lack of HIPAA BAA, data residency concerns, no enterprise SLA
- **GPT-3.5-turbo**: Rejected due to smaller context window (16K tokens insufficient for complex PA forms), lower accuracy on medical reasoning tasks
- **Azure AI Document Intelligence**: Rejected as it's designed for document extraction, not medical reasoning and text generation
- **Open-source LLMs (Llama, Mistral)**: Rejected due to self-hosting complexity, lack of medical training, no HIPAA compliance guarantees

**Implementation Notes**:
- Use `openai` Python SDK with Azure endpoint configuration
- Prompt engineering: Chain-of-thought prompting for clinical reasoning, structured output format for form fields
- Temperature 0.3 for deterministic suggestions (reduce variability)
- Max tokens ~4000 for typical PA form completion
- Implement retry logic with exponential backoff for rate limits
- Cache patient data retrieval to minimize redundant FHIR calls

**Prompt Structure**:
```
System: You are a clinical AI assistant helping providers complete prior authorization forms...
User: Patient clinical data: {diagnosis}, {medications}, {labs}. PA question: "{question}". Provide suggested answer with rationale.
Assistant: [structured JSON response with answer, confidence, rationale, source_references]
```

**References**:
- Azure OpenAI Documentation: https://learn.microsoft.com/en-us/azure/ai-services/openai/
- GPT-4 Technical Report: https://cdn.openai.com/papers/gpt-4.pdf

---

### 3. MongoDB for State Management

**Decision**: Use MongoDB Atlas on Azure with document-based schema

**Rationale**:
- Document model naturally maps to PA request structure (nested forms, variable fields, AI suggestions)
- Flexible schema supports evolving PA form requirements across payers without migration overhead
- Change streams enable real-time audit logging (capture all mutations)
- Native JSON support simplifies serialization from Python/TypeScript
- Azure-hosted Atlas provides HIPAA-eligible deployment with encryption at rest/in transit
- Horizontal scaling supports growth from 10K to 100K+ daily PA requests

**Alternatives Considered**:
- **PostgreSQL**: Rejected due to rigid schema requiring migrations for new PA forms, JSONB performance inferior to native document store at scale
- **Azure Cosmos DB (MongoDB API)**: Rejected due to higher cost (5x-10x), overkill for single-region deployment, vendor lock-in
- **Azure SQL Database**: Rejected due to relational model poor fit for hierarchical PA forms, complex joins for nested data
- **Redis**: Rejected as primary store (lacks durability guarantees for HIPAA), suitable only for caching layer

**Schema Design**:
- Collections: `pa_requests`, `ai_suggestions`, `audit_events`, `payer_configs`
- Indexing: Compound indexes on `provider_id + status + created_at` for dashboard queries
- TTL indexes for draft expiration (90 days)
- Separate database for audit logs (immutable, append-only)

**Data Retention**:
- PA requests: 7 years (HIPAA minimum retention)
- Audit logs: 7 years (compliance requirement)
- Drafts: 90 days (auto-expiration via TTL index)

**References**:
- MongoDB Atlas on Azure: https://www.mongodb.com/cloud/atlas/azure
- MongoDB HIPAA Compliance: https://www.mongodb.com/products/compliance

---

### 4. Azure Kubernetes Service (AKS) Orchestration

**Decision**: Use AKS with Standard tier, managed node pools, and Helm charts for deployment

**Rationale**:
- AKS provides managed Kubernetes control plane (reduces ops burden)
- Autoscaling (HPA + cluster autoscaler) handles variable load (peak hours for provider submissions)
- Azure Container Registry (ACR) integration simplifies image management
- Azure Monitor integration provides pod/container metrics out-of-box
- VNET integration enables private connectivity to MongoDB and Epic EHR endpoints
- Uptime SLA 99.95% with availability zones meets 99.9% feature requirement

**Alternatives Considered**:
- **Azure Container Instances (ACI)**: Rejected due to lack of orchestration, no auto-scaling, no service mesh support
- **Azure App Service**: Rejected due to limited control over networking, poor fit for multi-service architecture, scaling constraints
- **Azure Functions**: Rejected due to cold start latency (unacceptable for <200ms UI response), state management complexity
- **Self-managed Kubernetes**: Rejected due to ops overhead (control plane patching, etcd backups), no SLA guarantees

**AKS Configuration**:
- Node pool: Standard_D4s_v3 (4 vCPU, 16GB RAM) for compute-intensive AI workloads
- Autoscaling: 3-10 nodes based on CPU/memory utilization
- Networking: Azure CNI (pod-per-IP for network policy enforcement)
- Ingress: NGINX Ingress Controller with Azure Front Door for SSL termination
- Service Mesh: Istio for service-to-service mTLS and traffic management

**Deployment Strategy**:
- Blue-green deployments for zero-downtime updates
- Helm charts per service in `infrastructure/kubernetes/`
- ArgoCD for GitOps continuous deployment

**References**:
- AKS Best Practices: https://learn.microsoft.com/en-us/azure/aks/best-practices
- AKS HIPAA Compliance: https://learn.microsoft.com/en-us/azure/compliance/offerings/offering-hipaa-us

---

### 5. FastAPI for Backend Services

**Decision**: Use FastAPI framework for all Python backend services (Data Ingestor, Agent Orchestrator, Audit Logger, Monitoring Dashboard)

**Rationale**:
- Async/await support for non-blocking I/O (critical for FHIR and OpenAI API calls)
- Automatic OpenAPI schema generation simplifies contract testing (Pact integration)
- Pydantic models provide data validation and serialization (type safety)
- High performance (comparable to Node.js/Go for I/O-bound workloads)
- Active ecosystem with Azure SDK support

**Alternatives Considered**:
- **Flask**: Rejected due to lack of native async support, manual schema documentation, slower request handling
- **Django**: Rejected due to heavy ORM overhead (not using relational DB), framework complexity overkill for API services
- **Node.js/Express**: Rejected due to Python ecosystem preference for AI/ML libraries (OpenAI SDK, FHIR client libraries better in Python)

**API Design**:
- RESTful endpoints with versioned routes (`/v1/fhir/patient/{id}`)
- Request/response models using Pydantic BaseModel
- Middleware: CORS, request logging, correlation ID injection, rate limiting
- Health checks: `/health` (liveness), `/ready` (readiness)

**References**:
- FastAPI Documentation: https://fastapi.tiangolo.com/

---

### 6. React for FormCapture UI

**Decision**: Use React 18+ with TypeScript, React Hook Form for form state, and TanStack Query for API data fetching

**Rationale**:
- React component model aligns with modular design principle (reusable form fields, AI suggestion widgets)
- TypeScript provides type safety for API contracts (generate types from OpenAPI specs)
- React Hook Form minimizes re-renders (performance optimization for large PA forms)
- TanStack Query provides caching, optimistic updates, and error handling for API calls
- Large ecosystem supports accessibility (WCAG 2.1 AA) and HIPAA-compliant UI patterns

**Alternatives Considered**:
- **Vue.js**: Rejected due to smaller healthcare UI library ecosystem, team familiarity preference
- **Angular**: Rejected due to heavyweight framework, longer build times, steeper learning curve
- **Svelte**: Rejected due to smaller ecosystem, fewer enterprise-ready component libraries

**UI Architecture**:
- Component structure: Atomic design (atoms: TextField, Button; molecules: AISuggestionCard; organisms: PAForm)
- State management: React Context for global state (user session, theme), local state for form fields
- Styling: Tailwind CSS for utility-first styling, shadcn/ui for accessible component primitives
- Testing: Jest + React Testing Library for unit tests, Playwright for E2E tests

**Accessibility**:
- ARIA labels for screen readers (WCAG 2.1 AA compliance)
- Keyboard navigation support (tab order, focus management)
- Color contrast ratios meet accessibility standards

**References**:
- React Documentation: https://react.dev/
- React Hook Form: https://react-hook-form.com/
- TanStack Query: https://tanstack.com/query/

---

### 7. Pact for Contract Testing

**Decision**: Use Pact for consumer-driven contract testing between services

**Rationale**:
- Consumer-driven approach ensures UI and consumers define expectations (prevents backend breaking changes)
- Pact Broker provides centralized contract storage and verification results
- Supports async verification (contracts verified in CI without full integration environment)
- Python (pact-python) and TypeScript (pact-js) libraries available

**Contract Testing Strategy**:
- Consumer (FormCapture UI) defines expected API responses (pact generation)
- Provider (Agent Orchestrator, Data Ingestor) verifies contracts (pact verification)
- Contracts versioned and stored in `shared/contracts/` directory
- CI pipeline fails if provider breaks published contracts

**Alternatives Considered**:
- **Postman/Newman**: Rejected due to lack of consumer-driven model, manual contract maintenance
- **OpenAPI spec validation only**: Rejected as insufficient (doesn't validate behavior, only schema)
- **Full E2E tests only**: Rejected due to brittleness, slow feedback cycle, environment complexity

**References**:
- Pact Documentation: https://docs.pact.io/

---

### 8. Payer Submission Integration

**Decision**: Use direct payer API integration where available, fallback to HL7v2/X12 EDI for legacy payers

**Rationale**:
- Major payers (UnitedHealthcare, Anthem, Cigna) provide REST APIs for PA submission
- Modern API integration provides real-time status updates and error validation
- HL7v2/X12 EDI required for smaller regional payers without API support
- Standardized internal format (FR-020) enables adapter pattern per payer

**Implementation Notes**:
- Payer adapter registry: Map payer ID to submission adapter (API vs EDI)
- API adapters: Payer-specific client libraries for authentication and submission
- EDI adapters: Use `pyx12` library for X12 278 (PA request/response) transaction generation
- Status polling: Webhook registration where supported, polling fallback for EDI

**Payer API Coverage** (as of 2025):
- UnitedHealthcare: REST API (OAuth 2.0)
- Anthem: REST API (API key)
- Cigna: REST API (OAuth 2.0)
- Aetna: X12 EDI only
- Regional payers: X12 EDI only

**Alternatives Considered**:
- **Clearinghouse integration (Change Healthcare, Availity)**: Rejected due to added cost, latency, less control over submission flow
- **Fax submission**: Rejected as non-scalable, no automated status tracking

**References**:
- X12 278 Implementation Guide: https://x12.org/products/278-health-care-services-review

---

### 9. HIPAA Compliance Architecture

**Decision**: Implement end-to-end encryption, audit logging, access controls, and Azure compliance certifications

**Rationale**:
- HIPAA Technical Safeguards: Encryption (TLS 1.3 in transit, AES-256 at rest), access controls (RBAC), audit trails
- Azure services (AKS, OpenAI, MongoDB Atlas) provide HIPAA-eligible infrastructure with BAA
- Separate Audit Logging Service ensures immutable, tamper-proof compliance logs
- PHI de-identification in logs (correlation IDs only, no patient identifiers)

**HIPAA Controls**:
- **Encryption in transit**: TLS 1.3 for all service-to-service and client-to-service communication
- **Encryption at rest**: MongoDB encryption at rest, Azure Disk Encryption for AKS nodes
- **Access control**: Azure AD RBAC for provider authentication, service principals for service-to-service auth
- **Audit logging**: All PHI access logged (who, what, when, where), immutable append-only MongoDB collection
- **Session management**: 15-minute idle timeout, MFA for provider login
- **Data retention**: 7-year retention for PA requests and audit logs, automated deletion after retention period

**Audit Events**:
- PA request created, updated, submitted
- Clinical data retrieved from EHR
- AI suggestion generated and accepted/rejected by provider
- Form field edited by provider
- PHI accessed by user

**References**:
- HIPAA Security Rule: https://www.hhs.gov/hipaa/for-professionals/security/index.html
- Azure HIPAA Compliance: https://learn.microsoft.com/en-us/azure/compliance/offerings/offering-hipaa-us

---

### 10. Error Handling and Resilience

**Decision**: Implement circuit breaker pattern, exponential backoff retries, and graceful degradation

**Rationale**:
- External dependencies (Epic FHIR, Azure OpenAI) may experience transient failures
- Circuit breaker prevents cascading failures (e.g., if FHIR API is down, don't retry indefinitely)
- Graceful degradation: If AI suggestions fail, allow provider to continue with manual entry (FR-010)
- Retry with exponential backoff: Transient network errors resolved with retries

**Resilience Patterns**:
- **Circuit breaker**: Use `tenacity` library with failure threshold (5 failures in 60s triggers open circuit)
- **Retry**: Exponential backoff with jitter (1s, 2s, 4s, 8s max) for 429 rate limit and 5xx errors
- **Timeout**: 30s timeout for FHIR calls, 60s for OpenAI calls (long context processing)
- **Fallback**: If AI suggestions fail, display empty form fields with guidance text (FR-013)
- **Bulkhead**: Separate thread pools for FHIR vs OpenAI calls (prevent resource exhaustion)

**Error Messaging**:
- User-facing: "Unable to retrieve patient data. You can manually enter information or try again later."
- Internal logs: Full stack trace, correlation ID, request/response payloads (sanitized of PHI)

**References**:
- Resilience Patterns: https://docs.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker

---

### 11. Performance Optimization

**Decision**: Implement caching layer (Redis), query optimization, and async processing

**Rationale**:
- FHIR data retrieval is I/O bound (network latency to Epic servers)
- OpenAI API calls are compute-bound (GPT-4.1 inference latency ~10-15s for complex prompts)
- Caching patient data reduces redundant FHIR calls (patient demographics rarely change mid-session)
- Async processing enables concurrent AI suggestion generation for multi-field forms

**Optimization Strategies**:
- **Redis cache**: Cache FHIR patient data (TTL 15 minutes), reduce Epic API load
- **Batch AI calls**: Generate suggestions for multiple form fields in parallel (async/await)
- **Database indexing**: Compound indexes on MongoDB for dashboard queries (`provider_id + status + created_at`)
- **CDN**: Azure Front Door for static assets (FormCapture UI), reduce origin load
- **Lazy loading**: Fetch AI suggestion rationale only on user interaction (User Story 4)

**Performance Targets**:
- FHIR retrieval: <5s (p95) → achieved via caching + async calls
- AI suggestion: <10s (p95) → achieved via GPT-4.1 parallel inference
- UI response: <200ms (p95) → achieved via optimistic updates, TanStack Query caching

**References**:
- Azure Cache for Redis: https://learn.microsoft.com/en-us/azure/azure-cache-for-redis/

---

## Summary of Key Technologies

| Component | Technology | Rationale |
|-----------|-----------|-----------|
| EHR Integration | Epic FHIR R4 | Industry standard, OAuth 2.0 backend auth, Epic certification |
| AI Service | Azure OpenAI GPT-4.1 | HIPAA compliance, 128K context, enterprise SLA |
| Backend Framework | FastAPI | Async support, OpenAPI generation, Pydantic validation |
| Frontend Framework | React 18 + TypeScript | Component modularity, type safety, ecosystem |
| State Management | MongoDB Atlas | Document model, flexible schema, HIPAA-eligible |
| Orchestration | Azure Kubernetes Service | Managed control plane, autoscaling, 99.95% SLA |
| Contract Testing | Pact | Consumer-driven contracts, CI integration |
| Caching | Redis | Reduce FHIR/OpenAI load, improve latency |
| Monitoring | Azure Monitor + Custom Dashboard | Pod metrics, custom PA-specific metrics |
| Audit Logging | Separate MongoDB collection | Immutable, HIPAA compliance |

---

## Open Questions / Future Research

1. **Payer API credentials management**: How to securely rotate API keys for 10+ payers? → Azure Key Vault with automated rotation
2. **AI prompt versioning**: How to track prompt changes and correlate with suggestion accuracy? → Store prompt version in `ai_suggestions` collection
3. **Multi-language support**: Will PA forms need Spanish translation? → Defer to Phase 2 (not in initial scope)
4. **Offline capability**: Should providers work offline and sync later? → No, online-only for initial release (simplifies architecture)

---

**Research Complete**: 2025-10-22
**Next Phase**: Phase 1 - Data Model & Contract Design
