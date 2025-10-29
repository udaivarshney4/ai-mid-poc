# Quick Start Commands - Backend Services

**Copy-paste commands for starting PA AutoFill backend.**

---

## 🚀 First Time Setup (One-time only)

```bash
# 1. Start infrastructure
cd /Users/anuj.goswami/Documents/ai_agent/aisys/infrastructure
docker-compose -f docker-compose.dev.yml up -d

# 2. Initialize database
cd /Users/anuj.goswami/Documents/ai_agent/aisys
python3 scripts/init-db.py

# 3. Copy environment files
cp services/audit-logger/.env.example services/audit-logger/.env
cp services/data-ingestor/.env.example services/data-ingestor/.env
cp services/agent-orchestrator/.env.example services/agent-orchestrator/.env

# 4. Edit .env files with your credentials
# nano services/data-ingestor/.env          # Add Epic FHIR
# nano services/agent-orchestrator/.env     # Add Azure OpenAI

# 5. Install dependencies (choose Poetry OR pip)
cd services/audit-logger && poetry install
cd ../data-ingestor && poetry install
cd ../agent-orchestrator && poetry install
```

---

## 📦 Daily Startup (3 Terminals)

### Terminal 1: Audit Logger
```bash
cd /Users/anuj.goswami/Documents/ai_agent/aisys/services/audit-logger/src
poetry run python main.py
```

### Terminal 2: Data Ingestor
```bash
cd /Users/anuj.goswami/Documents/ai_agent/aisys/services/data-ingestor/src
poetry run python main.py
```

### Terminal 3: Agent Orchestrator
```bash
cd /Users/anuj.goswami/Documents/ai_agent/aisys/services/agent-orchestrator/src
poetry run python main.py
```

---

## ✅ Verify Services

```bash
# Health checks
curl http://localhost:8003/health  # Audit Logger
curl http://localhost:8001/health  # Data Ingestor
curl http://localhost:8002/health  # Agent Orchestrator
```

---

## 🌐 Access API Docs

- **Audit Logger:** http://localhost:8003/docs
- **Data Ingestor:** http://localhost:8001/docs
- **Agent Orchestrator:** http://localhost:8002/docs

---

## 🛑 Stop Services

### Stop Backend (CTRL+C in each terminal)

### Stop Infrastructure
```bash
cd /Users/anuj.goswami/Documents/ai_agent/aisys/infrastructure
docker-compose -f docker-compose.dev.yml down
```

---

## 🧪 Quick Test

```bash
# Create audit event
curl -X POST http://localhost:8003/v1/audit-events \
  -H "Content-Type: application/json" \
  -d '{"eventType":"pa_created","eventCategory":"modification","severity":"info","actor":{"userId":"TEST","userType":"provider","ipAddress":"127.0.0.1","userAgent":"curl"},"resource":{"resourceType":"pa_request","resourceId":"TEST-001","patientId":"MRN001"},"action":"create","outcome":"success","correlationId":"test-001","sessionId":"session-001","source":"manual"}'

# Query events
curl http://localhost:8003/v1/audit-events?limit=5
```

---

## 🔧 Troubleshooting

```bash
# Check if MongoDB is running
docker ps | grep mongo

# Check if Redis is running
docker ps | grep redis

# Restart infrastructure
docker-compose -f infrastructure/docker-compose.dev.yml restart

# Check what's using a port
lsof -i :8003  # or 8001, 8002
```

---

## 📚 Full Documentation

- **Complete Manual:** [MANUAL_STARTUP_GUIDE.md](./MANUAL_STARTUP_GUIDE.md)
- **Environment Setup:** [ENV_VARIABLES_GUIDE.md](./ENV_VARIABLES_GUIDE.md)
- **API Testing:** `./scripts/test-api.sh`
