/**
 * Frontend configuration settings
 */

// API base URL - defaults to backend running on localhost:5000
export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000';

// Application settings
export const APP_CONFIG = {
  // File upload settings
  MAX_FILE_SIZE_MB: 500,
  ACCEPTED_FILE_TYPES: ['application/pdf'],
  MAX_BATCH_SIZE: 50,
  
  // UI settings
  POLLING_INTERVAL_MS: 5000, // Status polling interval (reduced from 2000ms)
  NOTIFICATION_TIMEOUT_MS: 5000,
  
  // Table settings
  DEFAULT_PAGE_SIZE: 25,
  MAX_PAGE_SIZE: 100,
  
  // Export settings
  EXPORT_FORMATS: ['csv', 'json'],
  
  // Theme colors
  PRIMARY_COLOR: '#1976d2',
  SECONDARY_COLOR: '#dc004e',
  SUCCESS_COLOR: '#2e7d32',
  WARNING_COLOR: '#ed6c02',
  ERROR_COLOR: '#d32f2f',
};

// API endpoints
export const API_ENDPOINTS = {
  HEALTH: '/api/health',
  UPLOAD: '/api/upload',
  BATCH_UPLOAD: '/api/batch-upload',
  STATUS: '/api/status',
  BATCH_STATUS: '/api/batch-status',
  RESULTS: '/api/results',
  DOCUMENTS: '/api/documents',
  SEARCH: '/api/search',
  EXPORT: '/api/export',
  DELETE: '/api/documents',
};

// Processing status values
export const PROCESSING_STATUS = {
  PENDING: 'pending',
  PROCESSING: 'processing',
  COMPLETED: 'completed',
  FAILED: 'failed',
};

// Contract field labels for display
export const FIELD_LABELS = {
  client_name: 'Client Name',
  contract_name: 'Contract Name',
  contract_id: 'Contract ID',
  contract_owner: 'Contract Owner',
  contract_value: 'Contract Value',
  start_date: 'Start Date',
  end_date: 'End Date',
  first_cola_date: 'First COLA Date',
  subsequent_cola_dates: 'Subsequent COLA Dates',
  has_cola: 'Has COLA',
  cola_index: 'COLA Index',
  full_cola_text: 'COLA Clause Text',
  cola_percentages: 'COLA Percentages',
  yearly_values: 'Yearly Values',
};

// Available export fields
export const EXPORT_FIELDS = Object.keys(FIELD_LABELS);

export default {
  API_BASE_URL,
  APP_CONFIG,
  API_ENDPOINTS,
  PROCESSING_STATUS,
  FIELD_LABELS,
  EXPORT_FIELDS,
};