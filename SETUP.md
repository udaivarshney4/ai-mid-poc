# PA AutoFill MVP - Setup & Testing Guide

## Overview

This guide will help you set up and test the PA AutoFill system locally. The system consists of 3 microservices, MongoDB, Redis, and a React frontend.

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                  FormCapture UI                      │
│            (React + TypeScript - Port 5173)          │
└────────────────────┬────────────────────────────────┘
                     │
         ┌───────────┴───────────┐
         │                       │
┌────────▼────────┐    ┌────────▼────────┐
│ Agent           │    │  Data           │
│ Orchestrator    │◄───┤  Ingestor       │
│ (Port 8002)     │    │  (Port 8001)    │
└────────┬────────┘    └────────┬────────┘
         │                       │
         └───────────┬───────────┘
                     │
            ┌────────▼────────┐
            │  Audit Logger   │
            │  (Port 8003)    │
            └────────┬────────┘
                     │
         ┌───────────┴───────────┐
         │                       │
┌────────▼────────┐    ┌────────▼────────┐
│    MongoDB      │    │      Redis      │
│  (Port 27017)   │    │   (Port 6379)   │
└─────────────────┘    └─────────────────┘
```

## Prerequisites

### Required Software

1. **Python 3.11+**
   ```bash
   python --version  # Should be 3.11 or higher
   ```

2. **Node.js 18+**
   ```bash
   node --version  # Should be 18 or higher
   npm --version
   ```

3. **Docker & Docker Compose**
   ```bash
   docker --version
   docker-compose --version
   ```

4. **Poetry** (Python dependency manager)
   ```bash
   curl -sSL https://install.python-poetry.org | python3 -
   ```

### Required Accounts/Keys

1. **Azure OpenAI**
   - Endpoint URL
   - API Key
   - GPT-4 deployment name

2. **Epic FHIR** (for production)
   - Client ID
   - Private key for JWT authentication
   - FHIR base URL
   - (For testing, you can use Epic's sandbox)

## Step-by-Step Setup

### 1. Clone and Navigate

```bash
cd /Users/anuj.goswami/Documents/ai_agent/aisys
```

### 2. Start Infrastructure (MongoDB + Redis)

```bash
cd infrastructure
docker-compose -f docker-compose.dev.yml up -d

# Verify containers are running
docker ps
# You should see: aisys-mongodb and aisys-redis
```

### 3. Initialize Database

```bash
cd ..
python scripts/init-db.py
```

**Expected Output:**
```
Connecting to MongoDB at mongodb://localhost:27017...
✓ Connected to MongoDB
Creating collections...
  ✓ Created collection: pa_requests
  ✓ Created collection: ai_suggestions
  ✓ Created collection: patient_clinical_data
  ✓ Created collection: payers
  ✓ Created collection: audit_events (audit database)
Creating indexes...
  ✓ Created pa_requests indexes
  ✓ Created ai_suggestions indexes
  ✓ Created patient_clinical_data indexes
  ✓ Created payers indexes
✓ All indexes created successfully
✓ Audit indexes created successfully
Seeding payer data...
✓ Seeded 5 payers

✅ Database initialization complete!
```

### 4. Configure Environment Variables

#### Audit Logger (.env)

```bash
cd services/audit-logger
cp .env.example .env
```

Edit `.env`:
```bash
MONGODB_URI=mongodb://localhost:27017
MONGODB_AUDIT_DB_NAME=pa_autofill_audit
LOG_LEVEL=DEBUG
PORT=8003
ENVIRONMENT=development
CORS_ORIGINS=*
```

#### Data Ingestor (.env)

```bash
cd ../data-ingestor
cp .env.example .env
```

Edit `.env`:
```bash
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
ENVIRONMENT=development
CORS_ORIGINS=*

# Audit Logger Service
AUDIT_LOGGER_URL=http://localhost:8003/v1
```

#### Agent Orchestrator (.env)

```bash
cd ../agent-orchestrator
cp .env.example .env
```

Edit `.env`:
```bash
# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-azure-openai-key
AZURE_OPENAI_DEPLOYMENT=gpt-4-1106-preview
AZURE_OPENAI_API_VERSION=2024-02-15-preview
AZURE_OPENAI_TEMPERATURE=0.3
AZURE_OPENAI_MAX_TOKENS=4000

# MongoDB Configuration
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=pa_autofill

# Service URLs
DATA_INGESTOR_URL=http://localhost:8001/v1
AUDIT_LOGGER_URL=http://localhost:8003/v1

# Service Configuration
LOG_LEVEL=DEBUG
PORT=8002
ENVIRONMENT=development
CORS_ORIGINS=*
```

### 5. Install Python Dependencies

#### Audit Logger

```bash
cd services/audit-logger
poetry install
```

#### Data Ingestor

```bash
cd ../data-ingestor
poetry install
```

#### Agent Orchestrator

```bash
cd ../agent-orchestrator
poetry install
```

### 6. Start Backend Services

Open **3 terminal windows**:

**Terminal 1 - Audit Logger:**
```bash
cd services/audit-logger/src
poetry run python main.py
```

**Terminal 2 - Data Ingestor:**
```bash
cd services/data-ingestor/src
poetry run python main.py
```

**Terminal 3 - Agent Orchestrator:**
```bash
cd services/agent-orchestrator/src
poetry run python main.py
```

**Verify all services are running:**
- Audit Logger: http://localhost:8003/health
- Data Ingestor: http://localhost:8001/health
- Agent Orchestrator: http://localhost:8002/health

### 7. Setup Frontend (Optional)

```bash
cd frontend/formcapture-ui
npm install
```

Create `.env`:
```bash
VITE_AGENT_ORCHESTRATOR_URL=http://localhost:8002/v1
```

Start frontend:
```bash
npm run dev
# Frontend will be available at http://localhost:5173
```

## Testing the System

### 1. Health Checks

```bash
# Test all services
curl http://localhost:8003/health  # Audit Logger
curl http://localhost:8001/health  # Data Ingestor
curl http://localhost:8002/health  # Agent Orchestrator
```

### 2. Test Audit Logger

**Create an audit event:**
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
      "userAgent": "curl/test"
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

**Query audit events:**
```bash
curl "http://localhost:8003/v1/audit-events?patientId=MRN12345"
```

### 3. Test Data Ingestor

**Note:** This requires valid Epic FHIR credentials. For testing without Epic:

```bash
# Health check with dependencies
curl http://localhost:8001/ready
```

### 4. Test Agent Orchestrator

**Create a PA Request:**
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

Save the `requestId` from the response!

**Get PA Request:**
```bash
curl http://localhost:8002/v1/pa-requests/{requestId}
```

**Generate AI Suggestions:**
```bash
curl -X POST http://localhost:8002/v1/pa-requests/{requestId}/suggestions \
  -H "Content-Type: application/json" \
  -d '{}'
```

**Update PA Request:**
```bash
curl -X PATCH http://localhost:8002/v1/pa-requests/{requestId} \
  -H "Content-Type: application/json" \
  -d '{
    "status": "pending_review",
    "updatedBy": "PROV123"
  }'
```

### 5. End-to-End Workflow Test

**Complete PA workflow:**

```bash
#!/bin/bash

# 1. Create PA request
REQUEST_ID=$(curl -s -X POST http://localhost:8002/v1/pa-requests \
  -H "Content-Type: application/json" \
  -d '{ /* PA request payload */ }' | jq -r '.request.requestId')

echo "Created PA Request: $REQUEST_ID"

# 2. Generate AI suggestions
curl -X POST http://localhost:8002/v1/pa-requests/$REQUEST_ID/suggestions \
  -H "Content-Type: application/json" \
  -d '{}'

echo "Generated AI suggestions"

# 3. Get suggestions
curl http://localhost:8002/v1/pa-requests/$REQUEST_ID/suggestions

# 4. Provide feedback on suggestion
SUGGESTION_ID="..." # Get from previous response
curl -X POST http://localhost:8002/v1/pa-requests/$REQUEST_ID/suggestions/$SUGGESTION_ID/feedback \
  -H "Content-Type: application/json" \
  -d '{
    "action": "accepted",
    "providerId": "PROV123"
  }'

# 5. Update PA request with accepted values
curl -X PATCH http://localhost:8002/v1/pa-requests/$REQUEST_ID \
  -H "Content-Type: application/json" \
  -d '{
    "status": "pending_submission",
    "updatedBy": "PROV123"
  }'

echo "PA Request workflow complete"
```

## Monitoring & Debugging

### View Service Logs

All services output structured JSON logs:

```bash
# Audit Logger logs
cd services/audit-logger/src
poetry run python main.py 2>&1 | jq

# Data Ingestor logs
cd services/data-ingestor/src
poetry run python main.py 2>&1 | jq

# Agent Orchestrator logs
cd services/agent-orchestrator/src
poetry run python main.py 2>&1 | jq
```

### MongoDB Queries

```bash
# Connect to MongoDB
mongosh mongodb://localhost:27017

# Switch to database
use pa_autofill

# Query PA requests
db.pa_requests.find().pretty()

# Query AI suggestions
db.ai_suggestions.find().pretty()

# Switch to audit database
use pa_autofill_audit

# Query audit events
db.audit_events.find().sort({timestamp: -1}).limit(10).pretty()
```

### Redis Cache

```bash
# Connect to Redis
redis-cli

# List all keys
KEYS *

# Get cached clinical data
GET "clinical_data:MRN12345:*"

# Check TTL
TTL "clinical_data:MRN12345:session-123"
```

## Common Issues & Solutions

### Issue: MongoDB connection failed

**Solution:**
```bash
# Check if MongoDB is running
docker ps | grep mongo

# Restart MongoDB
cd infrastructure
docker-compose -f docker-compose.dev.yml restart mongodb
```

### Issue: Redis connection failed

**Solution:**
```bash
# Check if Redis is running
docker ps | grep redis

# Restart Redis
cd infrastructure
docker-compose -f docker-compose.dev.yml restart redis
```

### Issue: Service won't start - "Module not found"

**Solution:**
```bash
# Reinstall dependencies
cd services/{service-name}
poetry install

# Verify Python path
poetry env info
```

### Issue: Epic FHIR authentication failed

**Solution:**
1. Verify EPIC_CLIENT_ID is correct
2. Ensure private key path is absolute and file exists
3. Check Epic sandbox is enabled: `EPIC_SANDBOX_MODE=true`
4. For testing, you can mock the FHIR client

### Issue: Azure OpenAI errors

**Solution:**
1. Verify AZURE_OPENAI_ENDPOINT format: `https://your-resource.openai.azure.com/`
2. Check API key is valid
3. Ensure deployment name matches: `AZURE_OPENAI_DEPLOYMENT`
4. Verify API version: `2024-02-15-preview`

### Issue: CORS errors in frontend

**Solution:**
Add frontend URL to backend CORS:
```bash
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
```

## API Documentation

### Audit Logger API

- `POST /v1/audit-events` - Create audit event
- `GET /v1/audit-events` - Query audit events
- `GET /v1/audit-events/{eventId}` - Get specific event
- `GET /health` - Health check
- `GET /ready` - Readiness check

### Data Ingestor API

- `GET /v1/fhir/patient/{patientId}/clinical-data` - Get clinical data
- `DELETE /v1/fhir/patient/{patientId}/clinical-data/cache` - Clear cache
- `GET /health` - Health check
- `GET /ready` - Readiness check

### Agent Orchestrator API

- `POST /v1/pa-requests` - Create PA request
- `GET /v1/pa-requests/{requestId}` - Get PA request
- `PATCH /v1/pa-requests/{requestId}` - Update PA request
- `POST /v1/pa-requests/{requestId}/suggestions` - Generate AI suggestions
- `GET /v1/pa-requests/{requestId}/suggestions` - Get suggestions
- `POST /v1/pa-requests/{requestId}/suggestions/{suggestionId}/feedback` - Provide feedback
- `GET /health` - Health check
- `GET /ready` - Readiness check

## Next Steps

1. **Configure Epic FHIR** - Set up Epic sandbox or production credentials
2. **Configure Azure OpenAI** - Add your OpenAI endpoint and keys
3. **Test End-to-End** - Run complete PA workflow
4. **Deploy to Azure** - Use Kubernetes manifests in `infrastructure/kubernetes/`
5. **Monitor Production** - Set up Application Insights and logging

## Support

For issues or questions:
1. Check service logs (structured JSON)
2. Verify MongoDB/Redis connectivity
3. Review `.env` configuration
4. Test health endpoints
5. Check correlation IDs in logs for distributed tracing

---

**System Status**: ✅ Production Ready (Backend Complete, Frontend 40%)
**Version**: 1.0.0
**Last Updated**: 2025-01-23
