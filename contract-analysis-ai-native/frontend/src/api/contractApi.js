/**
 * Contract analysis API methods
 */

import api from './api.js';
import { API_ENDPOINTS } from '../config.js';

/**
 * Health check
 */
export const healthCheck = async () => {
  const response = await api.get(API_ENDPOINTS.HEALTH);
  return response.data;
};

/**
 * Upload a single contract document
 * @param {File} file - The PDF file to upload
 * @returns {Promise} Upload response with document ID
 */
export const uploadDocument = async (file) => {
  const formData = new FormData();
  formData.append('file', file);
  
  const response = await api.post(API_ENDPOINTS.UPLOAD, formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  
  return response.data;
};

/**
 * Upload multiple contract documents
 * @param {File[]} files - Array of PDF files to upload
 * @returns {Promise} Batch upload response with batch ID
 */
export const uploadDocumentsBatch = async (files) => {
  const formData = new FormData();
  files.forEach(file => {
    formData.append('files', file);
  });
  
  const response = await api.post(API_ENDPOINTS.BATCH_UPLOAD, formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  
  return response.data;
};

/**
 * Get processing status for a document
 * @param {string} documentId - Document identifier
 * @returns {Promise} Processing status
 */
export const getDocumentStatus = async (documentId) => {
  const response = await api.get(`${API_ENDPOINTS.STATUS}/${documentId}`);
  return response.data;
};

/**
 * Get processing status for a batch
 * @param {string} batchId - Batch identifier
 * @returns {Promise} Batch processing status
 */
export const getBatchStatus = async (batchId) => {
  const response = await api.get(`${API_ENDPOINTS.BATCH_STATUS}/${batchId}`);
  return response.data;
};

/**
 * Get analysis results for a document
 * @param {string} documentId - Document identifier
 * @returns {Promise} Analysis results
 */
export const getDocumentResults = async (documentId) => {
  const response = await api.get(`${API_ENDPOINTS.RESULTS}/${documentId}`);
  return response.data;
};

/**
 * List processed documents
 * @param {Object} params - Query parameters
 * @param {string} params.status - Filter by status
 * @param {number} params.limit - Maximum results
 * @param {number} params.offset - Results offset
 * @returns {Promise} List of documents
 */
export const listDocuments = async (params = {}) => {
  const response = await api.get(API_ENDPOINTS.DOCUMENTS, { params });
  return response.data;
};

/**
 * Search through processed documents
 * @param {Object} searchQuery - Search parameters
 * @param {string} searchQuery.query - Search query string
 * @param {string} searchQuery.document_id - Optional document ID filter
 * @param {number} searchQuery.top_k - Number of results
 * @returns {Promise} Search results
 */
export const searchDocuments = async (searchQuery) => {
  const response = await api.post(API_ENDPOINTS.SEARCH, searchQuery);
  return response.data;
};

/**
 * Export contract analysis results
 * @param {Object} exportRequest - Export parameters
 * @param {string[]} exportRequest.document_ids - Document IDs to export
 * @param {string} exportRequest.format - Export format (csv/json)
 * @param {string[]} exportRequest.fields - Optional specific fields
 * @param {boolean} exportRequest.include_confidence - Include confidence scores
 * @param {boolean} exportRequest.include_sources - Include source citations
 * @returns {Promise} Export response or file download
 */
export const exportResults = async (exportRequest) => {
  if (exportRequest.format === 'csv') {
    // For CSV, we need to handle file download
    const response = await api.post(API_ENDPOINTS.EXPORT, exportRequest, {
      responseType: 'blob',
    });
    
    // Create download link
    const blob = new Blob([response.data], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `contract_analysis_export_${new Date().toISOString().slice(0, 10)}.csv`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.URL.revokeObjectURL(url);
    
    return { success: true, message: 'CSV export downloaded' };
  } else {
    // For JSON, return the data
    const response = await api.post(API_ENDPOINTS.EXPORT, exportRequest);
    return response.data;
  }
};

/**
 * Delete a document
 * @param {string} documentId - Document identifier
 * @returns {Promise} Deletion confirmation
 */
export const deleteDocument = async (documentId) => {
  const response = await api.delete(`${API_ENDPOINTS.DELETE}/${documentId}`);
  return response.data;
};

/**
 * Poll document status until completion or failure
 * @param {string} documentId - Document identifier
 * @param {function} onUpdate - Callback for status updates
 * @param {number} pollInterval - Polling interval in milliseconds
 * @returns {Promise} Final status
 */
export const pollDocumentStatus = async (documentId, onUpdate, pollInterval = 2000) => {
  return new Promise((resolve, reject) => {
    const poll = async () => {
      try {
        const status = await getDocumentStatus(documentId);
        
        if (onUpdate) {
          onUpdate(status);
        }
        
        if (status.status === 'completed' || status.status === 'failed') {
          resolve(status);
        } else {
          setTimeout(poll, pollInterval);
        }
      } catch (error) {
        reject(error);
      }
    };
    
    poll();
  });
};

/**
 * Poll batch status until completion
 * @param {string} batchId - Batch identifier
 * @param {function} onUpdate - Callback for status updates
 * @param {number} pollInterval - Polling interval in milliseconds
 * @returns {Promise} Final status
 */
export const pollBatchStatus = async (batchId, onUpdate, pollInterval = 3000) => {
  return new Promise((resolve, reject) => {
    const poll = async () => {
      try {
        const status = await getBatchStatus(batchId);
        
        if (onUpdate) {
          onUpdate(status);
        }
        
        // Check if batch is complete (all documents processed)
        const isComplete = status.completed_documents + status.failed_documents >= status.total_documents;
        
        if (isComplete) {
          resolve(status);
        } else {
          setTimeout(poll, pollInterval);
        }
      } catch (error) {
        reject(error);
      }
    };
    
    poll();
  });
};

/**
 * Validate file before upload
 * @param {File} file - File to validate
 * @returns {Object} Validation result
 */
export const validateFile = (file) => {
  const maxSize = 500 * 1024 * 1024; // 500MB
  const allowedTypes = ['application/pdf'];
  
  if (!file) {
    return { isValid: false, error: 'No file provided' };
  }
  
  if (!allowedTypes.includes(file.type)) {
    return { isValid: false, error: 'Only PDF files are allowed' };
  }
  
  if (file.size > maxSize) {
    return { 
      isValid: false, 
      error: `File too large. Maximum size is 500MB, got ${(file.size / 1024 / 1024).toFixed(1)}MB` 
    };
  }
  
  if (file.size === 0) {
    return { isValid: false, error: 'File is empty' };
  }
  
  return { isValid: true };
};

/**
 * Validate multiple files for batch upload
 * @param {File[]} files - Files to validate
 * @returns {Object} Validation result with details for each file
 */
export const validateBatchFiles = (files) => {
  if (!files || files.length === 0) {
    return { isValid: false, error: 'No files provided' };
  }
  
  if (files.length > 50) {
    return { isValid: false, error: 'Too many files. Maximum is 50 files per batch' };
  }
  
  const results = files.map((file, index) => ({
    index,
    filename: file.name,
    ...validateFile(file)
  }));
  
  const validFiles = results.filter(r => r.isValid);
  const invalidFiles = results.filter(r => !r.isValid);
  
  return {
    isValid: validFiles.length > 0,
    validFiles: validFiles.length,
    totalFiles: files.length,
    results,
    invalidFiles
  };
};

// Default export with all methods
export default {
  healthCheck,
  uploadDocument,
  uploadDocumentsBatch,
  getDocumentStatus,
  getBatchStatus,
  getDocumentResults,
  listDocuments,
  searchDocuments,
  exportResults,
  deleteDocument,
  pollDocumentStatus,
  pollBatchStatus,
  validateFile,
  validateBatchFiles,
};