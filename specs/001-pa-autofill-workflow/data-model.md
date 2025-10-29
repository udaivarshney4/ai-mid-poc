# Data Model: AutoFill Prior Authorization Workflow

**Feature**: AutoFill Prior Authorization Workflow for GLP-1 & CGRP
**Date**: 2025-10-22
**Storage**: MongoDB Atlas on Azure

## Overview

This document defines the data entities, schemas, relationships, validation rules, and state transitions for the PA AutoFill workflow. All entities are stored as MongoDB documents with flexible schema to accommodate evolving PA form requirements across payers.

---

## Entity: PriorAuthorizationRequest

**Description**: Represents a formal request to a payer for pre-approval of a medication, including patient information, clinical justification, medication details, and supporting evidence.

**Collection**: `pa_requests`

### Schema

```typescript
{
  _id: ObjectId,                          // MongoDB auto-generated ID
  requestId: string,                      // Unique PA request identifier (UUID)
  status: enum,                           // Current workflow status (see State Transitions)

  // Patient Information
  patient: {
    patientId: string,                    // EHR patient identifier (Epic MRN)
    fhirPatientId: string,                // FHIR Patient resource ID
    firstName: string,
    lastName: string,
    dateOfBirth: Date,
    gender: enum                          // male | female | other | unknown
  },

  // Provider Information
  provider: {
    providerId: string,                   // CMM platform user ID
    npi: string,                          // National Provider Identifier
    firstName: string,
    lastName: string,
    specialty: string,
    email: string
  },

  // Medication & Therapeutic Area
  medication: {
    therapeuticArea: enum,                // glp1 | cgrp
    medicationName: string,               // e.g., "Ozempic", "Aimovig"
    dosage: string,                       // e.g., "1mg weekly"
    duration: string,                     // e.g., "90 days"
    ndc: string                           // National Drug Code (optional)
  },

  // Payer Information
  payer: {
    payerId: string,                      // Internal payer identifier
    payerName: string,                    // e.g., "UnitedHealthcare"
    submissionType: enum                  // api | edi
  },

  // Form Data
  formData: {
    version: string,                      // Internal form version (e.g., "1.0")
    fields: [
      {
        fieldId: string,                  // Unique field identifier
        fieldName: string,                // Human-readable field name
        fieldType: enum,                  // text | textarea | select | radio | checkbox | date
        required: boolean,
        value: any,                       // Field value (string, array, etc.)
        source: enum,                     // ai_suggestion | provider_entry | ehr_data
        editedBy: string,                 // Provider ID if edited
        editedAt: Date                    // Timestamp of last edit
      }
    ],
    payerSpecificFormat: object           // Translated format for payer submission (lazy-generated)
  },

  // Submission Tracking
  submission: {
    submittedAt: Date,                    // Timestamp of initial submission
    trackingReference: string,            // Payer-provided tracking ID
    submissionAttempts: number,           // Number of submission attempts
    lastAttemptAt: Date,                  // Timestamp of last submission attempt
    lastError: string                     // Error message from last failed submission
  },

  // Clinical Data Summary
  clinicalDataSummary: {
    diagnoses: [
      {
        icd10Code: string,                // e.g., "E11.9"
        description: string,              // e.g., "Type 2 diabetes mellitus"
        onsetDate: Date
      }
    ],
    currentMedications: [
      {
        medicationName: string,
        dosage: string,
        startDate: Date
      }
    ],
    labs: [
      {
        loincCode: string,                // e.g., "4548-4"
        name: string,                     // e.g., "Hemoglobin A1c"
        value: string,                    // e.g., "8.5%"
        date: Date
      }
    ],
    vitalSigns: [
      {
        type: enum,                       // weight | bmi | blood_pressure | heart_rate
        value: string,
        date: Date
      }
    ],
    allergies: [
      {
        allergen: string,
        reaction: string
      }
    ]
  },

  // Metadata
  createdAt: Date,                        // Request creation timestamp
  updatedAt: Date,                        // Last update timestamp
  createdBy: string,                      // Provider ID who created request
  lastModifiedBy: string,                 // Provider ID who last modified
  isDraft: boolean,                       // True if saved as draft
  draftExpiresAt: Date,                   // Draft expiration timestamp (90 days from creation)
  correlationId: string                   // For distributed tracing
}
```

### Validation Rules

- `requestId`: MUST be unique, UUID v4 format
- `patient.patientId`: MUST be non-empty string (Epic MRN format)
- `patient.dateOfBirth`: MUST be valid date, not in future
- `provider.npi`: MUST be 10-digit string (NPI validation)
- `medication.therapeuticArea`: MUST be one of: `glp1`, `cgrp`
- `formData.fields[].required`: If `true`, `value` MUST NOT be null or empty string
- `status`: MUST follow valid state transitions (see State Transitions section)
- `isDraft`: If `true`, `status` MUST be `draft`
- `draftExpiresAt`: MUST be 90 days from `createdAt` if `isDraft` is `true`

### Indexes

```javascript
// Compound index for provider dashboard queries
{ providerId: 1, status: 1, createdAt: -1 }

// Index for draft expiration TTL
{ draftExpiresAt: 1 }, { expireAfterSeconds: 0, partialFilterExpression: { isDraft: true } }

// Index for correlation ID tracing
{ correlationId: 1 }

// Index for patient lookup
{ "patient.patientId": 1 }

// Index for submission tracking
{ "submission.submittedAt": -1 }
```

### State Transitions

```
draft → pending_review → pending_submission → submitted → approved
                                           ↓              ↓
                                        failed        denied
                                           ↓
                                       resubmit
```

**State Descriptions**:
- `draft`: PA request saved but not yet reviewed by provider
- `pending_review`: Provider reviewing AI suggestions and form data
- `pending_submission`: Form completed, ready for submission
- `submitted`: PA request successfully transmitted to payer
- `failed`: Submission to payer failed (technical error)
- `resubmit`: Provider re-initiating submission after failure
- `approved`: Payer approved the PA request
- `denied`: Payer denied the PA request

**State Transition Rules**:
- `draft` → `pending_review`: When provider opens draft for review
- `pending_review` → `pending_submission`: When provider completes form
- `pending_submission` → `submitted`: When submission succeeds
- `pending_submission` → `failed`: When submission fails
- `failed` → `resubmit`: When provider retries submission
- `resubmit` → `submitted`: When retry succeeds
- `submitted` → `approved` | `denied`: When payer adjudication completes

### Relationships

- **→ AISuggestion**: One-to-many (PA request has multiple AI suggestions, one per form field)
- **→ AuditEvent**: One-to-many (PA request generates multiple audit events)
- **→ PatientClinicalData**: One-to-one (PA request references clinical data snapshot)

---

## Entity: AISuggestion

**Description**: Represents a machine-generated answer to a PA form question, including the suggested content, confidence level, clinical rationale, and source data references.

**Collection**: `ai_suggestions`

### Schema

```typescript
{
  _id: ObjectId,                          // MongoDB auto-generated ID
  suggestionId: string,                   // Unique suggestion identifier (UUID)

  // Association
  paRequestId: string,                    // Foreign key to PriorAuthorizationRequest
  fieldId: string,                        // Form field this suggestion applies to

  // AI Suggestion Content
  suggestedAnswer: string,                // AI-generated answer text
  confidence: number,                     // Confidence score 0.0-1.0

  // Clinical Reasoning
  rationale: string,                      // Explanation of why this answer was suggested
  sourceReferences: [
    {
      sourceType: enum,                   // diagnosis | medication | lab | vital | allergy | ehr_note
      resourceId: string,                 // FHIR resource ID (e.g., Condition/123)
      resourceType: string,               // FHIR resource type (e.g., "Condition")
      displayText: string,                // Human-readable description
      date: Date,                         // Date of clinical data point
      value: string                       // Value of clinical data (e.g., "8.5% HbA1c")
    }
  ],

  // Provider Interaction
  providerAction: enum,                   // accepted | rejected | edited | null
  providerEditedValue: string,            // If edited, provider's final value
  providerFeedback: string,               // Optional provider feedback on suggestion quality
  actionedAt: Date,                       // Timestamp of provider action

  // AI Model Metadata
  modelVersion: string,                   // GPT model version (e.g., "gpt-4-1106-preview")
  promptVersion: string,                  // Prompt template version (e.g., "1.2")
  tokenUsage: {
    promptTokens: number,
    completionTokens: number,
    totalTokens: number
  },
  inferenceLatency: number,               // AI inference time in milliseconds

  // Metadata
  createdAt: Date,                        // Suggestion generation timestamp
  correlationId: string                   // For distributed tracing
}
```

### Validation Rules

- `suggestionId`: MUST be unique, UUID v4 format
- `paRequestId`: MUST reference existing PA request
- `confidence`: MUST be number between 0.0 and 1.0
- `providerAction`: If not null, MUST be one of: `accepted`, `rejected`, `edited`
- `providerEditedValue`: MUST NOT be null if `providerAction` is `edited`
- `sourceReferences[].sourceType`: MUST be one of: `diagnosis`, `medication`, `lab`, `vital`, `allergy`, `ehr_note`

### Indexes

```javascript
// Index for PA request lookup
{ paRequestId: 1, fieldId: 1 }

// Index for analytics (suggestion acceptance rate)
{ providerAction: 1, createdAt: -1 }

// Index for correlation ID tracing
{ correlationId: 1 }
```

### Relationships

- **← PriorAuthorizationRequest**: Many-to-one (multiple suggestions belong to one PA request)
- **→ PatientClinicalData**: Many-to-one (suggestions reference clinical data via sourceReferences)

---

## Entity: PatientClinicalData

**Description**: Represents relevant health information retrieved from the EHR via FHIR, including diagnoses, medications, lab results, vital signs, and allergies.

**Collection**: `patient_clinical_data`

### Schema

```typescript
{
  _id: ObjectId,                          // MongoDB auto-generated ID

  // Patient & Session
  patientId: string,                      // EHR patient identifier (Epic MRN)
  fhirPatientId: string,                  // FHIR Patient resource ID
  sessionId: string,                      // Session identifier (for caching)

  // FHIR Resources (raw)
  fhirResources: {
    patient: object,                      // FHIR Patient resource
    conditions: [object],                 // FHIR Condition resources
    medicationRequests: [object],         // FHIR MedicationRequest resources
    observations: [object],               // FHIR Observation resources (labs, vitals)
    allergyIntolerances: [object]         // FHIR AllergyIntolerance resources
  },

  // Processed Clinical Data (normalized)
  diagnoses: [
    {
      icd10Code: string,
      description: string,
      onsetDate: Date,
      status: enum,                       // active | resolved | inactive
      fhirResourceId: string              // Reference to FHIR Condition resource
    }
  ],
  currentMedications: [
    {
      medicationName: string,
      dosage: string,
      frequency: string,
      startDate: Date,
      status: enum,                       // active | completed | stopped
      fhirResourceId: string              // Reference to FHIR MedicationRequest resource
    }
  ],
  labs: [
    {
      loincCode: string,
      name: string,
      value: string,
      unit: string,
      referenceRange: string,
      date: Date,
      status: enum,                       // final | preliminary | corrected
      fhirResourceId: string              // Reference to FHIR Observation resource
    }
  ],
  vitalSigns: [
    {
      type: enum,                         // weight | height | bmi | blood_pressure | heart_rate | temperature
      value: string,
      unit: string,
      date: Date,
      fhirResourceId: string
    }
  ],
  allergies: [
    {
      allergen: string,
      reaction: string,
      severity: enum,                     // mild | moderate | severe
      verificationStatus: enum,           // confirmed | unconfirmed | refuted
      fhirResourceId: string
    }
  ],

  // Retrieval Metadata
  retrievedAt: Date,                      // Timestamp of FHIR data retrieval
  retrievalSource: string,                // Epic FHIR endpoint URL
  retrievalDuration: number,              // Retrieval time in milliseconds
  cacheExpiresAt: Date,                   // Cache expiration (15 minutes from retrievedAt)
  correlationId: string                   // For distributed tracing
}
```

### Validation Rules

- `patientId`: MUST be non-empty string
- `fhirPatientId`: MUST be valid FHIR resource reference format
- `sessionId`: MUST be unique per retrieval session
- `cacheExpiresAt`: MUST be 15 minutes from `retrievedAt`
- `diagnoses[].icd10Code`: MUST match ICD-10 format (e.g., "E11.9")
- `labs[].loincCode`: MUST match LOINC format (e.g., "4548-4")

### Indexes

```javascript
// Index for patient lookup
{ patientId: 1 }

// TTL index for cache expiration
{ cacheExpiresAt: 1 }, { expireAfterSeconds: 0 }

// Index for session tracking
{ sessionId: 1 }
```

### Relationships

- **→ PriorAuthorizationRequest**: One-to-many (clinical data can be used for multiple PA requests)
- **← AISuggestion**: One-to-many (clinical data referenced by multiple suggestions)

---

## Entity: PAFormField

**Description**: Represents an individual question or data element on a prior authorization form, including field type, required/optional status, and validation rules.

**Note**: This entity is embedded within `PriorAuthorizationRequest.formData.fields[]` rather than stored as a separate collection. Documented here for completeness.

### Schema (Embedded)

```typescript
{
  fieldId: string,                        // Unique field identifier (e.g., "glp1_diagnosis_code")
  fieldName: string,                      // Human-readable field name
  fieldLabel: string,                     // UI display label
  fieldType: enum,                        // text | textarea | select | radio | checkbox | date | number
  required: boolean,                      // Is this field required for submission?
  value: any,                             // Current field value
  options: [string],                      // Options for select/radio/checkbox types
  validationRules: {
    minLength: number,                    // Min characters (text fields)
    maxLength: number,                    // Max characters
    pattern: string,                      // Regex pattern for validation
    min: number,                          // Min value (number/date fields)
    max: number                           // Max value
  },
  source: enum,                           // ai_suggestion | provider_entry | ehr_data | null
  aiSuggestionId: string,                 // Reference to AISuggestion if source is ai_suggestion
  editedBy: string,                       // Provider ID if edited
  editedAt: Date,                         // Timestamp of last edit
  helpText: string                        // Guidance text for provider
}
```

---

## Entity: Payer

**Description**: Represents the insurance company or healthcare payer to whom the PA request is submitted.

**Collection**: `payers`

### Schema

```typescript
{
  _id: ObjectId,                          // MongoDB auto-generated ID
  payerId: string,                        // Unique payer identifier
  payerName: string,                      // Official payer name

  // Submission Configuration
  submissionType: enum,                   // api | edi
  apiConfig: {
    endpoint: string,                     // API submission URL
    authMethod: enum,                     // oauth2 | api_key
    credentialsRef: string                // Azure Key Vault secret reference
  },
  ediConfig: {
    ediVersion: string,                   // e.g., "5010"
    submissionEndpoint: string,           // EDI clearinghouse endpoint
    tradingPartnerId: string
  },

  // Supported Therapeutic Areas
  supportedTherapeuticAreas: [string],    // e.g., ["glp1", "cgrp"]

  // Form Configuration
  formTemplateVersion: string,            // Internal form template version
  payerSpecificFields: [
    {
      fieldId: string,
      fieldName: string,
      fieldType: enum,
      required: boolean,
      mappingRule: string                 // How to map internal field to payer format
    }
  ],

  // Metadata
  isActive: boolean,                      // Is payer configuration active?
  createdAt: Date,
  updatedAt: Date
}
```

### Validation Rules

- `payerId`: MUST be unique
- `submissionType`: MUST be one of: `api`, `edi`
- `apiConfig`: MUST NOT be null if `submissionType` is `api`
- `ediConfig`: MUST NOT be null if `submissionType` is `edi`
- `supportedTherapeuticAreas[]`: MUST be non-empty array

### Indexes

```javascript
// Index for payer lookup
{ payerId: 1 }, { unique: true }

// Index for active payers
{ isActive: 1 }
```

### Relationships

- **→ PriorAuthorizationRequest**: One-to-many (payer can have multiple PA requests)

---

## Entity: AuditEvent

**Description**: Represents an audit log entry for HIPAA compliance tracking, capturing all PHI access and PA workflow actions.

**Collection**: `audit_events` (separate database, append-only, immutable)

### Schema

```typescript
{
  _id: ObjectId,                          // MongoDB auto-generated ID
  eventId: string,                        // Unique event identifier (UUID)

  // Event Classification
  eventType: enum,                        // pa_created | pa_updated | pa_submitted | clinical_data_accessed | ai_suggestion_generated | form_field_edited | phi_accessed | user_login
  eventCategory: enum,                    // access | modification | submission | authentication
  severity: enum,                         // info | warn | error

  // Actor (Who)
  actor: {
    userId: string,                       // Provider ID or system service account
    userType: enum,                       // provider | system | admin
    ipAddress: string,                    // Source IP address
    userAgent: string                     // Browser/client user agent
  },

  // Resource (What)
  resource: {
    resourceType: enum,                   // pa_request | patient_data | ai_suggestion | form_field
    resourceId: string,                   // ID of affected resource
    patientId: string                     // Patient MRN (for PHI access tracking)
  },

  // Action (How)
  action: enum,                           // create | read | update | delete | submit | access
  actionDetails: object,                  // Action-specific metadata (e.g., field changed, old value, new value)

  // Outcome
  outcome: enum,                          // success | failure
  outcomeDescription: string,             // Error message if failure

  // Context
  correlationId: string,                  // Distributed tracing ID
  sessionId: string,                      // User session ID

  // Metadata
  timestamp: Date,                        // Event timestamp (indexed)
  source: string                          // Service that generated event (e.g., "agent-orchestrator")
}
```

### Validation Rules

- `eventId`: MUST be unique, UUID v4 format
- `eventType`: MUST be one of allowed event types
- `actor.userId`: MUST NOT be null
- `resource.patientId`: MUST NOT be null for PHI-related events
- `timestamp`: MUST NOT be in future

### Indexes

```javascript
// Index for temporal queries
{ timestamp: -1 }

// Index for patient audit trail
{ "resource.patientId": 1, timestamp: -1 }

// Index for user activity
{ "actor.userId": 1, timestamp: -1 }

// Index for correlation tracing
{ correlationId: 1 }

// Index for event type analysis
{ eventType: 1, timestamp: -1 }
```

### Relationships

- **← PriorAuthorizationRequest**: Many-to-one (multiple audit events for one PA request)
- **← AISuggestion**: Many-to-one (audit events for AI suggestion generation)

---

## Data Lifecycle & Retention

| Entity | Retention Period | Deletion Method |
|--------|-----------------|----------------|
| PriorAuthorizationRequest | 7 years (HIPAA minimum) | Manual deletion after retention period |
| AISuggestion | 7 years (tied to PA request) | Cascade delete with PA request |
| PatientClinicalData | 15 minutes (cache only) | TTL index auto-expiration |
| Payer | Indefinite | Manual deletion if payer deprecated |
| AuditEvent | 7 years (HIPAA minimum) | Manual deletion after retention period |

**Notes**:
- Draft PA requests (isDraft=true) auto-expire after 90 days via TTL index
- Patient clinical data is NOT permanently stored (cache only); fresh retrieval from Epic FHIR on each session
- Audit events are immutable (append-only); no updates or deletes allowed within retention period

---

## Data Relationships Diagram

```
┌─────────────────────────────┐
│ PriorAuthorizationRequest   │
│  - requestId                │
│  - patient                  │
│  - provider                 │
│  - formData                 │
│  - clinicalDataSummary      │
└──────────┬──────────────────┘
           │
           │ 1:N
           │
           ▼
┌─────────────────────────────┐         ┌─────────────────────────────┐
│ AISuggestion                │   N:1   │ PatientClinicalData         │
│  - suggestionId             ├────────►│  - patientId                │
│  - paRequestId              │         │  - diagnoses                │
│  - suggestedAnswer          │         │  - currentMedications       │
│  - rationale                │         │  - labs                     │
│  - sourceReferences         │         └─────────────────────────────┘
└──────────┬──────────────────┘
           │
           │ N:1
           │
           ▼
┌─────────────────────────────┐
│ AuditEvent                  │
│  - eventType                │
│  - actor                    │
│  - resource                 │
│  - timestamp                │
└─────────────────────────────┘

┌─────────────────────────────┐
│ Payer                       │
│  - payerId                  │
│  - submissionType           │
│  - formTemplateVersion      │
└──────────┬──────────────────┘
           │
           │ 1:N
           │
           ▼
     (PriorAuthorizationRequest)
```

---

**Data Model Complete**: 2025-10-22
**Next Phase**: Phase 1 - API Contract Design
