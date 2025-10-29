/**
 * FormField component.
 * Handles various input types with AI suggestion integration.
 */

import React from 'react';
import { FormField as FormFieldType } from '../../services/api-client';
import './FormField.css';

interface FormFieldProps {
  field: FormFieldType;
  onChange: (fieldId: string, value: any) => void;
  disabled?: boolean;
  hasAISuggestion?: boolean;
}

export const FormField: React.FC<FormFieldProps> = ({
  field,
  onChange,
  disabled = false,
  hasAISuggestion = false,
}) => {
  const handleChange = (value: any) => {
    onChange(field.fieldId, value);
  };

  const getSourceIndicator = () => {
    if (field.source === 'ai_suggestion') {
      return <span className="source-badge ai">AI</span>;
    } else if (field.source === 'provider_entry') {
      return <span className="source-badge provider">Provider</span>;
    } else if (field.source === 'prefilled') {
      return <span className="source-badge prefilled">Pre-filled</span>;
    }
    return null;
  };

  const renderInput = () => {
    switch (field.fieldType) {
      case 'text':
        return (
          <input
            type="text"
            className={`form-input ${field.source || ''}`}
            value={field.value || ''}
            onChange={(e) => handleChange(e.target.value)}
            disabled={disabled}
            placeholder={field.helpText}
          />
        );

      case 'textarea':
        return (
          <textarea
            className={`form-textarea ${field.source || ''}`}
            value={field.value || ''}
            onChange={(e) => handleChange(e.target.value)}
            disabled={disabled}
            placeholder={field.helpText}
            rows={4}
          />
        );

      case 'select':
        return (
          <select
            className={`form-select ${field.source || ''}`}
            value={field.value || ''}
            onChange={(e) => handleChange(e.target.value)}
            disabled={disabled}
          >
            <option value="">-- Select --</option>
            {field.options?.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        );

      case 'radio':
        return (
          <div className="radio-group">
            {field.options?.map((option) => (
              <label key={option} className="radio-label">
                <input
                  type="radio"
                  name={field.fieldId}
                  value={option}
                  checked={field.value === option}
                  onChange={(e) => handleChange(e.target.value)}
                  disabled={disabled}
                />
                <span>{option}</span>
              </label>
            ))}
          </div>
        );

      case 'checkbox':
        return (
          <div className="checkbox-group">
            {field.options?.map((option) => (
              <label key={option} className="checkbox-label">
                <input
                  type="checkbox"
                  value={option}
                  checked={Array.isArray(field.value) && field.value.includes(option)}
                  onChange={(e) => {
                    const currentValues = Array.isArray(field.value) ? field.value : [];
                    if (e.target.checked) {
                      handleChange([...currentValues, option]);
                    } else {
                      handleChange(currentValues.filter((v: string) => v !== option));
                    }
                  }}
                  disabled={disabled}
                />
                <span>{option}</span>
              </label>
            ))}
          </div>
        );

      case 'date':
        return (
          <input
            type="date"
            className={`form-input ${field.source || ''}`}
            value={field.value || ''}
            onChange={(e) => handleChange(e.target.value)}
            disabled={disabled}
          />
        );

      case 'number':
        return (
          <input
            type="number"
            className={`form-input ${field.source || ''}`}
            value={field.value || ''}
            onChange={(e) => handleChange(e.target.value)}
            disabled={disabled}
            placeholder={field.helpText}
          />
        );

      default:
        return <div>Unsupported field type: {field.fieldType}</div>;
    }
  };

  return (
    <div className={`form-field ${field.required ? 'required' : ''} ${hasAISuggestion ? 'has-suggestion' : ''}`}>
      <div className="field-header">
        <label className="field-label">
          {field.fieldName}
          {field.required && <span className="required-star">*</span>}
        </label>
        {getSourceIndicator()}
        {hasAISuggestion && (
          <span className="suggestion-indicator" title="AI suggestion available">
            ✨ AI
          </span>
        )}
      </div>

      {field.helpText && !['text', 'textarea', 'number'].includes(field.fieldType) && (
        <div className="field-help">{field.helpText}</div>
      )}

      <div className="field-input">{renderInput()}</div>

      {field.source === 'ai_suggestion' && (
        <div className="ai-source-note">
          This field was auto-filled by AI based on patient clinical data.
        </div>
      )}
    </div>
  );
};
