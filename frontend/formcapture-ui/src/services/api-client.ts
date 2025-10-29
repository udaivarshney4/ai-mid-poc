/**
 * API client for Agent Orchestrator service.
 * Handles PA requests and AI suggestions.
 */

import axios, { AxiosInstance, AxiosError } from 'axios';

const AGENT_ORCHESTRATOR_URL = import.meta.env.VITE_AGENT_ORCHESTRATOR_URL || 'http://localhost:8002/v1';

export interface PatientInfo {
  patientId: string;
  firstName: string;
  lastName: string;
  dateOfBirth: string;
  gender?: string;
  phone?: string;
  address?: string;
}

export interface ProviderInfo {
  providerId: string;
  npi: string;
  firstName: string;
  lastName: string;
  specialty?: string;
  phone?: string;
  fax?: string;
}

export interface MedicationInfo {
  medicationName: string;
  ndc?: string;
  dosage?: string;
  frequency?: string;
  duration?: string;
  therapeuticArea: 'glp1' | 'cgrp';
}

export interface FormField {
  fieldId: string;
  fieldName: string;
  fieldType: 'text' | 'textarea' | 'select' | 'radio' | 'checkbox' | 'date' | 'number';
  required: boolean;
  value?: any;
  source?: 'ai_suggestion' | 'provider_entry' | 'prefilled';
  options?: string[];
  helpText?: string;
  aiSuggestionId?: string;
}

export interface FormData {
  formTemplateId: string;
  formVersion: string;
  fields: FormField[];
  completionPercentage: number;
}

export interface PARequest {
  requestId: string;
  patient: PatientInfo;
  provider: ProviderInfo;
  medication: MedicationInfo;
  payerId: string;
  payerName: string;
  clinicalSummary?: any;
  formData: FormData;
  status: string;
  createdAt: string;
  updatedAt: string;
  createdBy: string;
  lastModifiedBy: string;
  isDraft: boolean;
  draftExpiresAt?: string;
  correlationId: string;
}

export interface AISuggestion {
  suggestionId: string;
  paRequestId: string;
  fieldId: string;
  fieldName: string;
  suggestedValue: any;
  confidence: number;
  confidenceLevel: 'high' | 'medium' | 'low';
  reasoning?: string;
  sourceData?: any;
  dataReferences?: string[];
  providerAction: 'pending' | 'accepted' | 'modified' | 'rejected';
  providerModifiedValue?: any;
  providerFeedback?: string;
  actionTimestamp?: string;
  createdAt: string;
  modelUsed: string;
  temperature: number;
  correlationId: string;
}

export interface CreatePARequestPayload {
  patient: PatientInfo;
  provider: ProviderInfo;
  medication: MedicationInfo;
  payerId: string;
  payerName: string;
  formData: FormData;
  createdBy: string;
  correlationId?: string;
}

export interface UpdatePARequestPayload {
  formData?: FormData;
  status?: string;
  updatedBy: string;
}

export interface GenerateSuggestionsPayload {
  fieldIds?: string[];
}

export interface ProvideFeedbackPayload {
  action: 'accepted' | 'modified' | 'rejected';
  modifiedValue?: any;
  feedback?: string;
  providerId: string;
}

class APIClient {
  private client: AxiosInstance;

  constructor(baseURL: string) {
    this.client = axios.create({
      baseURL,
      headers: {
        'Content-Type': 'application/json',
      },
      timeout: 30000,
    });

    // Add request interceptor for correlation ID
    this.client.interceptors.request.use((config) => {
      const correlationId = crypto.randomUUID();
      config.headers['X-Correlation-ID'] = correlationId;
      return config;
    });

    // Add response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError) => {
        console.error('API Error:', error.response?.data || error.message);
        throw error;
      }
    );
  }

  // PA Request endpoints
  async createPARequest(payload: CreatePARequestPayload): Promise<PARequest> {
    const response = await this.client.post('/pa-requests', payload);
    return response.data.request;
  }

  async getPARequest(requestId: string): Promise<PARequest> {
    const response = await this.client.get(`/pa-requests/${requestId}`);
    return response.data.request;
  }

  async updatePARequest(requestId: string, payload: UpdatePARequestPayload): Promise<PARequest> {
    const response = await this.client.patch(`/pa-requests/${requestId}`, payload);
    return response.data.request;
  }

  // Suggestion endpoints
  async generateSuggestions(
    requestId: string,
    payload: GenerateSuggestionsPayload = {}
  ): Promise<{ suggestions: AISuggestion[]; summary: any }> {
    const response = await this.client.post(`/pa-requests/${requestId}/suggestions`, payload);
    return {
      suggestions: response.data.suggestions,
      summary: response.data.summary,
    };
  }

  async getSuggestions(requestId: string): Promise<{ suggestions: AISuggestion[]; summary: any }> {
    const response = await this.client.get(`/pa-requests/${requestId}/suggestions`);
    return {
      suggestions: response.data.suggestions,
      summary: response.data.summary,
    };
  }

  async provideFeedback(
    requestId: string,
    suggestionId: string,
    payload: ProvideFeedbackPayload
  ): Promise<AISuggestion> {
    const response = await this.client.post(
      `/pa-requests/${requestId}/suggestions/${suggestionId}/feedback`,
      payload
    );
    return response.data.suggestion;
  }

  // Health check
  async healthCheck(): Promise<boolean> {
    try {
      await this.client.get('/health');
      return true;
    } catch {
      return false;
    }
  }
}

export const apiClient = new APIClient(AGENT_ORCHESTRATOR_URL);
