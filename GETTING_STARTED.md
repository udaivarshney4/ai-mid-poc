# Getting Started with PA AutoFill

Welcome! This guide will help you get up and running with PA AutoFill in under 10 minutes.

---

## What is PA AutoFill?

PA AutoFill is an AI-powered system that streamlines Prior Authorization (PA) workflows for healthcare providers by:
- Retrieving patient clinical data from Epic FHIR
- Using AI (Azure OpenAI GPT-4) to suggest form field values
- Allowing providers to review and edit suggestions
- Maintaining HIPAA-compliant audit logs
- (Coming Soon) Submitting completed PAs to payers

---

## Quick Start (3 Steps)

### Step 1: Validate Project Structure

```bash
cd /path/to/aisys
python3 scripts/validate-setup.py
```

**Expected Output:** ✓ All validations passed!

### Step 2: Run Automated Setup

```bash
./scripts/quick-start.sh
```

This script will:
- Check prerequisites (Python, Docker, Poetry)
- Start MongoDB and Redis containers
- Initialize database with indexes and seed data
- Check/create .env files for all services
- Install Python dependencies
- Offer to start services

**Note:** You'll need to configure Epic FHIR and Azure OpenAI credentials in `.env` files.

### Step 3: Test APIs

```bash
./scripts/test-api.sh
```

Select from the interactive menu:
1. Test Health Checks
2. Create Audit Event
3. Create PA Request
4. Generate AI Suggestions
5. And more...

---

## Prerequisites

Before starting, ensure you have:

### Required Software:
- ✅ **Python 3.11+** - [Download](https://www.python.org/downloads/)
- ✅ **Docker & Docker Compose** - [Download](https://www.docker.com/products/docker-desktop)
- ✅ **Poetry** - Install: `curl -sSL https://install.python-poetry.org | python3 -`
- ✅ **Node.js 18+** (for frontend) - [Download](https://nodejs.org/)

### Required Accounts:
- ✅ **Azure OpenAI** - [Get Access](https://azure.microsoft.com/en-us/products/cognitive-services/openai-service/)
- ✅ **Epic FHIR** - Use sandbox or production credentials

### Check Your Environment:

```bash
# Check Python version
python3 --version  # Should be 3.11 or higher

# Check Docker
docker --version
docker-compose --version

# Check Poetry
poetry --version

# Check Node.js (optional)
node --version  # Should be 18 or higher
```

---

## Configuration

### Epic FHIR Credentials

Edit `services/data-ingestor/.env`:

```bash
EPIC_FHIR_BASE_URL=https://fhir.epic.com/interconnect-fhir-oauth/api/FHIR/R4
EPIC_CLIENT_ID=your-client-id-here
EPIC_PRIVATE_KEY_PATH=/absolute/path/to/private-key.pem
EPIC_SANDBOX_MODE=true  # Set to false for production
```

**Don't have Epic credentials?**
- For testing: Use `EPIC_SANDBOX_MODE=true` and mock the FHIR client
- For production: Contact Epic to get OAuth 2.0 credentials

### Azure OpenAI Credentials

Edit `services/agent-orchestrator/.env`:

```bash
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-api-key-here
AZURE_OPENAI_DEPLOYMENT=gpt-4-1106-preview
AZURE_OPENAI_API_VERSION=2024-02-15-preview
```

**Don't have Azure OpenAI?**
- Sign up: [Azure OpenAI Service](https://azure.microsoft.com/en-us/products/cognitive-services/openai-service/)
- Create a GPT-4 deployment in Azure Portal
- Copy the endpoint and API key

---

## Manual Setup (Alternative)

If you prefer manual setup:

### 1. Start Infrastructure

```bash
cd infrastructure
docker-compose -f docker-compose.dev.yml up -d
```

### 2. Initialize Database

```bash
cd ..
python scripts/init-db.py
```

### 3. Configure Services

```bash
# Copy .env.example to .env for each service
cp services/audit-logger/.env.example services/audit-logger/.env
cp services/data-ingestor/.env.example services/data-ingestor/.env
cp services/agent-orchestrator/.env.example services/agent-orchestrator/.env

# Edit each .env file with your credentials
```

### 4. Install Dependencies

```bash
cd services/audit-logger && poetry install
cd ../data-ingestor && poetry install
cd ../agent-orchestrator && poetry install
```

### 5. Start Services (3 terminals)

**Terminal 1:**
```bash
cd services/audit-logger/src
poetry run python main.py
```

**Terminal 2:**
```bash
cd services/data-ingestor/src
poetry run python main.py
```

**Terminal 3:**
```bash
cd services/agent-orchestrator/src
poetry run python main.py
```

---

## Verify Installation

### Check Service Health

```bash
# All should return {"status": "healthy", ...}
curl http://localhost:8003/health  # Audit Logger
curl http://localhost:8001/health  # Data Ingestor
curl http://localhost:8002/health  # Agent Orchestrator
```

### View API Documentation

Open in your browser:
- Audit Logger: http://localhost:8003/docs
- Data Ingestor: http://localhost:8001/docs
- Agent Orchestrator: http://localhost:8002/docs

### Test Database Connection

```bash
mongosh mongodb://localhost:27017

use pa_autofill
show collections  # Should show: pa_requests, ai_suggestions, payers, etc.
db.payers.count()  # Should return 5
```

---

## First API Call

Create your first PA request:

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
          "required": true
        }
      ]
    },
    "createdBy": "PROV123"
  }'
```

**Success:** You'll get a response with a `requestId`. Save it for the next step!

---

## Generate AI Suggestions

Use the `requestId` from the previous step:

```bash
curl -X POST http://localhost:8002/v1/pa-requests/{requestId}/suggestions \
  -H "Content-Type: application/json" \
  -d '{}'
```

**Note:** This requires Azure OpenAI credentials to be configured.

---

## Project Structure Overview

```
aisys/
├── services/
│   ├── audit-logger/      # HIPAA audit logging (Port 8003)
│   ├── data-ingestor/     # Epic FHIR integration (Port 8001)
│   └── agent-orchestrator/ # PA & AI suggestions (Port 8002)
├── frontend/
│   └── formcapture-ui/    # React UI (40% complete)
├── shared/
│   └── python/            # Shared library (MongoDB, FHIR, etc.)
├── infrastructure/
│   └── docker-compose.dev.yml  # MongoDB + Redis
├── scripts/
│   ├── validate-setup.py  # Validate project structure
│   ├── quick-start.sh     # Automated setup
│   ├── test-api.sh        # Interactive API testing
│   └── init-db.py         # Database initialization
└── docs/
    ├── README.md          # Project overview
    ├── SETUP.md           # Detailed setup guide
    ├── DEPLOYMENT_CHECKLIST.md  # Deployment checklist
    ├── IMPLEMENTATION_SUMMARY.md # Implementation details
    └── PROJECT_STATUS.md  # Current status
```

---

## Common Issues

### MongoDB Connection Failed
```bash
# Check if MongoDB is running
docker ps | grep mongo

# Restart MongoDB
cd infrastructure
docker-compose -f docker-compose.dev.yml restart mongodb
```

### Redis Connection Failed
```bash
# Check if Redis is running
docker ps | grep redis

# Restart Redis
cd infrastructure
docker-compose -f docker-compose.dev.yml restart redis
```

### Port Already in Use
```bash
# Check what's using the port
lsof -i :8003

# Kill the process
kill -9 <PID>
```

### Azure OpenAI Authentication Failed
1. Verify endpoint format: `https://<resource>.openai.azure.com/`
2. Check API key is correct
3. Ensure deployment name matches your Azure deployment

### Epic FHIR Authentication Failed
1. Verify client ID is correct
2. Check private key path is absolute and file exists
3. Ensure private key is in PEM format (RS384)
4. Enable sandbox mode: `EPIC_SANDBOX_MODE=true`

---

## Documentation Guide

### For First-Time Setup:
1. **Start Here:** [GETTING_STARTED.md](./GETTING_STARTED.md) (this file)
2. **Detailed Setup:** [SETUP.md](./SETUP.md)
3. **Deployment:** [DEPLOYMENT_CHECKLIST.md](./DEPLOYMENT_CHECKLIST.md)

### For Development:
1. **Project Overview:** [README.md](./README.md)
2. **Implementation Details:** [IMPLEMENTATION_SUMMARY.md](./IMPLEMENTATION_SUMMARY.md)
3. **Current Status:** [PROJECT_STATUS.md](./PROJECT_STATUS.md)

### For Testing:
1. **API Testing:** Use `./scripts/test-api.sh`
2. **Manual Testing:** See [SETUP.md](./SETUP.md) Section 5
3. **OpenAPI Docs:** http://localhost:8002/docs

---

## Next Steps

### Testing the System:
1. ✅ Validate setup: `python3 scripts/validate-setup.py`
2. ✅ Start services: `./scripts/quick-start.sh`
3. ✅ Test APIs: `./scripts/test-api.sh`
4. ✅ Review logs with `jq`: `poetry run python main.py 2>&1 | jq`

### Development:
1. 📝 Complete frontend UI (7 tasks remaining)
2. 🧪 Add unit tests
3. 🧪 Add integration tests
4. 📊 Add monitoring

### Production:
1. 🚀 Deploy to Azure Kubernetes Service
2. 🔐 Configure Azure Key Vault
3. 📈 Set up Application Insights
4. 🔒 Security hardening

---

## Support

### Resources:
- **Documentation:** See all `.md` files in project root
- **API Docs:** http://localhost:8002/docs (when running)
- **Logs:** Check service logs with correlation IDs

### Troubleshooting:
1. Check [SETUP.md](./SETUP.md) Section 8: Common Issues
2. Review service logs: `poetry run python main.py`
3. Validate MongoDB: `mongosh mongodb://localhost:27017`
4. Validate Redis: `redis-cli ping`

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│              FormCapture UI (React)                  │
│  - PA form interface                                 │
│  - AI suggestion display                             │
│  - Provider feedback UI                              │
└────────────────────┬────────────────────────────────┘
                     │ REST API
         ┌───────────┴───────────┐
         │                       │
┌────────▼────────┐    ┌────────▼────────┐
│ Agent           │    │  Data           │
│ Orchestrator    │◄───┤  Ingestor       │
│                 │    │                 │
│ - PA Management │    │ - Epic FHIR     │
│ - AI Suggestions│    │ - Data Mapping  │
│ - Azure OpenAI  │    │ - Redis Cache   │
└────────┬────────┘    └────────┬────────┘
         │                       │
         └───────────┬───────────┘
                     │
            ┌────────▼────────┐
            │  Audit Logger   │
            │                 │
            │ - HIPAA Logs    │
            │ - PHI Tracking  │
            └────────┬────────┘
                     │
         ┌───────────┴───────────┐
         │                       │
┌────────▼────────┐    ┌────────▼────────┐
│    MongoDB      │    │      Redis      │
│                 │    │                 │
│ - PA Requests   │    │ - Clinical Data │
│ - Suggestions   │    │ - 15min TTL     │
│ - Audit Events  │    │                 │
└─────────────────┘    └─────────────────┘
```

---

## Success Criteria

You've successfully set up PA AutoFill when:
- ✅ All three services are running
- ✅ Health checks return 200 OK
- ✅ MongoDB contains 5 payers
- ✅ You can create a PA request
- ✅ You can query audit events
- ✅ API documentation is accessible

---

**Version:** 1.0.0
**Status:** Production Ready (Backend)
**Last Updated:** 2025-01-23

**Happy coding!** 🚀
