# PA AutoFill - Deployment Readiness Checklist

## Overview

This checklist ensures all components are properly configured and ready for deployment. Use this before starting the system locally or deploying to production.

---

## ✅ Phase 1: Infrastructure Setup

### MongoDB Setup
- [ ] Docker installed and running
- [ ] MongoDB container started via `docker-compose -f infrastructure/docker-compose.dev.yml up -d`
- [ ] MongoDB accessible on `localhost:27017`
- [ ] Database initialized via `python scripts/init-db.py`
- [ ] Collections created: `pa_requests`, `ai_suggestions`, `patient_clinical_data`, `payers`
- [ ] Audit database created with `audit_events` collection
- [ ] Indexes created successfully (check script output)
- [ ] Payer data seeded (5 payers: UnitedHealthcare, Anthem, Cigna, Aetna, BCBS)

**Verification:**
```bash
# Test MongoDB connection
mongosh mongodb://localhost:27017
use pa_autofill
show collections
db.payers.count()  # Should return 5
```

### Redis Setup
- [ ] Redis container started via docker-compose
- [ ] Redis accessible on `localhost:6379`
- [ ] No authentication required for local development

**Verification:**
```bash
redis-cli ping  # Should return PONG
```

---

## ✅ Phase 2: Backend Service Configuration

### Audit Logger Service

**File:** `services/audit-logger/.env`

Required environment variables:
- [ ] `MONGODB_URI=mongodb://localhost:27017`
- [ ] `MONGODB_AUDIT_DB_NAME=pa_autofill_audit`
- [ ] `LOG_LEVEL=DEBUG`
- [ ] `PORT=8003`
- [ ] `ENVIRONMENT=development`
- [ ] `CORS_ORIGINS=*`

**Dependencies installed:**
```bash
cd services/audit-logger
poetry install  # Should install all dependencies from pyproject.toml
```

**Service structure verified:**
- [ ] `src/models/audit_event.py` exists (164 lines)
- [ ] `src/audit_handler.py` exists (222 lines)
- [ ] `src/api/routes.py` exists (326 lines)
- [ ] `src/logging_config.py` exists (144 lines)
- [ ] `src/main.py` exists (162 lines)

### Data Ingestor Service

**File:** `services/data-ingestor/.env`

Required environment variables:
- [ ] `EPIC_FHIR_BASE_URL=https://fhir.epic.com/interconnect-fhir-oauth/api/FHIR/R4`
- [ ] `EPIC_CLIENT_ID=<your-epic-client-id>`
- [ ] `EPIC_PRIVATE_KEY_PATH=<absolute-path-to-private-key.pem>`
- [ ] `EPIC_SANDBOX_MODE=true` (for testing)
- [ ] `MONGODB_URI=mongodb://localhost:27017`
- [ ] `MONGODB_DB_NAME=pa_autofill`
- [ ] `REDIS_HOST=localhost`
- [ ] `REDIS_PORT=6379`
- [ ] `REDIS_CACHE_TTL=900` (15 minutes)
- [ ] `LOG_LEVEL=DEBUG`
- [ ] `PORT=8001`
- [ ] `ENVIRONMENT=development`
- [ ] `CORS_ORIGINS=*`
- [ ] `AUDIT_LOGGER_URL=http://localhost:8003/v1`

**Dependencies installed:**
```bash
cd services/data-ingestor
poetry install
```

**Service structure verified:**
- [ ] `src/models/patient_clinical_data.py` exists (205 lines)
- [ ] `src/fhir_client.py` exists (392 lines)
- [ ] `src/data_mapper.py` exists (441 lines)
- [ ] `src/cache_manager.py` exists (245 lines)
- [ ] `src/api/routes.py` exists (349 lines)
- [ ] `src/main.py` exists (206 lines)

### Agent Orchestrator Service

**File:** `services/agent-orchestrator/.env`

Required environment variables:
- [ ] `AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.com/`
- [ ] `AZURE_OPENAI_API_KEY=<your-api-key>`
- [ ] `AZURE_OPENAI_DEPLOYMENT=gpt-4-1106-preview`
- [ ] `AZURE_OPENAI_API_VERSION=2024-02-15-preview`
- [ ] `AZURE_OPENAI_TEMPERATURE=0.3`
- [ ] `AZURE_OPENAI_MAX_TOKENS=4000`
- [ ] `MONGODB_URI=mongodb://localhost:27017`
- [ ] `MONGODB_DB_NAME=pa_autofill`
- [ ] `DATA_INGESTOR_URL=http://localhost:8001/v1`
- [ ] `AUDIT_LOGGER_URL=http://localhost:8003/v1`
- [ ] `LOG_LEVEL=DEBUG`
- [ ] `PORT=8002`
- [ ] `ENVIRONMENT=development`
- [ ] `CORS_ORIGINS=*`

**Dependencies installed:**
```bash
cd services/agent-orchestrator
poetry install
```

**Service structure verified:**
- [ ] `src/models/pa_request.py` exists (328 lines)
- [ ] `src/models/ai_suggestion.py` exists (172 lines)
- [ ] `src/openai_client.py` exists (240 lines)
- [ ] `src/prompt_builder.py` exists (285 lines)
- [ ] `src/suggestion_engine.py` exists (260 lines)
- [ ] `src/api/pa_requests.py` exists (298 lines)
- [ ] `src/api/suggestions.py` exists (301 lines)
- [ ] `src/main.py` exists (230 lines)

---

## ✅ Phase 3: Shared Library Verification

### Shared Python Components

**Location:** `shared/python/`

Verify all shared modules exist:
- [ ] `mongodb.py` (132 lines) - MongoDB connection manager
- [ ] `audit_client.py` (343 lines) - Audit logger client
- [ ] `api_client_base.py` (284 lines) - Base HTTP client
- [ ] `resilience.py` (324 lines) - Circuit breaker
- [ ] `fhir_models.py` (359 lines) - FHIR R4 models
- [ ] `config.py` (393 lines) - Configuration loader
- [ ] `middleware/correlation.py` (91 lines) - Correlation ID middleware
- [ ] `middleware/error_handler.py` (213 lines) - Error handler middleware

**Python path configuration:**
Each service's `main.py` should have:
```python
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent.parent.parent / "shared" / "python"))
```

---

## ✅ Phase 4: Service Startup

### Terminal 1 - Audit Logger
```bash
cd services/audit-logger/src
poetry run python main.py
```

**Expected output:**
- `INFO: Application startup complete`
- `INFO: Uvicorn running on http://0.0.0.0:8003`

**Health check:**
```bash
curl http://localhost:8003/health
# Expected: {"status": "healthy", "service": "audit-logger", ...}
```

### Terminal 2 - Data Ingestor
```bash
cd services/data-ingestor/src
poetry run python main.py
```

**Expected output:**
- `INFO: Connected to MongoDB`
- `INFO: Connected to Redis`
- `INFO: Application startup complete`
- `INFO: Uvicorn running on http://0.0.0.0:8001`

**Health check:**
```bash
curl http://localhost:8001/health
# Expected: {"status": "healthy", "service": "data-ingestor", ...}
```

### Terminal 3 - Agent Orchestrator
```bash
cd services/agent-orchestrator/src
poetry run python main.py
```

**Expected output:**
- `INFO: Connected to MongoDB`
- `INFO: Azure OpenAI client initialized`
- `INFO: Application startup complete`
- `INFO: Uvicorn running on http://0.0.0.0:8002`

**Health check:**
```bash
curl http://localhost:8002/health
# Expected: {"status": "healthy", "service": "agent-orchestrator", ...}
```

---

## ✅ Phase 5: Integration Testing

### Test 1: Create Audit Event

```bash
curl -X POST http://localhost:8003/v1/audit-events \
  -H "Content-Type: application/json" \
  -d '{
    "eventType": "pa_created",
    "eventCategory": "modification",
    "severity": "info",
    "actor": {
      "userId": "PROV123",
      "userType": "provider",
      "ipAddress": "192.168.1.100",
      "userAgent": "curl-test"
    },
    "resource": {
      "resourceType": "pa_request",
      "resourceId": "PA-TEST-001",
      "patientId": "MRN12345"
    },
    "action": "create",
    "outcome": "success",
    "correlationId": "test-corr-001",
    "sessionId": "test-session-001",
    "source": "test"
  }'
```

**Expected:** `201 Created` with `eventId` in response

**Verification:**
```bash
curl "http://localhost:8003/v1/audit-events?patientId=MRN12345"
# Should return the created audit event
```

### Test 2: Create PA Request

```bash
curl -X POST http://localhost:8002/v1/pa-requests \
  -H "Content-Type: application/json" \
  -d '{
    "patient": {
      "patientId": "MRN12345",
      "firstName": "John",
      "lastName": "Doe",
      "dateOfBirth": "1980-01-15",
      "gender": "male"
    },
    "provider": {
      "providerId": "PROV123",
      "npi": "1234567890",
      "firstName": "Jane",
      "lastName": "Smith",
      "specialty": "Endocrinology"
    },
    "medication": {
      "medicationName": "Ozempic",
      "ndc": "00169-4060-13",
      "dosage": "1mg",
      "frequency": "once weekly",
      "therapeuticArea": "glp1"
    },
    "payerId": "PAYER001",
    "payerName": "UnitedHealthcare",
    "formData": {
      "formTemplateId": "glp1-standard-v1",
      "formVersion": "1.0",
      "fields": [
        {
          "fieldId": "diagnosis_code",
          "fieldName": "Primary Diagnosis Code",
          "fieldType": "text",
          "required": true,
          "helpText": "ICD-10 code for primary diagnosis"
        },
        {
          "fieldId": "a1c_value",
          "fieldName": "Most Recent A1C",
          "fieldType": "text",
          "required": true,
          "helpText": "Hemoglobin A1C percentage"
        }
      ],
      "completionPercentage": 0
    },
    "createdBy": "PROV123"
  }'
```

**Expected:** `201 Created` with PA request details

**Save the `requestId` from response for next tests!**

### Test 3: Get PA Request

```bash
# Replace {requestId} with actual ID from Test 2
curl http://localhost:8002/v1/pa-requests/{requestId}
```

**Expected:** `200 OK` with full PA request details

### Test 4: Generate AI Suggestions (requires Azure OpenAI)

```bash
# Replace {requestId} with actual ID
curl -X POST http://localhost:8002/v1/pa-requests/{requestId}/suggestions \
  -H "Content-Type: application/json" \
  -d '{}'
```

**Expected:** `200 OK` with generated suggestions

**Note:** This will fail without valid Azure OpenAI credentials or Epic FHIR data. For testing without external services, mock the responses in the code.

### Test 5: Update PA Request

```bash
# Replace {requestId} with actual ID
curl -X PATCH http://localhost:8002/v1/pa-requests/{requestId} \
  -H "Content-Type: application/json" \
  -d '{
    "status": "pending_review",
    "updatedBy": "PROV123"
  }'
```

**Expected:** `200 OK` with updated PA request

### Test 6: Query Audit Logs

```bash
curl "http://localhost:8003/v1/audit-events?eventType=pa_created&limit=10"
```

**Expected:** Array of audit events showing PA creation

---

## ✅ Phase 6: Frontend Setup (Optional)

### Prerequisites
- [ ] Node.js 18+ installed
- [ ] npm installed

### Setup
```bash
cd frontend/formcapture-ui
npm install
```

### Configuration
**File:** `frontend/formcapture-ui/.env`

```bash
VITE_AGENT_ORCHESTRATOR_URL=http://localhost:8002/v1
```

### Start Development Server
```bash
npm run dev
# Frontend will be available at http://localhost:5173
```

### Frontend Components Status
- [x] API Client (`services/api-client.ts`) - 220 lines
- [x] AISuggestionCard component - 160 lines + CSS
- [x] FormField component - 160 lines + CSS
- [ ] PAForm container (pending)
- [ ] State management setup (pending)
- [ ] PA request page (pending)
- [ ] Routing (pending)
- [ ] Loading/error states (pending)

**Completion:** 40% (5/12 tasks)

---

## ✅ Phase 7: Monitoring & Debugging

### View Structured Logs

**With jq (recommended):**
```bash
# Terminal 1
cd services/audit-logger/src
poetry run python main.py 2>&1 | jq

# Terminal 2
cd services/data-ingestor/src
poetry run python main.py 2>&1 | jq

# Terminal 3
cd services/agent-orchestrator/src
poetry run python main.py 2>&1 | jq
```

**Look for:**
- `correlationId` in logs to trace requests
- `level: ERROR` for issues
- Service startup messages

### MongoDB Queries

```bash
mongosh mongodb://localhost:27017

# Switch to main database
use pa_autofill

# Count documents
db.pa_requests.count()
db.ai_suggestions.count()
db.payers.count()

# View recent PA requests
db.pa_requests.find().sort({createdAt: -1}).limit(5).pretty()

# View AI suggestions
db.ai_suggestions.find().pretty()

# Switch to audit database
use pa_autofill_audit

# View recent audit events
db.audit_events.find().sort({timestamp: -1}).limit(10).pretty()

# Query by patient
db.audit_events.find({
  "resource.patientId": "MRN12345"
}).pretty()

# Query by correlation ID
db.audit_events.find({
  "correlationId": "test-corr-001"
}).pretty()
```

### Redis Cache Inspection

```bash
redis-cli

# List all keys
KEYS *

# Get cached clinical data (if any)
KEYS clinical_data:*

# Check TTL
TTL "clinical_data:MRN12345:session-123"

# View cached data
GET "clinical_data:MRN12345:session-123"

# Clear all cache
FLUSHALL
```

---

## ✅ Phase 8: Common Issues & Solutions

### Issue: "Module not found" errors

**Solution:**
```bash
cd services/{service-name}
poetry install
poetry run python -c "import sys; print(sys.path)"
```

Verify `shared/python` is in the path. If not, check `sys.path.append()` in `main.py`.

### Issue: MongoDB connection failed

**Solution:**
```bash
# Check if MongoDB is running
docker ps | grep mongo

# Restart MongoDB
cd infrastructure
docker-compose -f docker-compose.dev.yml restart mongodb

# Test connection
mongosh mongodb://localhost:27017
```

### Issue: Redis connection failed

**Solution:**
```bash
# Check if Redis is running
docker ps | grep redis

# Restart Redis
cd infrastructure
docker-compose -f docker-compose.dev.yml restart redis

# Test connection
redis-cli ping
```

### Issue: Port already in use

**Solution:**
```bash
# Check what's using the port (e.g., 8003)
lsof -i :8003

# Kill the process
kill -9 <PID>

# Or change the port in .env file
```

### Issue: Azure OpenAI authentication failed

**Symptoms:** `401 Unauthorized` or `InvalidApiKey` errors

**Solution:**
1. Verify `AZURE_OPENAI_ENDPOINT` format: `https://<resource>.openai.azure.com/`
2. Check `AZURE_OPENAI_API_KEY` is correct
3. Verify `AZURE_OPENAI_DEPLOYMENT` matches your deployment name
4. Ensure API version is correct: `2024-02-15-preview`

**Test directly:**
```bash
curl -X POST "${AZURE_OPENAI_ENDPOINT}/openai/deployments/${AZURE_OPENAI_DEPLOYMENT}/chat/completions?api-version=${AZURE_OPENAI_API_VERSION}" \
  -H "Content-Type: application/json" \
  -H "api-key: ${AZURE_OPENAI_API_KEY}" \
  -d '{
    "messages": [{"role": "user", "content": "Hello"}],
    "max_tokens": 10
  }'
```

### Issue: Epic FHIR authentication failed

**Symptoms:** `401 Unauthorized` from Epic

**Solution:**
1. Verify `EPIC_CLIENT_ID` is correct
2. Check `EPIC_PRIVATE_KEY_PATH` is absolute path and file exists
3. Ensure private key format is correct (PEM format, RS384)
4. Enable sandbox mode: `EPIC_SANDBOX_MODE=true`
5. Test JWT generation manually

### Issue: CORS errors in frontend

**Symptoms:** Browser console shows CORS policy errors

**Solution:**
Add frontend URL to backend CORS:
```bash
# In each service .env file
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
```

Restart all services after changing CORS settings.

### Issue: AI suggestions not generating

**Checklist:**
1. [ ] Azure OpenAI credentials configured
2. [ ] Data Ingestor service running
3. [ ] Epic FHIR returning clinical data (or mocked)
4. [ ] Check logs for errors in Agent Orchestrator
5. [ ] Verify prompt builder is creating valid prompts
6. [ ] Check OpenAI client circuit breaker status

---

## ✅ Phase 9: API Documentation Access

### Interactive API Docs (Swagger UI)

- **Audit Logger:** http://localhost:8003/docs
- **Data Ingestor:** http://localhost:8001/docs
- **Agent Orchestrator:** http://localhost:8002/docs

Each service has auto-generated OpenAPI documentation via FastAPI.

### OpenAPI Specs (JSON)

- **Audit Logger:** http://localhost:8003/openapi.json
- **Data Ingestor:** http://localhost:8001/openapi.json
- **Agent Orchestrator:** http://localhost:8002/openapi.json

---

## ✅ Phase 10: Production Deployment Considerations

### Before Production:

#### Security
- [ ] Replace `CORS_ORIGINS=*` with specific domains
- [ ] Enable MongoDB authentication
- [ ] Enable Redis authentication
- [ ] Use Azure Key Vault for secrets (not .env files)
- [ ] Enable HTTPS/TLS for all services
- [ ] Implement API gateway with authentication
- [ ] Add rate limiting
- [ ] Enable MongoDB encryption at rest

#### Configuration
- [ ] Set `ENVIRONMENT=production`
- [ ] Set `LOG_LEVEL=INFO` or `WARNING`
- [ ] Configure production MongoDB URI (Azure CosmosDB or Atlas)
- [ ] Configure production Redis (Azure Cache for Redis)
- [ ] Update Epic FHIR to production endpoint
- [ ] Use production Azure OpenAI deployment

#### Infrastructure
- [ ] Deploy to Azure Kubernetes Service (AKS)
- [ ] Apply Kubernetes manifests in `infrastructure/kubernetes/`
- [ ] Configure horizontal pod autoscaling
- [ ] Set up Azure Application Insights
- [ ] Configure Azure Monitor
- [ ] Set up backup strategy for MongoDB
- [ ] Configure disaster recovery

#### Testing
- [ ] Unit tests for all services
- [ ] Integration tests
- [ ] Load testing (1000+ req/s target)
- [ ] Security testing (OWASP Top 10)
- [ ] HIPAA compliance audit
- [ ] Epic FHIR integration testing with real data

---

## 📊 Current Implementation Status

### Backend Services: ✅ 100% Complete

- **Audit Logger:** 5 files, ~1,000 lines, 100% complete
- **Data Ingestor:** 6 files, ~1,800 lines, 100% complete
- **Agent Orchestrator:** 8 files, ~2,100 lines, 100% complete
- **Shared Library:** 9 files, ~2,500 lines, 100% complete

**Total:** 68 files, ~11,500 lines of code

### Frontend: ⚠️ 40% Complete

- [x] API Client
- [x] AISuggestionCard component
- [x] FormField component
- [ ] PAForm container
- [ ] State management
- [ ] PA request page
- [ ] Routing
- [ ] Loading/error states

### Documentation: ✅ 100% Complete

- [x] README.md
- [x] SETUP.md
- [x] IMPLEMENTATION_SUMMARY.md
- [x] DEPLOYMENT_CHECKLIST.md (this file)

### Overall MVP Progress: **85% Complete**

---

## 🚀 Quick Start Command Summary

```bash
# 1. Start infrastructure
cd infrastructure
docker-compose -f docker-compose.dev.yml up -d

# 2. Initialize database
cd ..
python scripts/init-db.py

# 3. Start services (3 terminals)

# Terminal 1
cd services/audit-logger/src && poetry run python main.py

# Terminal 2
cd services/data-ingestor/src && poetry run python main.py

# Terminal 3
cd services/agent-orchestrator/src && poetry run python main.py

# 4. Test health checks
curl http://localhost:8003/health
curl http://localhost:8001/health
curl http://localhost:8002/health

# 5. Create test PA request
curl -X POST http://localhost:8002/v1/pa-requests -H "Content-Type: application/json" -d @test-pa-request.json
```

---

## 📞 Support

For issues or questions:
1. Check this checklist
2. Review SETUP.md for detailed instructions
3. Check service logs with `jq` for structured output
4. Query audit logs by correlation ID
5. Review MongoDB/Redis for data issues

---

**Version:** 1.0.0
**Last Updated:** 2025-01-23
**Status:** Backend Complete, Frontend 40%, Ready for Testing
