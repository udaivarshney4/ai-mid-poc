import React, { useState } from 'react';
import { FormField } from './components/PAForm/FormField';
import { AISuggestionCard } from './components/AISuggestion/AISuggestionCard';
import { FormField as FormFieldType, AISuggestion } from './services/api-client';
import './App.css';

function App() {
  // Demo form fields
  const [fields, setFields] = useState<FormFieldType[]>([
    {
      fieldId: 'diagnosis_code',
      fieldName: 'Primary Diagnosis Code',
      fieldType: 'text',
      required: true,
      helpText: 'ICD-10 code for primary diagnosis',
      value: '',
    },
    {
      fieldId: 'a1c_value',
      fieldName: 'Most Recent A1C',
      fieldType: 'text',
      required: true,
      helpText: 'Hemoglobin A1C percentage',
      value: '',
    },
    {
      fieldId: 'bmi',
      fieldName: 'Current BMI',
      fieldType: 'number',
      required: true,
      helpText: 'Body Mass Index',
      value: '',
    },
    {
      fieldId: 'previous_treatment',
      fieldName: 'Previous Treatment',
      fieldType: 'textarea',
      required: false,
      helpText: 'Describe previous treatments attempted',
      value: '',
    },
    {
      fieldId: 'urgency',
      fieldName: 'Urgency Level',
      fieldType: 'select',
      required: true,
      options: ['Routine', 'Urgent', 'Emergency'],
      value: '',
    },
    {
      fieldId: 'prior_authorization',
      fieldName: 'Prior Authorization Required',
      fieldType: 'radio',
      required: true,
      options: ['Yes', 'No'],
      value: '',
    },
  ]);

  // Demo AI suggestions
  const [suggestions] = useState<AISuggestion[]>([
    {
      suggestionId: 'sugg-001',
      paRequestId: 'pa-demo-001',
      fieldId: 'diagnosis_code',
      fieldName: 'Primary Diagnosis Code',
      suggestedValue: 'E11.9',
      confidence: 0.92,
      confidenceLevel: 'high',
      reasoning: 'Patient has documented Type 2 Diabetes Mellitus based on medical history. ICD-10 code E11.9 represents Type 2 diabetes mellitus without complications.',
      sourceReferences: [
        'Diagnosis: Type 2 Diabetes Mellitus (recorded 2023-10-15)',
        'A1C: 8.2% (recorded 2023-11-20)',
      ],
      providerAction: 'pending',
      createdAt: new Date().toISOString(),
      modelUsed: 'gpt-4-1106-preview',
    },
    {
      suggestionId: 'sugg-002',
      paRequestId: 'pa-demo-001',
      fieldId: 'a1c_value',
      fieldName: 'Most Recent A1C',
      suggestedValue: '8.2%',
      confidence: 0.95,
      confidenceLevel: 'high',
      reasoning: 'Most recent Hemoglobin A1C lab result shows 8.2% from 2023-11-20. This value is above the target range of <7% indicating suboptimal glycemic control.',
      sourceReferences: [
        'Lab Result: HbA1c 8.2% (2023-11-20)',
        'Previous A1C: 8.5% (2023-08-15)',
      ],
      providerAction: 'pending',
      createdAt: new Date().toISOString(),
      modelUsed: 'gpt-4-1106-preview',
    },
    {
      suggestionId: 'sugg-003',
      paRequestId: 'pa-demo-001',
      fieldId: 'bmi',
      fieldName: 'Current BMI',
      suggestedValue: '32.4',
      confidence: 0.88,
      confidenceLevel: 'high',
      reasoning: 'Calculated from most recent vital signs: Weight 210 lbs, Height 5\'8" (68 inches). BMI = 703 × (210 / 68²) = 32.4, indicating obesity.',
      sourceReferences: [
        'Weight: 210 lbs (2023-11-20)',
        'Height: 5\'8" (68 inches)',
      ],
      providerAction: 'pending',
      createdAt: new Date().toISOString(),
      modelUsed: 'gpt-4-1106-preview',
    },
  ]);

  const handleFieldChange = (fieldId: string, value: any) => {
    setFields(fields.map(f =>
      f.fieldId === fieldId ? { ...f, value, source: 'provider_entry' } : f
    ));
  };

  const handleAcceptSuggestion = (suggestionId: string) => {
    const suggestion = suggestions.find(s => s.suggestionId === suggestionId);
    if (suggestion) {
      setFields(fields.map(f =>
        f.fieldId === suggestion.fieldId
          ? { ...f, value: suggestion.suggestedValue, source: 'ai_suggestion' }
          : f
      ));
      alert(`Accepted suggestion for ${suggestion.fieldName}`);
    }
  };

  const handleModifySuggestion = (suggestionId: string, modifiedValue: any) => {
    const suggestion = suggestions.find(s => s.suggestionId === suggestionId);
    if (suggestion) {
      setFields(fields.map(f =>
        f.fieldId === suggestion.fieldId
          ? { ...f, value: modifiedValue, source: 'provider_entry' }
          : f
      ));
      alert(`Modified suggestion for ${suggestion.fieldName}: ${modifiedValue}`);
    }
  };

  const handleRejectSuggestion = (suggestionId: string) => {
    const suggestion = suggestions.find(s => s.suggestionId === suggestionId);
    if (suggestion) {
      alert(`Rejected suggestion for ${suggestion.fieldName}`);
    }
  };

  const hasSuggestion = (fieldId: string) => {
    return suggestions.some(s => s.fieldId === fieldId);
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>PA AutoFill - FormCapture UI Demo</h1>
        <p className="subtitle">Prior Authorization Form with AI Suggestions</p>
      </header>

      <main className="app-main">
        <div className="content-grid">
          {/* Left side: PA Form */}
          <section className="form-section">
            <div className="section-header">
              <h2>Prior Authorization Form</h2>
              <span className="patient-info">Patient: John Doe (MRN: 12345)</span>
            </div>

            <div className="medication-info">
              <h3>Medication Request</h3>
              <p><strong>Medication:</strong> Ozempic (semaglutide) 1mg</p>
              <p><strong>Dosage:</strong> 1mg once weekly</p>
              <p><strong>Therapeutic Area:</strong> GLP-1 Agonist</p>
              <p><strong>Payer:</strong> UnitedHealthcare</p>
            </div>

            <div className="form-fields">
              {fields.map(field => (
                <FormField
                  key={field.fieldId}
                  field={field}
                  onChange={handleFieldChange}
                  disabled={false}
                  hasAISuggestion={hasSuggestion(field.fieldId)}
                />
              ))}
            </div>

            <div className="form-actions">
              <button className="btn btn-secondary">Save Draft</button>
              <button className="btn btn-primary">Submit PA Request</button>
            </div>
          </section>

          {/* Right side: AI Suggestions */}
          <section className="suggestions-section">
            <div className="section-header">
              <h2>AI Suggestions</h2>
              <span className="suggestions-count">{suggestions.length} suggestions</span>
            </div>

            <div className="suggestions-info">
              <p>🤖 AI has analyzed the patient's clinical data and suggests values for {suggestions.length} fields.</p>
              <p>Review each suggestion and accept, modify, or reject as needed.</p>
            </div>

            <div className="suggestions-list">
              {suggestions.map(suggestion => (
                <AISuggestionCard
                  key={suggestion.suggestionId}
                  suggestion={suggestion}
                  onAccept={handleAcceptSuggestion}
                  onModify={handleModifySuggestion}
                  onReject={handleRejectSuggestion}
                />
              ))}
            </div>
          </section>
        </div>
      </main>

      <footer className="app-footer">
        <p>PA AutoFill v1.0.0 | Backend Complete | Frontend Demo</p>
      </footer>
    </div>
  );
}

export default App;
