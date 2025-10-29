# PA AutoFill - Startup Flowchart

Visual guide for starting backend services in the correct order.

---

## Startup Sequence

```
┌─────────────────────────────────────────────────────────┐
│                    START HERE                            │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
          ┌──────────────────────┐
          │  STEP 1: Check       │
          │  Prerequisites       │
          │  - Python 3.11+      │
          │  - Docker            │
          │  - Poetry/pip        │
          └──────────┬───────────┘
                     │
                     ▼
          ┌──────────────────────┐
          │  STEP 2: Start       │
          │  Infrastructure      │
          │  ┌────────────────┐  │
          │  │ docker-compose │  │
          │  │ -f docker-     │  │
          │  │ compose.dev.yml│  │
          │  │ up -d          │  │
          │  └────────────────┘  │
          └──────────┬───────────┘
                     │
      ┌──────────────┴──────────────┐
      │                             │
      ▼                             ▼
┌──────────┐                  ┌──────────┐
│ MongoDB  │                  │  Redis   │
│ Port:    │                  │ Port:    │
│ 27017    │                  │ 6379     │
└─────┬────┘                  └─────┬────┘
      │                             │
      └──────────────┬──────────────┘
                     │
                     ▼
          ┌──────────────────────┐
          │  STEP 3: Init DB     │
          │  ┌────────────────┐  │
          │  │ python3        │  │
          │  │ scripts/       │  │
          │  │ init-db.py     │  │
          │  └────────────────┘  │
          │                      │
          │  Creates:            │
          │  • pa_requests       │
          │  • ai_suggestions    │
          │  • audit_events      │
          │  • payers            │
          │  • indexes           │
          └──────────┬───────────┘
                     │
                     ▼
          ┌──────────────────────┐
          │  STEP 4: Configure   │
          │  Environment         │
          │                      │
          │  Copy .env files:    │
          │  • audit-logger      │
          │  • data-ingestor     │
          │  • agent-orchestrator│
          └──────────┬───────────┘
                     │
                     ▼
          ┌──────────────────────┐
          │  STEP 5: Install     │
          │  Dependencies        │
          │                      │
          │  Option 1: Poetry    │
          │  poetry install      │
          │                      │
          │  Option 2: pip       │
          │  pip install -r      │
          │  requirements.txt    │
          └──────────┬───────────┘
                     │
      ┌──────────────┴──────────────┐
      │                             │
      ▼                             │
┌──────────────┐                    │
│ TERMINAL 1   │                    │
│              │                    │
│ Start Audit  │                    │
│ Logger       │                    │
│              │                    │
│ Port: 8003   │◄───────────────────┤
└──────┬───────┘                    │
       │                            │
       │ Wait for startup           │
       │ (Check logs)               │
       │                            │
       ▼                            │
┌──────────────┐                    │
│ TERMINAL 2   │                    │
│              │                    │
│ Start Data   │                    │
│ Ingestor     │                    │
│              │                    │
│ Port: 8001   │◄───────────────────┤
└──────┬───────┘                    │
       │                            │
       │ Wait for startup           │
       │ (Check logs)               │
       │                            │
       ▼                            │
┌──────────────┐                    │
│ TERMINAL 3   │                    │
│              │                    │
│ Start Agent  │                    │
│ Orchestrator │                    │
│              │                    │
│ Port: 8002   │◄───────────────────┘
└──────┬───────┘
       │
       │ All services running
       │
       ▼
┌──────────────────────┐
│  STEP 6: Verify      │
│                      │
│  Health Checks:      │
│  • localhost:8003    │
│  • localhost:8001    │
│  • localhost:8002    │
│                      │
│  All return:         │
│  {"status":"healthy"}│
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│   ✅ READY!          │
│                      │
│  Access API Docs:    │
│  • :8003/docs        │
│  • :8001/docs        │
│  • :8002/docs        │
└──────────────────────┘
```

---

## Service Dependencies

```
┌────────────────────────────────────────────────────┐
│                 Infrastructure                      │
│  ┌──────────┐              ┌──────────┐            │
│  │ MongoDB  │              │  Redis   │            │
│  │ :27017   │              │  :6379   │            │
│  └────┬─────┘              └────┬─────┘            │
│       │                         │                  │
│       │                         │                  │
└───────┼─────────────────────────┼──────────────────┘
        │                         │
        │                         │
        ▼                         │
┌────────────────┐                │
│ Audit Logger   │◄───────────────┼──────────┐
│ Port: 8003     │                │          │
│                │                │          │
│ Logs all PHI   │                │          │
│ access         │                │          │
└────────┬───────┘                │          │
         │                        │          │
         │ Depends on             │          │
         │ MongoDB                │          │
         │                        ▼          │
         │              ┌──────────────────┐ │
         │              │ Data Ingestor    │ │
         │              │ Port: 8001       │ │
         │              │                  │ │
         │              │ Depends on:      │ │
         │              │ • MongoDB        │ │
         │              │ • Redis          │ │
         └──────────────┤ • Audit Logger   │ │
                        │ • Epic FHIR      │ │
                        └────────┬─────────┘ │
                                 │           │
                                 │           │
                        ┌────────▼─────────┐ │
                        │ Agent            │ │
                        │ Orchestrator     │ │
                        │ Port: 8002       │ │
                        │                  │ │
                        │ Depends on:      │ │
                        │ • MongoDB        │ │
                        │ • Data Ingestor  ├─┘
                        │ • Audit Logger   ├───┘
                        │ • Azure OpenAI   │
                        └──────────────────┘
```

---

## Startup Order (IMPORTANT!)

**Services MUST start in this order:**

```
1. MongoDB       ✅ (Infrastructure)
2. Redis         ✅ (Infrastructure)
3. Audit Logger  ✅ (No dependencies on other services)
4. Data Ingestor ⚠️  (Needs Audit Logger)
5. Agent Orch.   ⚠️  (Needs Audit Logger + Data Ingestor)
```

**❌ WRONG ORDER:**
If you start Agent Orchestrator before Audit Logger:
```
ERROR: Cannot connect to http://localhost:8003/v1
```

**✅ CORRECT ORDER:**
Wait for each service to fully start before starting the next.

---

## Terminal Layout

```
┌─────────────────────────────────────────────────────────┐
│                                                         │
│  YOUR WORKSPACE                                         │
│                                                         │
│  ┌─────────────────┐  ┌─────────────────┐             │
│  │ Terminal 1      │  │ Terminal 2      │             │
│  │                 │  │                 │             │
│  │ Audit Logger    │  │ Data Ingestor   │             │
│  │ Port 8003       │  │ Port 8001       │             │
│  │                 │  │                 │             │
│  │ poetry run      │  │ poetry run      │             │
│  │ python main.py  │  │ python main.py  │             │
│  │                 │  │                 │             │
│  │ [LOGS STREAM]   │  │ [LOGS STREAM]   │             │
│  └─────────────────┘  └─────────────────┘             │
│                                                         │
│  ┌─────────────────┐  ┌─────────────────┐             │
│  │ Terminal 3      │  │ Terminal 4      │             │
│  │                 │  │                 │             │
│  │ Agent Orch.     │  │ Testing         │             │
│  │ Port 8002       │  │                 │             │
│  │                 │  │ curl commands   │             │
│  │ poetry run      │  │ API testing     │             │
│  │ python main.py  │  │                 │             │
│  │                 │  │ $ curl :8003/   │             │
│  │ [LOGS STREAM]   │  │   health        │             │
│  └─────────────────┘  └─────────────────┘             │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

---

## Health Check Flow

```
┌──────────────┐
│  Test        │
│  Terminal    │
└──────┬───────┘
       │
       │ curl http://localhost:8003/health
       ▼
┌──────────────┐
│ Audit Logger │──► {"status": "healthy"} ✅
└──────────────┘

       │ curl http://localhost:8001/health
       ▼
┌──────────────┐
│ Data         │──► {"status": "healthy"} ✅
│ Ingestor     │
└──────────────┘

       │ curl http://localhost:8002/health
       ▼
┌──────────────┐
│ Agent        │──► {"status": "healthy"} ✅
│ Orchestrator │
└──────────────┘

       │ All healthy?
       ▼
┌──────────────┐
│  ✅ READY!   │
└──────────────┘
```

---

## What Each Service Needs

### Audit Logger ✅ (Simplest)
```
Required:
  ✅ MongoDB running
  ✅ .env file configured

Optional:
  - Nothing else

Can run standalone: YES
```

### Data Ingestor ⚠️ (Medium)
```
Required:
  ✅ MongoDB running
  ✅ Redis running
  ✅ Audit Logger running (port 8003)
  ✅ .env file configured

Optional:
  ⚠️ Epic FHIR credentials (for clinical data)

Can run standalone: NO (needs Audit Logger)
```

### Agent Orchestrator ⚠️ (Complex)
```
Required:
  ✅ MongoDB running
  ✅ Audit Logger running (port 8003)
  ✅ Data Ingestor running (port 8001)
  ✅ .env file configured

Optional:
  ⚠️ Azure OpenAI credentials (for AI suggestions)

Can run standalone: NO (needs Audit Logger + Data Ingestor)
```

---

## Quick Checklist

Before starting services:

- [ ] Docker containers running (MongoDB + Redis)
- [ ] Database initialized (collections + indexes)
- [ ] .env files created and configured
- [ ] Dependencies installed (poetry install OR pip install)
- [ ] 3 terminal windows open

During startup:

- [ ] Start Audit Logger first
- [ ] Wait for "Application startup complete"
- [ ] Start Data Ingestor second
- [ ] Wait for "Application startup complete"
- [ ] Start Agent Orchestrator third
- [ ] Wait for "Application startup complete"

After startup:

- [ ] Test health checks (all return healthy)
- [ ] Access API docs (:8003/docs, :8001/docs, :8002/docs)
- [ ] Run test commands

---

## Common Startup Errors

### Error 1: "Port already in use"
```
└─► Kill process using that port
    lsof -i :8003
    kill -9 <PID>
```

### Error 2: "Cannot connect to MongoDB"
```
└─► Start MongoDB container
    docker-compose -f infrastructure/docker-compose.dev.yml up -d
```

### Error 3: "Cannot connect to Audit Logger"
```
└─► Start Audit Logger FIRST
    It must be running before other services
```

### Error 4: "Module not found"
```
└─► Install dependencies
    poetry install
    OR
    pip install -r requirements.txt
```

---

## Success Indicators

**You'll know everything is working when:**

1. ✅ All 3 terminals show: "Application startup complete"
2. ✅ Health checks return: `{"status": "healthy"}`
3. ✅ API docs are accessible at `:8003/docs`, `:8001/docs`, `:8002/docs`
4. ✅ No error messages in terminal logs
5. ✅ MongoDB shows 5 payers: `db.payers.count()` returns 5

---

**For detailed step-by-step instructions, see:** [MANUAL_STARTUP_GUIDE.md](./MANUAL_STARTUP_GUIDE.md)

**For quick copy-paste commands, see:** [QUICK_START_COMMANDS.md](./QUICK_START_COMMANDS.md)
