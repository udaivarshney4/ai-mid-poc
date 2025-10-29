#!/usr/bin/env python3
"""
Database initialization script for PA AutoFill workflow.
Creates MongoDB collections, indexes, and seeds initial data.
"""

import sys
from pymongo import MongoClient, ASCENDING, DESCENDING
from datetime import datetime

# MongoDB connection
MONGODB_URI = "mongodb://localhost:27017"
DB_NAME = "pa_autofill"
AUDIT_DB_NAME = "pa_autofill_audit"


def create_indexes(db):
    """Create MongoDB indexes per data-model.md specifications."""
    print("Creating indexes...")

    # PriorAuthorizationRequest indexes
    pa_requests = db.pa_requests
    pa_requests.create_index([("providerId", ASCENDING), ("status", ASCENDING), ("createdAt", DESCENDING)])
    pa_requests.create_index([("draftExpiresAt", ASCENDING)], expireAfterSeconds=0, partialFilterExpression={"isDraft": True})
    pa_requests.create_index([("correlationId", ASCENDING)])
    pa_requests.create_index([("patient.patientId", ASCENDING)])
    pa_requests.create_index([("submission.submittedAt", DESCENDING)])
    print("  ✓ Created pa_requests indexes")

    # AISuggestion indexes
    ai_suggestions = db.ai_suggestions
    ai_suggestions.create_index([("paRequestId", ASCENDING), ("fieldId", ASCENDING)])
    ai_suggestions.create_index([("providerAction", ASCENDING), ("createdAt", DESCENDING)])
    ai_suggestions.create_index([("correlationId", ASCENDING)])
    print("  ✓ Created ai_suggestions indexes")

    # PatientClinicalData indexes
    clinical_data = db.patient_clinical_data
    clinical_data.create_index([("patientId", ASCENDING)])
    clinical_data.create_index([("cacheExpiresAt", ASCENDING)], expireAfterSeconds=0)
    clinical_data.create_index([("sessionId", ASCENDING)])
    print("  ✓ Created patient_clinical_data indexes")

    # Payer indexes
    payers = db.payers
    payers.create_index([("payerId", ASCENDING)], unique=True)
    payers.create_index([("isActive", ASCENDING)])
    print("  ✓ Created payers indexes")

    print("✓ All indexes created successfully")


def create_audit_indexes(audit_db):
    """Create audit event indexes."""
    print("Creating audit indexes...")

    audit_events = audit_db.audit_events
    audit_events.create_index([("timestamp", DESCENDING)])
    audit_events.create_index([("resource.patientId", ASCENDING), ("timestamp", DESCENDING)])
    audit_events.create_index([("actor.userId", ASCENDING), ("timestamp", DESCENDING)])
    audit_events.create_index([("correlationId", ASCENDING)])
    audit_events.create_index([("eventType", ASCENDING), ("timestamp", DESCENDING)])

    print("✓ Audit indexes created successfully")


def seed_payers(db):
    """Seed initial payer configuration data."""
    print("Seeding payer data...")

    payers = db.payers

    payer_configs = [
        {
            "payerId": "PAYER001",
            "payerName": "UnitedHealthcare",
            "submissionType": "api",
            "apiConfig": {
                "endpoint": "https://api.uhc.com/pa/submit",
                "authMethod": "oauth2",
                "credentialsRef": "azure-kv://uhc-credentials"
            },
            "supportedTherapeuticAreas": ["glp1", "cgrp"],
            "formTemplateVersion": "1.0",
            "isActive": True,
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        },
        {
            "payerId": "PAYER002",
            "payerName": "Anthem",
            "submissionType": "api",
            "apiConfig": {
                "endpoint": "https://api.anthem.com/prior-auth",
                "authMethod": "api_key",
                "credentialsRef": "azure-kv://anthem-api-key"
            },
            "supportedTherapeuticAreas": ["glp1", "cgrp"],
            "formTemplateVersion": "1.0",
            "isActive": True,
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        },
        {
            "payerId": "PAYER003",
            "payerName": "Cigna",
            "submissionType": "api",
            "apiConfig": {
                "endpoint": "https://api.cigna.com/preauth",
                "authMethod": "oauth2",
                "credentialsRef": "azure-kv://cigna-credentials"
            },
            "supportedTherapeuticAreas": ["glp1", "cgrp"],
            "formTemplateVersion": "1.0",
            "isActive": True,
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        },
        {
            "payerId": "PAYER004",
            "payerName": "Aetna",
            "submissionType": "edi",
            "ediConfig": {
                "ediVersion": "5010",
                "submissionEndpoint": "https://clearinghouse.example.com/edi",
                "tradingPartnerId": "AETNA001"
            },
            "supportedTherapeuticAreas": ["glp1", "cgrp"],
            "formTemplateVersion": "1.0",
            "isActive": True,
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        },
        {
            "payerId": "PAYER005",
            "payerName": "Blue Cross Blue Shield",
            "submissionType": "api",
            "apiConfig": {
                "endpoint": "https://api.bcbs.com/authorization",
                "authMethod": "oauth2",
                "credentialsRef": "azure-kv://bcbs-credentials"
            },
            "supportedTherapeuticAreas": ["glp1", "cgrp"],
            "formTemplateVersion": "1.0",
            "isActive": True,
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        }
    ]

    # Insert if not exists (idempotent)
    for payer in payer_configs:
        payers.update_one(
            {"payerId": payer["payerId"]},
            {"$setOnInsert": payer},
            upsert=True
        )

    print(f"✓ Seeded {len(payer_configs)} payers")


def main():
    """Main initialization function."""
    try:
        # Connect to MongoDB
        print(f"Connecting to MongoDB at {MONGODB_URI}...")
        client = MongoClient(MONGODB_URI)

        # Test connection
        client.admin.command('ping')
        print("✓ Connected to MongoDB")

        # Get databases
        db = client[DB_NAME]
        audit_db = client[AUDIT_DB_NAME]

        # Create collections explicitly
        print("Creating collections...")
        collections = ["pa_requests", "ai_suggestions", "patient_clinical_data", "payers"]
        for coll_name in collections:
            if coll_name not in db.list_collection_names():
                db.create_collection(coll_name)
                print(f"  ✓ Created collection: {coll_name}")

        if "audit_events" not in audit_db.list_collection_names():
            audit_db.create_collection("audit_events")
            print(f"  ✓ Created collection: audit_events (audit database)")

        # Create indexes
        create_indexes(db)
        create_audit_indexes(audit_db)

        # Seed initial data
        seed_payers(db)

        print("\n✅ Database initialization complete!")
        print(f"   Database: {DB_NAME}")
        print(f"   Audit Database: {AUDIT_DB_NAME}")
        print(f"   Collections: {', '.join(collections)}")
        print(f"   Payers seeded: 5")

        return 0

    except Exception as e:
        print(f"\n❌ Error during initialization: {e}", file=sys.stderr)
        return 1
    finally:
        if 'client' in locals():
            client.close()


if __name__ == "__main__":
    sys.exit(main())
