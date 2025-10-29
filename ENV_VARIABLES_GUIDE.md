# PA AutoFill - Environment Variables Guide

This guide explains all environment variables required for the backend services.

---

## Quick Setup

### Copy .env.example files:
```bash
# Audit Logger
cp services/audit-logger/.env.example services/audit-logger/.env

# Data Ingestor
cp services/data-ingestor/.env.example services/data-ingestor/.env

# Agent Orchestrator
cp services/agent-orchestrator/.env.example services/agent-orchestrator/.env
```

Then edit each `.env` file with your actual credentials.

---

## 1. Audit Logger Service (Port 8003)

**Location:** `services/audit-logger/.env`

### Required Variables:

```bash
# MongoDB Configuration (Audit Database)
MONGODB_URI=mongodb://localhost:27017
MONGODB_AUDIT_DB_NAME=pa_autofill_audit

# Service Configuration
LOG_LEVEL=DEBUG
PORT=8003
ENVIRONMENT=development

# CORS Configuration
CORS_ORIGINS=*
```

### Variable Details:

| Variable | Description | Default | Required | Example |
|----------|-------------|---------|----------|---------|
| `MONGODB_URI` | MongoDB connection string | `mongodb://localhost:27017` | ✅ Yes | `mongodb://localhost:27017` |
| `MONGODB_AUDIT_DB_NAME` | Audit database name | `pa_autofill_audit` | ✅ Yes | `pa_autofill_audit` |
| `LOG_LEVEL` | Logging level | `DEBUG` | ✅ Yes | `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `PORT` | Service port | `8003` | ✅ Yes | `8003` |
| `ENVIRONMENT` | Environment name | `development` | ✅ Yes | `development`, `staging`, `production` |
| `CORS_ORIGINS` | CORS allowed origins | `*` | ✅ Yes | `*` or `http://localhost:5173,http://localhost:3000` |

### Notes:
- **MONGODB_AUDIT_DB_NAME:** Separate database for audit logs (HIPAA compliance)
- **CORS_ORIGINS:** Use `*` for development, specific origins for production
- **LOG_LEVEL:** Use `DEBUG` for development, `INFO` or `WARNING` for production

---

## 2. Data Ingestor Service (Port 8001)

**Location:** `services/data-ingestor/.env`

### Required Variables:

```bash
# Epic FHIR Configuration
EPIC_FHIR_BASE_URL=https://fhir.epic.com/interconnect-fhir-oauth/api/FHIR/R4
EPIC_CLIENT_ID=your-epic-client-id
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

### Variable Details:

#### Epic FHIR Configuration:

| Variable | Description | Default | Required | Example |
|----------|-------------|---------|----------|---------|
| `EPIC_FHIR_BASE_URL` | Epic FHIR API endpoint | N/A | ✅ Yes | `https://fhir.epic.com/interconnect-fhir-oauth/api/FHIR/R4` |
| `EPIC_CLIENT_ID` | Epic OAuth client ID | N/A | ✅ Yes | `abc123-def456-ghi789` |
| `EPIC_PRIVATE_KEY_PATH` | Path to private key (PEM format) | N/A | ✅ Yes | `/Users/you/keys/epic-private-key.pem` |
| `EPIC_SANDBOX_MODE` | Enable sandbox mode | `false` | ⚠️ Optional | `true` or `false` |

#### MongoDB Configuration:

| Variable | Description | Default | Required | Example |
|----------|-------------|---------|----------|---------|
| `MONGODB_URI` | MongoDB connection string | `mongodb://localhost:27017` | ✅ Yes | `mongodb://localhost:27017` |
| `MONGODB_DB_NAME` | Main database name | `pa_autofill` | ✅ Yes | `pa_autofill` |

#### Redis Configuration:

| Variable | Description | Default | Required | Example |
|----------|-------------|---------|----------|---------|
| `REDIS_HOST` | Redis server host | `localhost` | ✅ Yes | `localhost` or `redis.example.com` |
| `REDIS_PORT` | Redis server port | `6379` | ✅ Yes | `6379` |
| `REDIS_CACHE_TTL` | Cache time-to-live (seconds) | `900` | ✅ Yes | `900` (15 minutes) |

#### Service Configuration:

| Variable | Description | Default | Required | Example |
|----------|-------------|---------|----------|---------|
| `LOG_LEVEL` | Logging level | `DEBUG` | ✅ Yes | `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `PORT` | Service port | `8001` | ✅ Yes | `8001` |
| `ENVIRONMENT` | Environment name | `development` | ✅ Yes | `development`, `staging`, `production` |
| `CORS_ORIGINS` | CORS allowed origins | `*` | ✅ Yes | `*` or `http://localhost:5173` |

#### Dependent Services:

| Variable | Description | Default | Required | Example |
|----------|-------------|---------|----------|---------|
| `AUDIT_LOGGER_URL` | Audit Logger service URL | N/A | ✅ Yes | `http://localhost:8003/v1` |

### Epic FHIR Setup Notes:

#### Getting Epic Credentials:

1. **Register Application:**
   - Go to [Epic FHIR Portal](https://fhir.epic.com/)
   - Create a new application
   - Note your Client ID

2. **Generate Private Key:**
   ```bash
   # Generate RS384 private key
   openssl genrsa -out epic-private-key.pem 2048

   # Extract public key
   openssl rsa -in epic-private-key.pem -pubout -out epic-public-key.pem
   ```

3. **Upload Public Key:**
   - Upload `epic-public-key.pem` to Epic portal
   - Epic will validate and approve

4. **Configure Service:**
   ```bash
   EPIC_CLIENT_ID=your-client-id-from-epic
   EPIC_PRIVATE_KEY_PATH=/absolute/path/to/epic-private-key.pem
   ```

#### Sandbox vs Production:

**Sandbox Mode** (`EPIC_SANDBOX_MODE=true`):
- Use Epic's test environment
- No real patient data
- Faster approval process
- Endpoint: `https://fhir.epic.com/interconnect-fhir-oauth/api/FHIR/R4`

**Production Mode** (`EPIC_SANDBOX_MODE=false`):
- Use Epic's production environment
- Real patient data (PHI)
- Requires Epic approval and BAA
- Endpoint provided by your Epic contact

---

## 3. Agent Orchestrator Service (Port 8002)

**Location:** `services/agent-orchestrator/.env`

### Required Variables:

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

### Variable Details:

#### Azure OpenAI Configuration:

| Variable | Description | Default | Required | Example |
|----------|-------------|---------|----------|---------|
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI resource endpoint | N/A | ✅ Yes | `https://my-resource.openai.azure.com/` |
| `AZURE_OPENAI_API_KEY` | Azure OpenAI API key | N/A | ✅ Yes | `abc123def456ghi789...` |
| `AZURE_OPENAI_DEPLOYMENT` | GPT-4 deployment name | `gpt-4-1106-preview` | ✅ Yes | `gpt-4-1106-preview` |
| `AZURE_OPENAI_API_VERSION` | Azure OpenAI API version | `2024-02-15-preview` | ✅ Yes | `2024-02-15-preview` |
| `AZURE_OPENAI_TEMPERATURE` | Temperature for generation | `0.3` | ⚠️ Optional | `0.0` to `1.0` (lower = more consistent) |
| `AZURE_OPENAI_MAX_TOKENS` | Max tokens per response | `4000` | ⚠️ Optional | `1000` to `4000` |

#### MongoDB Configuration:

| Variable | Description | Default | Required | Example |
|----------|-------------|---------|----------|---------|
| `MONGODB_URI` | MongoDB connection string | `mongodb://localhost:27017` | ✅ Yes | `mongodb://localhost:27017` |
| `MONGODB_DB_NAME` | Main database name | `pa_autofill` | ✅ Yes | `pa_autofill` |

#### Dependent Services:

| Variable | Description | Default | Required | Example |
|----------|-------------|---------|----------|---------|
| `DATA_INGESTOR_URL` | Data Ingestor service URL | N/A | ✅ Yes | `http://localhost:8001/v1` |
| `AUDIT_LOGGER_URL` | Audit Logger service URL | N/A | ✅ Yes | `http://localhost:8003/v1` |

#### Service Configuration:

| Variable | Description | Default | Required | Example |
|----------|-------------|---------|----------|---------|
| `LOG_LEVEL` | Logging level | `DEBUG` | ✅ Yes | `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `PORT` | Service port | `8002` | ✅ Yes | `8002` |
| `ENVIRONMENT` | Environment name | `development` | ✅ Yes | `development`, `staging`, `production` |
| `CORS_ORIGINS` | CORS allowed origins | `*` | ✅ Yes | `*` or `http://localhost:5173` |

### Azure OpenAI Setup Notes:

#### Getting Azure OpenAI Credentials:

1. **Create Azure Account:**
   - Go to [Azure Portal](https://portal.azure.com/)
   - Sign up or sign in

2. **Create OpenAI Resource:**
   - Search for "Azure OpenAI Service"
   - Click "Create"
   - Fill in details:
     - Resource group: `pa-autofill-rg`
     - Region: Choose closest to you
     - Name: `pa-autofill-openai`
     - Pricing tier: Standard

3. **Deploy GPT-4 Model:**
   - Go to your OpenAI resource
   - Click "Model deployments" → "Manage deployments"
   - Click "Create new deployment"
   - Select model: `gpt-4-1106-preview`
   - Deployment name: `gpt-4-1106-preview`
   - Click "Create"

4. **Get Credentials:**
   - Go to "Keys and Endpoint"
   - Copy **Endpoint**: `https://your-resource.openai.azure.com/`
   - Copy **Key 1**: Your API key
   - Note **Deployment name**: `gpt-4-1106-preview`

5. **Configure Service:**
   ```bash
   AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
   AZURE_OPENAI_API_KEY=your-api-key-here
   AZURE_OPENAI_DEPLOYMENT=gpt-4-1106-preview
   ```

#### Model Parameters:

**Temperature** (`AZURE_OPENAI_TEMPERATURE`):
- **0.0-0.3:** Very consistent, deterministic (recommended for medical)
- **0.3-0.5:** Balanced consistency and creativity
- **0.5-1.0:** More creative, less predictable

**Max Tokens** (`AZURE_OPENAI_MAX_TOKENS`):
- **1000-2000:** Short suggestions
- **2000-4000:** Detailed suggestions with reasoning (recommended)
- **4000+:** Very detailed responses (slower, more expensive)

#### Cost Estimation:

For GPT-4 (1106-preview):
- **Input:** ~$0.01 per 1K tokens
- **Output:** ~$0.03 per 1K tokens

**Example:** 10 PA requests/day with 3 suggestions each:
- Avg input: 800 tokens/request
- Avg output: 400 tokens/suggestion × 3 = 1200 tokens
- Daily cost: ~$0.50
- Monthly cost: ~$15

---

## 4. Environment Variable Summary

### By Service:

#### Audit Logger (3 unique vars):
- `MONGODB_AUDIT_DB_NAME` ✅
- `PORT=8003` ✅
- Standard MongoDB, logging, CORS

#### Data Ingestor (8 unique vars):
- `EPIC_FHIR_BASE_URL` ✅
- `EPIC_CLIENT_ID` ✅
- `EPIC_PRIVATE_KEY_PATH` ✅
- `EPIC_SANDBOX_MODE` ⚠️
- `REDIS_HOST` ✅
- `REDIS_PORT` ✅
- `REDIS_CACHE_TTL` ✅
- `AUDIT_LOGGER_URL` ✅
- `PORT=8001` ✅
- Standard MongoDB, logging, CORS

#### Agent Orchestrator (10 unique vars):
- `AZURE_OPENAI_ENDPOINT` ✅
- `AZURE_OPENAI_API_KEY` ✅
- `AZURE_OPENAI_DEPLOYMENT` ✅
- `AZURE_OPENAI_API_VERSION` ✅
- `AZURE_OPENAI_TEMPERATURE` ⚠️
- `AZURE_OPENAI_MAX_TOKENS` ⚠️
- `DATA_INGESTOR_URL` ✅
- `AUDIT_LOGGER_URL` ✅
- `PORT=8002` ✅
- Standard MongoDB, logging, CORS

### Common Variables:
- `MONGODB_URI=mongodb://localhost:27017`
- `LOG_LEVEL=DEBUG`
- `ENVIRONMENT=development`
- `CORS_ORIGINS=*`

---

## 5. Quick Start Configurations

### Minimal Setup (Local Testing):

**Works without external services** - uses local MongoDB and Redis only.

#### Audit Logger:
```bash
MONGODB_URI=mongodb://localhost:27017
MONGODB_AUDIT_DB_NAME=pa_autofill_audit
LOG_LEVEL=DEBUG
PORT=8003
ENVIRONMENT=development
CORS_ORIGINS=*
```

#### Data Ingestor:
```bash
# Epic FHIR (can be mocked for testing)
EPIC_FHIR_BASE_URL=https://fhir.epic.com/interconnect-fhir-oauth/api/FHIR/R4
EPIC_CLIENT_ID=test-client-id
EPIC_PRIVATE_KEY_PATH=/path/to/test-key.pem
EPIC_SANDBOX_MODE=true

# Local services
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

#### Agent Orchestrator:
```bash
# Azure OpenAI (REQUIRED for AI suggestions)
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-api-key
AZURE_OPENAI_DEPLOYMENT=gpt-4-1106-preview
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# Local services
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=pa_autofill
DATA_INGESTOR_URL=http://localhost:8001/v1
AUDIT_LOGGER_URL=http://localhost:8003/v1
LOG_LEVEL=DEBUG
PORT=8002
ENVIRONMENT=development
CORS_ORIGINS=*
```

### Production Setup:

**Key differences from development:**

1. **CORS:** Specific origins instead of `*`
   ```bash
   CORS_ORIGINS=https://app.example.com,https://admin.example.com
   ```

2. **Log Level:** `INFO` or `WARNING` instead of `DEBUG`
   ```bash
   LOG_LEVEL=INFO
   ```

3. **Environment:** `production`
   ```bash
   ENVIRONMENT=production
   ```

4. **MongoDB:** Production cluster
   ```bash
   MONGODB_URI=mongodb+srv://user:pass@cluster.mongodb.net/
   ```

5. **Redis:** Production instance (Azure Cache)
   ```bash
   REDIS_HOST=pa-autofill-cache.redis.cache.windows.net
   REDIS_PORT=6380
   ```

6. **Epic FHIR:** Production endpoint
   ```bash
   EPIC_SANDBOX_MODE=false
   EPIC_FHIR_BASE_URL=https://fhir.yourhospital.com/api/FHIR/R4
   ```

---

## 6. Troubleshooting

### MongoDB Connection Failed:
```bash
# Check if MongoDB is running
docker ps | grep mongo

# Test connection
mongosh mongodb://localhost:27017

# Common issue: Wrong URI
# ✗ mongodb://localhost:27017/
# ✓ mongodb://localhost:27017
```

### Redis Connection Failed:
```bash
# Check if Redis is running
docker ps | grep redis

# Test connection
redis-cli ping

# Common issue: Wrong host/port
# Check REDIS_HOST and REDIS_PORT match your Redis instance
```

### Epic FHIR Authentication Failed:
```bash
# Check private key exists
ls -la /path/to/epic-private-key.pem

# Check private key format (should be PEM)
head -1 /path/to/epic-private-key.pem
# Should show: -----BEGIN RSA PRIVATE KEY-----

# Common issues:
# 1. Wrong path (use absolute path)
# 2. Wrong key format (must be PEM, RS384)
# 3. Public key not uploaded to Epic
# 4. Client ID mismatch
```

### Azure OpenAI Authentication Failed:
```bash
# Test endpoint directly
curl https://your-resource.openai.azure.com/openai/deployments?api-version=2024-02-15-preview \
  -H "api-key: your-api-key"

# Common issues:
# 1. Wrong endpoint format (must end with /)
# 2. Wrong API key
# 3. Deployment name mismatch
# 4. API version mismatch
```

### Service Can't Reach Other Services:
```bash
# Check services are running
curl http://localhost:8003/health  # Audit Logger
curl http://localhost:8001/health  # Data Ingestor
curl http://localhost:8002/health  # Agent Orchestrator

# Common issues:
# 1. SERVICE_URL missing /v1 at the end
# 2. Wrong port number
# 3. Service not started
```

---

## 7. Environment Variable Validation

### Validation Script:

Create `scripts/validate-env.sh`:

```bash
#!/bin/bash

# Validate Audit Logger
echo "Validating Audit Logger..."
if [ -f services/audit-logger/.env ]; then
  source services/audit-logger/.env
  [ -z "$MONGODB_URI" ] && echo "✗ MONGODB_URI missing" || echo "✓ MONGODB_URI set"
  [ -z "$MONGODB_AUDIT_DB_NAME" ] && echo "✗ MONGODB_AUDIT_DB_NAME missing" || echo "✓ MONGODB_AUDIT_DB_NAME set"
  [ -z "$PORT" ] && echo "✗ PORT missing" || echo "✓ PORT set"
else
  echo "✗ services/audit-logger/.env not found"
fi

# Validate Data Ingestor
echo -e "\nValidating Data Ingestor..."
if [ -f services/data-ingestor/.env ]; then
  source services/data-ingestor/.env
  [ -z "$EPIC_CLIENT_ID" ] && echo "✗ EPIC_CLIENT_ID missing" || echo "✓ EPIC_CLIENT_ID set"
  [ -z "$REDIS_HOST" ] && echo "✗ REDIS_HOST missing" || echo "✓ REDIS_HOST set"
  [ -f "$EPIC_PRIVATE_KEY_PATH" ] && echo "✓ EPIC_PRIVATE_KEY exists" || echo "✗ EPIC_PRIVATE_KEY not found"
else
  echo "✗ services/data-ingestor/.env not found"
fi

# Validate Agent Orchestrator
echo -e "\nValidating Agent Orchestrator..."
if [ -f services/agent-orchestrator/.env ]; then
  source services/agent-orchestrator/.env
  [ -z "$AZURE_OPENAI_ENDPOINT" ] && echo "✗ AZURE_OPENAI_ENDPOINT missing" || echo "✓ AZURE_OPENAI_ENDPOINT set"
  [ -z "$AZURE_OPENAI_API_KEY" ] && echo "✗ AZURE_OPENAI_API_KEY missing" || echo "✓ AZURE_OPENAI_API_KEY set"
else
  echo "✗ services/agent-orchestrator/.env not found"
fi
```

Usage:
```bash
chmod +x scripts/validate-env.sh
./scripts/validate-env.sh
```

---

## 8. Security Best Practices

### Development:
- ✅ Use `.env` files (git-ignored)
- ✅ Use `CORS_ORIGINS=*` is OK
- ✅ Use `LOG_LEVEL=DEBUG` for troubleshooting
- ✅ Use test/sandbox credentials

### Production:
- ✅ Use Azure Key Vault for secrets
- ✅ Use specific CORS origins
- ✅ Use `LOG_LEVEL=INFO` or `WARNING`
- ✅ Use production credentials
- ✅ Enable MongoDB authentication
- ✅ Enable Redis authentication
- ✅ Use HTTPS/TLS everywhere
- ⚠️ Never commit `.env` files
- ⚠️ Rotate keys regularly
- ⚠️ Use read-only database users where possible

---

## 9. Example Complete .env Files

### For Copy-Paste Setup:

Save these to respective `.env` files:

#### `services/audit-logger/.env`:
```bash
MONGODB_URI=mongodb://localhost:27017
MONGODB_AUDIT_DB_NAME=pa_autofill_audit
LOG_LEVEL=DEBUG
PORT=8003
ENVIRONMENT=development
CORS_ORIGINS=*
```

#### `services/data-ingestor/.env`:
```bash
EPIC_FHIR_BASE_URL=https://fhir.epic.com/interconnect-fhir-oauth/api/FHIR/R4
EPIC_CLIENT_ID=YOUR_EPIC_CLIENT_ID_HERE
EPIC_PRIVATE_KEY_PATH=/Users/you/keys/epic-private-key.pem
EPIC_SANDBOX_MODE=true
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=pa_autofill
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_CACHE_TTL=900
LOG_LEVEL=DEBUG
PORT=8001
ENVIRONMENT=development
CORS_ORIGINS=*
AUDIT_LOGGER_URL=http://localhost:8003/v1
```

#### `services/agent-orchestrator/.env`:
```bash
AZURE_OPENAI_ENDPOINT=https://YOUR_RESOURCE.openai.azure.com/
AZURE_OPENAI_API_KEY=YOUR_AZURE_OPENAI_API_KEY_HERE
AZURE_OPENAI_DEPLOYMENT=gpt-4-1106-preview
AZURE_OPENAI_API_VERSION=2024-02-15-preview
AZURE_OPENAI_TEMPERATURE=0.3
AZURE_OPENAI_MAX_TOKENS=4000
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=pa_autofill
DATA_INGESTOR_URL=http://localhost:8001/v1
AUDIT_LOGGER_URL=http://localhost:8003/v1
LOG_LEVEL=DEBUG
PORT=8002
ENVIRONMENT=development
CORS_ORIGINS=*
```

**Replace the following with your actual values:**
- `YOUR_EPIC_CLIENT_ID_HERE`
- `/Users/you/keys/epic-private-key.pem`
- `YOUR_RESOURCE` (Azure OpenAI resource name)
- `YOUR_AZURE_OPENAI_API_KEY_HERE`

---

**Version:** 1.0.0
**Last Updated:** 2025-01-24
