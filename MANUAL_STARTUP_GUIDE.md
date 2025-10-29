# PA AutoFill - Manual Backend Startup Guide

**Complete step-by-step instructions for starting all backend services manually.**

---

## Prerequisites Checklist

Before starting, ensure you have:

- [ ] Python 3.11+ installed
- [ ] Docker & Docker Compose installed
- [ ] Poetry installed (optional, can use pip)
- [ ] Git repository cloned
- [ ] Terminal access

**Check your environment:**
```bash
python3 --version    # Should be 3.11+
docker --version     # Any recent version
docker-compose --version
pip3 --version
```

---

## Step 1: Start Infrastructure (MongoDB + Redis)

### 1.1 Navigate to Infrastructure Directory
```bash
cd /Users/anuj.goswami/Documents/ai_agent/aisys/infrastructure
```

### 1.2 Start Docker Containers
```bash
docker-compose -f docker-compose.dev.yml up -d
```

**Expected Output:**
```
Creating network "infrastructure_default" with the default driver
Creating aisys-mongodb ... done
Creating aisys-redis   ... done
```

### 1.3 Verify Containers Are Running
```bash
docker ps
```

**Expected Output:**
```
CONTAINER ID   IMAGE          PORTS                      NAMES
xxxxx          mongo:7.0      0.0.0.0:27017->27017/tcp   aisys-mongodb
xxxxx          redis:7-alpine 0.0.0.0:6379->6379/tcp     aisys-redis
```

### 1.4 Test MongoDB Connection
```bash
docker exec -it aisys-mongodb mongosh --eval "db.adminCommand('ping')"
```

**Expected Output:**
```json
{ "ok": 1 }
```

### 1.5 Test Redis Connection
```bash
docker exec -it aisys-redis redis-cli ping
```

**Expected Output:**
```
PONG
```

**✅ Infrastructure is ready!**

---

## Step 2: Initialize Database

### 2.1 Navigate to Project Root
```bash
cd /Users/anuj.goswami/Documents/ai_agent/aisys
```

### 2.2 Run Database Initialization Script
```bash
python3 scripts/init-db.py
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

### 2.3 Verify Database Setup
```bash
docker exec -it aisys-mongodb mongosh pa_autofill --eval "db.payers.count()"
```

**Expected Output:**
```
5
```

**✅ Database is initialized!**

---

## Step 3: Configure Environment Variables

### 3.1 Audit Logger Configuration

**Navigate to service:**
```bash
cd /Users/anuj.goswami/Documents/ai_agent/aisys/services/audit-logger
```

**Copy environment template:**
```bash
cp .env.example .env
```

**Edit .env file:**
```bash
nano .env
# or
vim .env
# or use any text editor
```

**Required configuration:**
```bash
MONGODB_URI=mongodb://localhost:27017
MONGODB_AUDIT_DB_NAME=pa_autofill_audit
LOG_LEVEL=DEBUG
PORT=8003
ENVIRONMENT=development
CORS_ORIGINS=*
```

**Save and close the file.**

### 3.2 Data Ingestor Configuration

**Navigate to service:**
```bash
cd /Users/anuj.goswami/Documents/ai_agent/aisys/services/data-ingestor
```

**Copy environment template:**
```bash
cp .env.example .env
```

**Edit .env file:**
```bash
nano .env
```

**Required configuration:**
```bash
# Epic FHIR Configuration
EPIC_FHIR_BASE_URL=https://fhir.epic.com/interconnect-fhir-oauth/api/FHIR/R4
EPIC_CLIENT_ID=your-epic-client-id-here
EPIC_PRIVATE_KEY_PATH=/absolute/path/to/epic-private-key.pem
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

**⚠️ Important:** Replace `your-epic-client-id-here` and `/absolute/path/to/epic-private-key.pem` with actual values.

**For testing without Epic FHIR, you can use dummy values temporarily.**

**Save and close the file.**

### 3.3 Agent Orchestrator Configuration

**Navigate to service:**
```bash
cd /Users/anuj.goswami/Documents/ai_agent/aisys/services/agent-orchestrator
```

**Copy environment template:**
```bash
cp .env.example .env
```

**Edit .env file:**
```bash
nano .env
```

**Required configuration:**
```bash
# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-azure-openai-api-key-here
AZURE_OPENAI_DEPLOYMENT=gpt-4-1106-preview
AZURE_OPENAI_API_VERSION=2024-02-15-preview
AZURE_OPENAI_TEMPERATURE=0.3
AZURE_OPENAI_MAX_TOKENS=4000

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
ENVIRONMENT=development
CORS_ORIGINS=*
```

**⚠️ Important:** Replace Azure OpenAI placeholders with actual credentials.

**For testing without Azure OpenAI, you can use dummy values temporarily (AI suggestions won't work).**

**Save and close the file.**

**✅ All environment files configured!**

---

## Step 4: Install Dependencies

You have two options: **Poetry** (recommended) or **pip**.

### Option A: Using Poetry (Recommended)

#### 4A.1 Audit Logger
```bash
cd /Users/anuj.goswami/Documents/ai_agent/aisys/services/audit-logger
poetry install
```

**Expected Output:**
```
Installing dependencies from lock file
...
Installing the current project: audit-logger (1.0.0)
```

#### 4A.2 Data Ingestor
```bash
cd /Users/anuj.goswami/Documents/ai_agent/aisys/services/data-ingestor
poetry install
```

#### 4A.3 Agent Orchestrator
```bash
cd /Users/anuj.goswami/Documents/ai_agent/aisys/services/agent-orchestrator
poetry install
```

**✅ Dependencies installed with Poetry!**

### Option B: Using pip

#### 4B.1 Create Virtual Environment (Recommended)
```bash
cd /Users/anuj.goswami/Documents/ai_agent/aisys

# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # macOS/Linux
# or
venv\Scripts\activate     # Windows
```

#### 4B.2 Install Audit Logger Dependencies
```bash
cd services/audit-logger
pip install -r requirements.txt
```

#### 4B.3 Install Data Ingestor Dependencies
```bash
cd ../data-ingestor
pip install -r requirements.txt
```

#### 4B.4 Install Agent Orchestrator Dependencies
```bash
cd ../agent-orchestrator
pip install -r requirements.txt
```

**✅ Dependencies installed with pip!**

---

## Step 5: Start Backend Services

You need **3 terminal windows** (or tabs) to run all services simultaneously.

### Terminal 1: Start Audit Logger

#### 5.1.1 Navigate to Service
```bash
cd /Users/anuj.goswami/Documents/ai_agent/aisys/services/audit-logger/src
```

#### 5.1.2 Start Service (Poetry)
```bash
poetry run python main.py
```

**Or with pip/venv:**
```bash
# Make sure virtual environment is activated if using pip
python3 main.py
```

#### 5.1.3 Expected Output
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Connected to MongoDB
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8003 (Press CTRL+C to quit)
```

**✅ Audit Logger is running on port 8003!**

**Keep this terminal open.**

---

### Terminal 2: Start Data Ingestor

**Open a NEW terminal window.**

#### 5.2.1 Navigate to Service
```bash
cd /Users/anuj.goswami/Documents/ai_agent/aisys/services/data-ingestor/src
```

#### 5.2.2 Start Service (Poetry)
```bash
poetry run python main.py
```

**Or with pip/venv:**
```bash
# Activate virtual environment first if using pip
source ../../venv/bin/activate
python3 main.py
```

#### 5.2.3 Expected Output
```
INFO:     Started server process [12346]
INFO:     Waiting for application startup.
INFO:     Connected to MongoDB
INFO:     Connected to Redis
INFO:     Epic FHIR client initialized
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8001 (Press CTRL+C to quit)
```

**✅ Data Ingestor is running on port 8001!**

**Keep this terminal open.**

---

### Terminal 3: Start Agent Orchestrator

**Open a NEW terminal window (third one).**

#### 5.3.1 Navigate to Service
```bash
cd /Users/anuj.goswami/Documents/ai_agent/aisys/services/agent-orchestrator/src
```

#### 5.3.2 Start Service (Poetry)
```bash
poetry run python main.py
```

**Or with pip/venv:**
```bash
# Activate virtual environment first if using pip
source ../../venv/bin/activate
python3 main.py
```

#### 5.3.3 Expected Output
```
INFO:     Started server process [12347]
INFO:     Waiting for application startup.
INFO:     Connected to MongoDB
INFO:     Azure OpenAI client initialized
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8002 (Press CTRL+C to quit)
```

**✅ Agent Orchestrator is running on port 8002!**

**Keep this terminal open.**

---

## Step 6: Verify Services Are Running

**Open a NEW terminal window (fourth one) for testing.**

### 6.1 Test Audit Logger
```bash
curl http://localhost:8003/health
```

**Expected Response:**
```json
{
  "status": "healthy",
  "service": "audit-logger",
  "version": "1.0.0",
  "timestamp": "2025-01-24T..."
}
```

### 6.2 Test Data Ingestor
```bash
curl http://localhost:8001/health
```

**Expected Response:**
```json
{
  "status": "healthy",
  "service": "data-ingestor",
  "version": "1.0.0",
  "timestamp": "2025-01-24T..."
}
```

### 6.3 Test Agent Orchestrator
```bash
curl http://localhost:8002/health
```

**Expected Response:**
```json
{
  "status": "healthy",
  "service": "agent-orchestrator",
  "version": "1.0.0",
  "timestamp": "2025-01-24T..."
}
```

**✅ All services are running and healthy!**

---

## Step 7: Access API Documentation

Open your web browser and visit:

### Audit Logger API Docs
**URL:** http://localhost:8003/docs

**You'll see:** Interactive Swagger UI with all audit endpoints

### Data Ingestor API Docs
**URL:** http://localhost:8001/docs

**You'll see:** Swagger UI with FHIR integration endpoints

### Agent Orchestrator API Docs
**URL:** http://localhost:8002/docs

**You'll see:** Swagger UI with PA request and AI suggestion endpoints

**✅ API documentation accessible!**

---

## Step 8: Test Basic Functionality

### 8.1 Create an Audit Event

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
    "correlationId": "test-001",
    "sessionId": "session-001",
    "source": "manual-test"
  }'
```

**Expected Response:**
```json
{
  "eventId": "...",
  "message": "Audit event created successfully"
}
```

### 8.2 Query Audit Events

```bash
curl "http://localhost:8003/v1/audit-events?limit=5"
```

**Expected Response:**
```json
{
  "events": [...],
  "total": 1,
  "page": 1,
  "limit": 5
}
```

### 8.3 Create a PA Request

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

**Expected Response:**
```json
{
  "request": {
    "requestId": "...",
    "status": "draft",
    ...
  }
}
```

**Save the `requestId` for testing AI suggestions!**

**✅ Basic functionality working!**

---

## Troubleshooting

### Issue: Service won't start - "Port already in use"

**Error:**
```
ERROR: [Errno 48] Address already in use
```

**Solution:**
```bash
# Find what's using the port (e.g., 8003)
lsof -i :8003

# Kill the process
kill -9 <PID>

# Or use a different port in .env
```

---

### Issue: "Cannot connect to MongoDB"

**Error:**
```
pymongo.errors.ServerSelectionTimeoutError
```

**Solution:**
```bash
# Check if MongoDB container is running
docker ps | grep mongo

# Restart MongoDB
docker-compose -f infrastructure/docker-compose.dev.yml restart mongodb

# Test connection
docker exec -it aisys-mongodb mongosh --eval "db.adminCommand('ping')"
```

---

### Issue: "Cannot connect to Redis"

**Error:**
```
redis.exceptions.ConnectionError
```

**Solution:**
```bash
# Check if Redis container is running
docker ps | grep redis

# Restart Redis
docker-compose -f infrastructure/docker-compose.dev.yml restart redis

# Test connection
docker exec -it aisys-redis redis-cli ping
```

---

### Issue: "ModuleNotFoundError: No module named 'fastapi'"

**Error:**
```
ModuleNotFoundError: No module named 'fastapi'
```

**Solution:**
```bash
# Reinstall dependencies
cd services/audit-logger  # or other service
poetry install

# Or with pip
pip install -r requirements.txt
```

---

### Issue: Service starts but immediately exits

**Solution:**
```bash
# Check the logs in the terminal
# Look for specific error messages

# Common issues:
# 1. .env file missing
# 2. MongoDB not running
# 3. Wrong MongoDB URI
# 4. Port already in use
```

---

## Stopping Services

### Stop Backend Services
Press `CTRL+C` in each terminal window running a service.

**Or if running in background:**
```bash
# Find Python processes
ps aux | grep "python main.py"

# Kill specific service
kill <PID>
```

### Stop Infrastructure
```bash
cd infrastructure
docker-compose -f docker-compose.dev.yml down
```

**To stop and remove volumes (deletes data):**
```bash
docker-compose -f docker-compose.dev.yml down -v
```

---

## Quick Start Summary

**Here's the condensed version once you have everything configured:**

```bash
# Terminal 1: Infrastructure
cd infrastructure
docker-compose -f docker-compose.dev.yml up -d

# Terminal 2: Audit Logger
cd services/audit-logger/src
poetry run python main.py

# Terminal 3: Data Ingestor
cd services/data-ingestor/src
poetry run python main.py

# Terminal 4: Agent Orchestrator
cd services/agent-orchestrator/src
poetry run python main.py

# Terminal 5: Test
curl http://localhost:8003/health
curl http://localhost:8001/health
curl http://localhost:8002/health
```

---

## Service URLs Reference

| Service | Port | Health Check | API Docs |
|---------|------|--------------|----------|
| **Audit Logger** | 8003 | http://localhost:8003/health | http://localhost:8003/docs |
| **Data Ingestor** | 8001 | http://localhost:8001/health | http://localhost:8001/docs |
| **Agent Orchestrator** | 8002 | http://localhost:8002/health | http://localhost:8002/docs |
| **MongoDB** | 27017 | `mongosh mongodb://localhost:27017` | N/A |
| **Redis** | 6379 | `redis-cli -p 6379 ping` | N/A |

---

## Next Steps

Once all services are running:

1. **Test with API docs** - Use Swagger UI at `/docs` endpoints
2. **Run test script** - `./scripts/test-api.sh`
3. **View logs** - Check terminal output for structured JSON logs
4. **Monitor MongoDB** - Use `mongosh` to query data
5. **Start frontend** - See frontend README for UI setup

---

## Additional Resources

- **Environment Variables:** See `ENV_VARIABLES_GUIDE.md`
- **Complete Setup:** See `SETUP.md`
- **API Testing:** See `scripts/test-api.sh`
- **Getting Started:** See `GETTING_STARTED.md`

---

**Version:** 1.0.0
**Last Updated:** 2025-01-24
**Status:** Complete Manual Startup Guide
