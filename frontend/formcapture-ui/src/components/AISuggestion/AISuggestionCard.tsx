/**
 * AISuggestionCard component.
 * Displays AI suggestion with confidence indicator and provider actions.
 */

import React, { useState } from 'react';
import { AISuggestion } from '../../services/api-client';
import './AISuggestionCard.css';

interface AISuggestionCardProps {
  suggestion: AISuggestion;
  onAccept: (suggestionId: string) => void;
  onModify: (suggestionId: string, modifiedValue: any, feedback?: string) => void;
  onReject: (suggestionId: string, feedback?: string) => void;
  disabled?: boolean;
}

export const AISuggestionCard: React.FC<AISuggestionCardProps> = ({
  suggestion,
  onAccept,
  onModify,
  onReject,
  disabled = false,
}) => {
  const [isModifying, setIsModifying] = useState(false);
  const [modifiedValue, setModifiedValue] = useState(suggestion.suggestedValue);
  const [feedback, setFeedback] = useState('');
  const [showReasoning, setShowReasoning] = useState(false);

  const getConfidenceColor = (level: string) => {
    switch (level) {
      case 'high':
        return '#10b981'; // green
      case 'medium':
        return '#f59e0b'; // amber
      case 'low':
        return '#ef4444'; // red
      default:
        return '#6b7280'; // gray
    }
  };

  const getConfidenceLabel = (level: string) => {
    return level.charAt(0).toUpperCase() + level.slice(1);
  };

  const handleAccept = () => {
    onAccept(suggestion.suggestionId);
  };

  const handleModifyClick = () => {
    setIsModifying(true);
  };

  const handleModifySubmit = () => {
    onModify(suggestion.suggestionId, modifiedValue, feedback);
    setIsModifying(false);
  };

  const handleModifyCancel = () => {
    setModifiedValue(suggestion.suggestedValue);
    setFeedback('');
    setIsModifying(false);
  };

  const handleReject = () => {
    const feedbackText = prompt('Optional: Provide feedback on why you rejected this suggestion');
    onReject(suggestion.suggestionId, feedbackText || undefined);
  };

  const isPending = suggestion.providerAction === 'pending';
  const isAccepted = suggestion.providerAction === 'accepted';
  const isModified = suggestion.providerAction === 'modified';
  const isRejected = suggestion.providerAction === 'rejected';

  return (
    <div className={`ai-suggestion-card ${suggestion.providerAction}`}>
      {/* Header with confidence */}
      <div className="suggestion-header">
        <div className="suggestion-title">
          <span className="ai-badge">AI</span>
          <span className="field-name">{suggestion.fieldName}</span>
        </div>
        <div
          className="confidence-badge"
          style={{ backgroundColor: getConfidenceColor(suggestion.confidenceLevel) }}
        >
          {getConfidenceLabel(suggestion.confidenceLevel)} confidence
          <span className="confidence-score">({(suggestion.confidence * 100).toFixed(0)}%)</span>
        </div>
      </div>

      {/* Suggested value */}
      <div className="suggestion-value">
        {isModifying ? (
          <input
            type="text"
            className="modify-input"
            value={modifiedValue}
            onChange={(e) => setModifiedValue(e.target.value)}
            disabled={disabled}
          />
        ) : (
          <>
            <strong>Suggested value:</strong>{' '}
            <span className="value-text">
              {isModified ? suggestion.providerModifiedValue : suggestion.suggestedValue}
            </span>
          </>
        )}
      </div>

      {/* Reasoning (collapsible) */}
      {suggestion.reasoning && (
        <div className="suggestion-reasoning">
          <button
            className="reasoning-toggle"
            onClick={() => setShowReasoning(!showReasoning)}
          >
            {showReasoning ? '▼' : '▶'} AI Reasoning
          </button>
          {showReasoning && (
            <div className="reasoning-content">
              {suggestion.reasoning}
            </div>
          )}
        </div>
      )}

      {/* Status indicator */}
      {!isPending && (
        <div className={`status-indicator ${suggestion.providerAction}`}>
          {isAccepted && '✓ Accepted'}
          {isModified && '✎ Modified'}
          {isRejected && '✗ Rejected'}
          {(isModified || isRejected) && suggestion.providerFeedback && (
            <div className="provider-feedback">
              Feedback: {suggestion.providerFeedback}
            </div>
          )}
        </div>
      )}

      {/* Actions */}
      {isPending && !isModifying && (
        <div className="suggestion-actions">
          <button
            className="btn btn-accept"
            onClick={handleAccept}
            disabled={disabled}
          >
            ✓ Accept
          </button>
          <button
            className="btn btn-modify"
            onClick={handleModifyClick}
            disabled={disabled}
          >
            ✎ Modify
          </button>
          <button
            className="btn btn-reject"
            onClick={handleReject}
            disabled={disabled}
          >
            ✗ Reject
          </button>
        </div>
      )}

      {/* Modify mode actions */}
      {isModifying && (
        <div className="modify-actions">
          <input
            type="text"
            className="feedback-input"
            placeholder="Optional: Explain your modification"
            value={feedback}
            onChange={(e) => setFeedback(e.target.value)}
            disabled={disabled}
          />
          <div className="modify-buttons">
            <button
              className="btn btn-save"
              onClick={handleModifySubmit}
              disabled={disabled}
            >
              Save
            </button>
            <button
              className="btn btn-cancel"
              onClick={handleModifyCancel}
              disabled={disabled}
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* Metadata */}
      <div className="suggestion-metadata">
        <span className="model-info">Model: {suggestion.modelUsed}</span>
        <span className="timestamp">
          Created: {new Date(suggestion.createdAt).toLocaleString()}
        </span>
      </div>
    </div>
  );
};
