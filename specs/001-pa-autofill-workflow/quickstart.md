# Quickstart Guide: AutoFill Prior Authorization Workflow

**Feature**: AutoFill Prior Authorization Workflow for GLP-1 & CGRP
**Date**: 2025-10-22
**Target Audience**: Developers setting up local development environment

## Overview

This guide walks you through setting up a local development environment for the PA AutoFill workflow, including all five services (Data Ingestor, Agent Orchestrator, FormCapture UI, Audit Logger, Monitoring Dashboard).

**Prerequisites**:
- Python 3.11+
- Node.js 18+ and npm
- Docker & Docker Compose
- MongoDB (via Docker)
- Redis (via Docker)
- Azure subscription (for OpenAI and Epic FHIR sandbox access)
- Git

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        FormCapture UI                           │
│                    (React + TypeScript)                         │
│                    http://localhost:3000                        │
└───────────┬─────────────────────────────────────────────────────┘
            │
            │ REST API calls
            │
            ▼
┌───────────────────────────────────────────────────────────────────┐
│                    Agent Orchestrator                             │
│                  (FastAPI + Python 3.11)                          │
│                    http://localhost:8002                          │
│  - PA request management                                          │
│  - AI suggestion generation (Azure OpenAI)                        │
└───────┬──────────────────────────────┬────────────────────────────┘
        │                              │
        │                              │ Audit logging
        │                              │
        ▼                              ▼
┌───────────────────────┐    ┌───────────────────────┐
│   Data Ingestor       │    │   Audit Logger        │
│ (FastAPI + Python)    │    │ (FastAPI + Python)    │
│ http://localhost:8001 │    │ http://localhost:8003 │
│ - Epic FHIR R4        │    │ - HIPAA audit logs    │
└───────────────────────┘    └───────────────────────┘
        │                              │
        │                              │
        ▼                              ▼
┌───────────────────────────────────────────────────────────────────┐
│                    MongoDB Atlas / Local                          │
│  - pa_requests (PA state)                                         │
│  - ai_suggestions (AI outputs)                                    │
│  - audit_events (immutable logs)                                  │
│  - patient_clinical_data (cache, TTL 15min)                       │
└───────────────────────────────────────────────────────────────────┘

┌───────────────────────────────────────────────────────────────────┐
│                  Monitoring Dashboard                             │
│                (FastAPI + Python 3.11)                            │
│                  http://localhost:8004                            │
│  - Metrics aggregation                                            │
│  - Service health monitoring                                      │
└───────────────────────────────────────────────────────────────────┘
```

---

## Step 1: Clone Repository and Setup Workspace

```bash
# Clone the repository
git clone https://github.com/your-org/aisys.git
cd aisys

# Checkout the PA AutoFill feature branch
git checkout 001-pa-autofill-workflow

# Verify project structure
ls -la
# Expected: services/, frontend/, shared/, infrastructure/, specs/
```

---

## Step 2: Start Dependencies (MongoDB & Redis)

```bash
# Start MongoDB and Redis using Docker Compose
docker-compose -f infrastructure/docker-compose.dev.yml up -d

# Verify containers are running
docker ps
# Expected: mongodb (port 27017), redis (port 6379)

# Verify MongoDB connection
mongosh mongodb://localhost:27017
# > show dbs
# > exit
```

**MongoDB Collections** (auto-created on first insert):
- `pa_requests`
- `ai_suggestions`
- `patient_clinical_data`
- `audit_events`
- `payers`

---

## Step 3: Configure Environment Variables

Create `.env` files for each service:

### Data Ingestor `.env`

```bash
# Create .env file
cat > services/data-ingestor/.env <<EOF
# Epic FHIR Configuration
EPIC_FHIR_BASE_URL=https://fhir.epic.com/interconnect-fhir-oauth/api/FHIR/R4
EPIC_CLIENT_ID=your-epic-client-id
EPIC_PRIVATE_KEY_PATH=/path/to/epic-private-key.pem
EPIC_SANDBOX_MODE=true

# MongoDB Configuration
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=pa_autofill

# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_CACHE_TTL=900

# Service Configuration
LOG_LEVEL=DEBUG
PORT=8001
EOF
```

### Agent Orchestrator `.env`

```bash
cat > services/agent-orchestrator/.env <<EOF
# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-azure-openai-key
AZURE_OPENAI_DEPLOYMENT=gpt-4-1106-preview
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# MongoDB Configuration
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=pa_autofill

# Data Ingestor Service
DATA_INGESTOR_URL=http://localhost:8001/v1

# Audit Logger Service
AUDIT_LOGGER_URL=http://localhost:8003/v1

# Service Configuration
LOG_LEVEL=DEBUG
PORT=8002
EOF
```

### Audit Logger `.env`

```bash
cat > services/audit-logger/.env <<EOF
# MongoDB Configuration (separate DB for audit logs)
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=pa_autofill_audit

# Service Configuration
LOG_LEVEL=INFO
PORT=8003
EOF
```

### Monitoring Dashboard `.env`

```bash
cat > services/monitoring-dashboard/.env <<EOF
# MongoDB Configuration
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=pa_autofill
MONGODB_AUDIT_DB_NAME=pa_autofill_audit

# Service URLs (for health checks)
DATA_INGESTOR_URL=http://localhost:8001/v1
AGENT_ORCHESTRATOR_URL=http://localhost:8002/v1
AUDIT_LOGGER_URL=http://localhost:8003/v1

# Service Configuration
LOG_LEVEL=INFO
PORT=8004
EOF
```

### FormCapture UI `.env`

```bash
cat > frontend/formcapture-ui/.env <<EOF
# API Configuration
REACT_APP_AGENT_ORCHESTRATOR_URL=http://localhost:8002/v1
REACT_APP_DATA_INGESTOR_URL=http://localhost:8001/v1
REACT_APP_AUDIT_LOGGER_URL=http://localhost:8003/v1

# Feature Flags
REACT_APP_ENABLE_AI_SUGGESTIONS=true
REACT_APP_ENABLE_DRAFT_SAVING=true

# Service Configuration
PORT=3000
EOF
```

---

## Step 4: Install Dependencies

### Backend Services (Python)

```bash
# Data Ingestor
cd services/data-ingestor
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cd ../..

# Agent Orchestrator
cd services/agent-orchestrator
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cd ../..

# Audit Logger
cd services/audit-logger
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cd ../..

# Monitoring Dashboard
cd services/monitoring-dashboard
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cd ../..
```

### Frontend (TypeScript/React)

```bash
cd frontend/formcapture-ui
npm install
cd ../..
```

---

## Step 5: Initialize Database Schema

```bash
# Run database initialization script
python scripts/init-db.py

# This script:
# - Creates MongoDB collections
# - Creates indexes (compound, TTL, etc.)
# - Seeds payer configuration data
# - Validates connection to MongoDB
```

**Expected Output**:
```
✓ Connected to MongoDB
✓ Created collection: pa_requests
✓ Created collection: ai_suggestions
✓ Created collection: patient_clinical_data
✓ Created collection: audit_events
✓ Created collection: payers
✓ Created indexes
✓ Seeded 5 payers (UnitedHealthcare, Anthem, Cigna, Aetna, Blue Cross)
Database initialization complete!
```

---

## Step 6: Start Services

Open **5 terminal windows** (one per service):

### Terminal 1: Data Ingestor

```bash
cd services/data-ingestor
source venv/bin/activate
uvicorn src.main:app --reload --port 8001
```

**Expected Output**:
```
INFO:     Uvicorn running on http://127.0.0.1:8001
INFO:     Application startup complete.
```

### Terminal 2: Agent Orchestrator

```bash
cd services/agent-orchestrator
source venv/bin/activate
uvicorn src.main:app --reload --port 8002
```

### Terminal 3: Audit Logger

```bash
cd services/audit-logger
source venv/bin/activate
uvicorn src.main:app --reload --port 8003
```

### Terminal 4: Monitoring Dashboard

```bash
cd services/monitoring-dashboard
source venv/bin/activate
uvicorn src.main:app --reload --port 8004
```

### Terminal 5: FormCapture UI

```bash
cd frontend/formcapture-ui
npm start
```

**Expected Output**:
```
Compiled successfully!

You can now view formcapture-ui in the browser.

  Local:            http://localhost:3000
  On Your Network:  http://192.168.1.x:3000
```

---

## Step 7: Verify Services are Running

```bash
# Check Data Ingestor
curl http://localhost:8001/health
# Expected: {"status":"healthy","timestamp":"2025-10-22T..."}

# Check Agent Orchestrator
curl http://localhost:8002/health

# Check Audit Logger
curl http://localhost:8003/health

# Check Monitoring Dashboard
curl http://localhost:8004/health

# Check Monitoring Dashboard readiness (includes all service checks)
curl http://localhost:8004/ready
# Expected: {"status":"ready","checks":{"mongodb":"connected","allServices":"reachable"},...}
```

---

## Step 8: Test End-to-End Workflow

### 8.1: Create a PA Request

```bash
curl -X POST http://localhost:8002/v1/pa-requests \
  -H "Content-Type: application/json" \
  -d '{
    "patient": {
      "patientId": "Z123456",
      "firstName": "John",
      "lastName": "Doe",
      "dateOfBirth": "1970-05-15",
      "gender": "male"
    },
    "provider": {
      "providerId": "PROV001",
      "npi": "1234567890",
      "firstName": "Dr. Jane",
      "lastName": "Smith",
      "specialty": "Endocrinology",
      "email": "jane.smith@example.com"
    },
    "medication": {
      "therapeuticArea": "glp1",
      "medicationName": "Ozempic",
      "dosage": "1mg weekly",
      "duration": "90 days"
    },
    "payer": {
      "payerId": "PAYER001",
      "payerName": "UnitedHealthcare",
      "submissionType": "api"
    },
    "isDraft": false
  }'
```

**Expected Response**:
```json
{
  "requestId": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending_review",
  "patient": {...},
  "provider": {...},
  "medication": {...},
  "payer": {...},
  "createdAt": "2025-10-22T12:00:00Z",
  "correlationId": "..."
}
```

### 8.2: Retrieve Patient Clinical Data

```bash
curl http://localhost:8001/v1/fhir/patient/Z123456/clinical-data
```

**Expected Response**:
```json
{
  "patientId": "Z123456",
  "fhirPatientId": "Patient/erXuFYUfucBZaryVksYEcMg3",
  "diagnoses": [
    {
      "icd10Code": "E11.9",
      "description": "Type 2 diabetes mellitus without complications",
      "onsetDate": "2022-01-15",
      "status": "active"
    }
  ],
  "currentMedications": [
    {
      "medicationName": "Metformin",
      "dosage": "1000mg",
      "frequency": "twice daily",
      "status": "active"
    }
  ],
  "labs": [...],
  "retrievedAt": "2025-10-22T12:00:00Z"
}
```

### 8.3: Generate AI Suggestions

```bash
REQUEST_ID="550e8400-e29b-41d4-a716-446655440000"  # From step 8.1

curl -X POST http://localhost:8002/v1/pa-requests/$REQUEST_ID/suggestions \
  -H "Content-Type: application/json" \
  -d '{
    "clinicalData": {
      "diagnoses": [
        {"icd10Code": "E11.9", "description": "Type 2 diabetes mellitus"}
      ],
      "currentMedications": [
        {"medicationName": "Metformin", "dosage": "1000mg"}
      ],
      "labs": [
        {"loincCode": "4548-4", "name": "Hemoglobin A1c", "value": "8.5", "unit": "%"}
      ]
    },
    "formFields": [
      {
        "fieldId": "diagnosis_code",
        "fieldName": "Primary Diagnosis Code (ICD-10)",
        "fieldType": "text"
      },
      {
        "fieldId": "clinical_rationale",
        "fieldName": "Clinical Rationale for GLP-1 Therapy",
        "fieldType": "textarea"
      }
    ]
  }'
```

**Expected Response**:
```json
{
  "requestId": "550e8400-e29b-41d4-a716-446655440000",
  "suggestions": [
    {
      "suggestionId": "...",
      "fieldId": "diagnosis_code",
      "suggestedAnswer": "E11.9",
      "confidence": 0.95,
      "rationale": "Patient has documented Type 2 diabetes diagnosis (E11.9) in active problem list.",
      "sourceReferences": [
        {
          "sourceType": "diagnosis",
          "displayText": "Type 2 diabetes mellitus",
          "date": "2022-01-15"
        }
      ]
    },
    {
      "suggestionId": "...",
      "fieldId": "clinical_rationale",
      "suggestedAnswer": "Patient with uncontrolled Type 2 diabetes (HbA1c 8.5%) despite maximum dose of Metformin 1000mg twice daily...",
      "confidence": 0.87,
      "rationale": "Generated based on elevated HbA1c (8.5% above target of <7%) and current Metformin therapy indicating inadequate glycemic control.",
      "sourceReferences": [...]
    }
  ],
  "generationDuration": 12450
}
```

### 8.4: View in UI

Open browser: **http://localhost:3000**

1. Navigate to PA request (use `requestId` from step 8.1)
2. Review AI suggestions displayed in form fields
3. Edit suggestions or accept as-is
4. Submit PA request

---

## Step 9: Run Tests

### Unit Tests (Backend)

```bash
# Data Ingestor
cd services/data-ingestor
pytest tests/unit/ -v

# Agent Orchestrator
cd ../agent-orchestrator
pytest tests/unit/ -v

# Expected: All tests pass
```

### Contract Tests (Pact)

```bash
# Generate consumer contracts (FormCapture UI)
cd frontend/formcapture-ui
npm run test:pact

# Verify provider contracts (Agent Orchestrator)
cd ../../services/agent-orchestrator
pytest tests/contract/ -v
```

### Integration Tests

```bash
# Requires all services running
cd services/agent-orchestrator
pytest tests/integration/ -v
```

---

## Step 10: View Monitoring Dashboard

Open browser: **http://localhost:8004/docs** (Swagger UI)

Explore metrics endpoints:
- `/metrics/pa-workflow` - PA submission rates, success rates
- `/metrics/ai-suggestions` - AI acceptance rates, confidence distribution
- `/metrics/fhir-integration` - FHIR latency, cache hit rates
- `/services/status` - Health status of all services

---

## Troubleshooting

### Problem: Epic FHIR connection fails

**Symptom**: Data Ingestor returns 503 error when fetching patient data

**Solution**:
1. Verify Epic sandbox credentials in `.env`
2. Check Epic FHIR endpoint URL (https://fhir.epic.com/...)
3. Verify private key file path and permissions
4. Test Epic connection: `curl https://fhir.epic.com/interconnect-fhir-oauth/api/FHIR/R4/metadata`

### Problem: Azure OpenAI returns 401 Unauthorized

**Symptom**: Agent Orchestrator fails to generate suggestions

**Solution**:
1. Verify `AZURE_OPENAI_API_KEY` in `.env`
2. Check Azure OpenAI endpoint URL
3. Verify deployment name matches your Azure OpenAI deployment
4. Test Azure OpenAI:
   ```bash
   curl https://your-resource.openai.azure.com/openai/deployments/gpt-4-1106-preview/chat/completions?api-version=2024-02-15-preview \
     -H "api-key: $AZURE_OPENAI_API_KEY"
   ```

### Problem: MongoDB connection refused

**Symptom**: Services fail to start with "Connection refused" error

**Solution**:
1. Verify MongoDB container is running: `docker ps | grep mongodb`
2. Restart MongoDB: `docker-compose -f infrastructure/docker-compose.dev.yml restart mongodb`
3. Check MongoDB logs: `docker logs aisys-mongodb`

### Problem: FormCapture UI shows blank screen

**Symptom**: http://localhost:3000 loads but shows no content

**Solution**:
1. Check browser console for errors
2. Verify Agent Orchestrator is running: `curl http://localhost:8002/health`
3. Check CORS configuration in Agent Orchestrator (`main.py` CORS middleware)
4. Clear browser cache and reload

---

## Next Steps

1. **Read the spec**: Review `/specs/001-pa-autofill-workflow/spec.md` for user stories and requirements
2. **Explore contracts**: Review OpenAPI specs in `/specs/001-pa-autofill-workflow/contracts/`
3. **Review data model**: See `/specs/001-pa-autofill-workflow/data-model.md` for MongoDB schemas
4. **Run E2E tests**: `npm run test:e2e` in FormCapture UI directory
5. **Deploy to staging**: Follow deployment guide in `/infrastructure/README.md`

---

## API Documentation

Each service exposes interactive API documentation:

- **Data Ingestor**: http://localhost:8001/docs
- **Agent Orchestrator**: http://localhost:8002/docs
- **Audit Logger**: http://localhost:8003/docs
- **Monitoring Dashboard**: http://localhost:8004/docs

---

## Support

- **Slack**: #pa-autofill-dev
- **Documentation**: `/specs/001-pa-autofill-workflow/`
- **Issues**: https://github.com/your-org/aisys/issues

**Quickstart Complete**: 2025-10-22
