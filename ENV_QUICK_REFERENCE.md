# Environment Variables - Quick Reference

## 🚀 Quick Setup (3 Commands)

```bash
# 1. Copy environment files
cp services/audit-logger/.env.example services/audit-logger/.env
cp services/data-ingestor/.env.example services/data-ingestor/.env
cp services/agent-orchestrator/.env.example services/agent-orchestrator/.env

# 2. Edit with your credentials
nano services/data-ingestor/.env          # Add Epic FHIR credentials
nano services/agent-orchestrator/.env     # Add Azure OpenAI credentials

# 3. Start services
./scripts/quick-start.sh
```

---

## 📋 Service 1: Audit Logger (Port 8003)

**File:** `services/audit-logger/.env`

**Minimal Config (Works Out of Box):**
```bash
MONGODB_URI=mongodb://localhost:27017
MONGODB_AUDIT_DB_NAME=pa_autofill_audit
LOG_LEVEL=DEBUG
PORT=8003
ENVIRONMENT=development
CORS_ORIGINS=*
```

**✅ No external credentials required**

---

## 📋 Service 2: Data Ingestor (Port 8001)

**File:** `services/data-ingestor/.env`

**Required Credentials:**
- ⚠️ Epic FHIR Client ID
- ⚠️ Epic FHIR Private Key (PEM file)

**Minimal Config:**
```bash
# Epic FHIR (REQUIRED for clinical data)
EPIC_FHIR_BASE_URL=https://fhir.epic.com/interconnect-fhir-oauth/api/FHIR/R4
EPIC_CLIENT_ID=YOUR_EPIC_CLIENT_ID
EPIC_PRIVATE_KEY_PATH=/absolute/path/to/epic-key.pem
EPIC_SANDBOX_MODE=true

# Local infrastructure
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=pa_autofill
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_CACHE_TTL=900
AUDIT_LOGGER_URL=http://localhost:8003/v1
LOG_LEVEL=DEBUG
PORT=8001
ENVIRONMENT=development
CORS_ORIGINS=*
```

**📝 How to get Epic credentials:**
1. Go to https://fhir.epic.com/
2. Register application
3. Generate RS384 key pair
4. Upload public key
5. Get Client ID

---

## 📋 Service 3: Agent Orchestrator (Port 8002)

**File:** `services/agent-orchestrator/.env`

**Required Credentials:**
- ⚠️ Azure OpenAI Endpoint
- ⚠️ Azure OpenAI API Key

**Minimal Config:**
```bash
# Azure OpenAI (REQUIRED for AI suggestions)
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=YOUR_API_KEY
AZURE_OPENAI_DEPLOYMENT=gpt-4-1106-preview
AZURE_OPENAI_API_VERSION=2024-02-15-preview
AZURE_OPENAI_TEMPERATURE=0.3
AZURE_OPENAI_MAX_TOKENS=4000

# Local infrastructure
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=pa_autofill
DATA_INGESTOR_URL=http://localhost:8001/v1
AUDIT_LOGGER_URL=http://localhost:8003/v1
LOG_LEVEL=DEBUG
PORT=8002
ENVIRONMENT=development
CORS_ORIGINS=*
```

**📝 How to get Azure OpenAI credentials:**
1. Go to https://portal.azure.com/
2. Create "Azure OpenAI Service" resource
3. Deploy GPT-4 model
4. Copy Endpoint and API Key from "Keys and Endpoint"

---

## 🔑 Critical Variables Summary

| Service | Critical Variable | Where to Get It |
|---------|------------------|-----------------|
| **Audit Logger** | None | ✅ Works out of box |
| **Data Ingestor** | `EPIC_CLIENT_ID` | https://fhir.epic.com/ |
| **Data Ingestor** | `EPIC_PRIVATE_KEY_PATH` | Generate with openssl |
| **Agent Orchestrator** | `AZURE_OPENAI_ENDPOINT` | Azure Portal → OpenAI resource |
| **Agent Orchestrator** | `AZURE_OPENAI_API_KEY` | Azure Portal → Keys and Endpoint |

---

## ⚡ What Works Without External Services?

### ✅ Can Run Without Credentials:
1. **Audit Logger** - Fully functional
2. **Database initialization** - Works fine
3. **Infrastructure** - MongoDB + Redis
4. **Frontend** - Demo application works

### ⚠️ Requires Credentials:
1. **Data Ingestor** - Needs Epic FHIR for clinical data
2. **Agent Orchestrator** - Needs Azure OpenAI for AI suggestions

### 🔄 Workaround for Testing:
You can test PA request creation without Epic/Azure by:
1. Creating PA requests (works without AI suggestions)
2. Manually populating form fields
3. Testing audit logging
4. Testing database operations

---

## 🎯 For Quick Testing (No External Services)

### Step 1: Setup Audit Logger Only
```bash
# 1. Copy env
cp services/audit-logger/.env.example services/audit-logger/.env

# 2. Start infrastructure
cd infrastructure && docker-compose -f docker-compose.dev.yml up -d

# 3. Init database
python scripts/init-db.py

# 4. Start service
cd services/audit-logger/src && poetry run python main.py
```

### Step 2: Test Audit Logging
```bash
# Test audit event creation
curl -X POST http://localhost:8003/v1/audit-events \
  -H "Content-Type: application/json" \
  -d '{"eventType": "pa_created", "eventCategory": "modification", ...}'
```

**✅ This works without any external credentials!**

---

## 🌐 For Full Testing (With AI Suggestions)

### What You Need:
1. ✅ **Audit Logger** - No credentials needed
2. ⚠️ **Data Ingestor** - Epic FHIR credentials
3. ⚠️ **Agent Orchestrator** - Azure OpenAI credentials

### Priority Order:
1. **Start with Audit Logger** - Test basic functionality
2. **Add Azure OpenAI** - Test AI suggestions (without real clinical data)
3. **Add Epic FHIR** - Test with real clinical data integration

---

## 📚 Full Documentation

See **ENV_VARIABLES_GUIDE.md** for:
- Detailed variable descriptions
- Step-by-step credential setup
- Production configuration
- Troubleshooting guide
- Security best practices
- Cost estimation

---

## 🔧 Common Issues

### Issue: "MONGODB_URI missing"
**Fix:** Add to `.env` file:
```bash
MONGODB_URI=mongodb://localhost:27017
```

### Issue: "AZURE_OPENAI_API_KEY missing"
**Fix:** Get from Azure Portal → OpenAI resource → Keys and Endpoint

### Issue: "EPIC_PRIVATE_KEY_PATH not found"
**Fix:** Generate key pair:
```bash
openssl genrsa -out epic-private-key.pem 2048
```
Then update path in `.env` with absolute path.

### Issue: "Cannot connect to MongoDB"
**Fix:** Start MongoDB:
```bash
cd infrastructure
docker-compose -f docker-compose.dev.yml up -d mongodb
```

### Issue: "Cannot connect to Redis"
**Fix:** Start Redis:
```bash
cd infrastructure
docker-compose -f docker-compose.dev.yml up -d redis
```

---

## 📞 Need Help?

1. Check **ENV_VARIABLES_GUIDE.md** for detailed setup
2. Check **SETUP.md** for troubleshooting
3. Check **DEPLOYMENT_CHECKLIST.md** for validation steps
4. Run validation: `python3 scripts/validate-setup.py`

---

**Quick Links:**
- Full Guide: [ENV_VARIABLES_GUIDE.md](./ENV_VARIABLES_GUIDE.md)
- Setup Instructions: [SETUP.md](./SETUP.md)
- Getting Started: [GETTING_STARTED.md](./GETTING_STARTED.md)

**Status:** Ready for setup
**Version:** 1.0.0
