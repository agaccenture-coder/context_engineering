/**
 * API client for contract analysis system
 */

const API_BASE_URL = 'http://localhost:5000/api';

class ApiClient {
  constructor() {
    this.baseURL = API_BASE_URL;
  }

  /**
   * Make HTTP request with error handling
   */
  async makeRequest(endpoint, options = {}) {
    const url = `${this.baseURL}${endpoint}`;
    
    try {
      const response = await fetch(url, {
        ...options,
        headers: {
          ...options.headers,
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => null);
        throw new Error(errorData?.error || `HTTP ${response.status}: ${response.statusText}`);
      }

      // Handle different response types
      const contentType = response.headers.get('content-type');
      
      if (contentType && contentType.includes('application/json')) {
        return await response.json();
      } else if (contentType && contentType.includes('text/csv')) {
        return await response.blob();
      } else {
        return await response.text();
      }
    } catch (error) {
      console.error(`API Error for ${endpoint}:`, error);
      throw error;
    }
  }

  /**
   * Health check
   */
  async healthCheck() {
    return this.makeRequest('/health');
  }

  /**
   * Upload single document
   */
  async uploadDocument(file, mode = 'single') {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('mode', mode);

    return this.makeRequest('/upload', {
      method: 'POST',
      body: formData,
    });
  }

  /**
   * Upload multiple documents for batch processing
   */
  async uploadBatch(files) {
    const formData = new FormData();
    files.forEach(file => {
      formData.append('files', file);
    });

    return this.makeRequest('/batch', {
      method: 'POST',
      body: formData,
    });
  }

  /**
   * Get processing status for a document
   */
  async getProcessingStatus(documentId) {
    return this.makeRequest(`/status/${documentId}`);
  }

  /**
   * Get analysis results for a document
   */
  async getAnalysisResults(documentId) {
    return this.makeRequest(`/results/${documentId}`);
  }

  /**
   * Get batch processing status
   */
  async getBatchStatus(batchId) {
    return this.makeRequest(`/batch/status/${batchId}`);
  }

  /**
   * Get batch processing results
   */
  async getBatchResults(batchId) {
    return this.makeRequest(`/batch/results/${batchId}`);
  }

  /**
   * Search documents
   */
  async searchDocuments(query, options = {}) {
    const params = new URLSearchParams({
      q: query,
      ...options,
    });

    return this.makeRequest(`/search?${params}`);
  }

  /**
   * List all documents
   */
  async listDocuments(page = 1, pageSize = 10) {
    const params = new URLSearchParams({
      page: page.toString(),
      page_size: pageSize.toString(),
    });

    return this.makeRequest(`/documents?${params}`);
  }

  /**
   * Delete a document
   */
  async deleteDocument(documentId) {
    return this.makeRequest(`/documents/${documentId}`, {
      method: 'DELETE',
    });
  }

  /**
   * Export analysis results
   */
  async exportResults(documentId, format = 'csv') {
    const params = new URLSearchParams({ format });
    return this.makeRequest(`/export/${documentId}?${params}`);
  }

  /**
   * Download exported results
   */
  async downloadResults(documentId, format = 'csv') {
    const url = `${this.baseURL}/export/${documentId}?format=${format}`;
    
    try {
      const response = await fetch(url);
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      
      const blob = await response.blob();
      const downloadUrl = window.URL.createObjectURL(blob);
      
      const link = document.createElement('a');
      link.href = downloadUrl;
      link.download = `${documentId}_results.${format}`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      
      window.URL.revokeObjectURL(downloadUrl);
    } catch (error) {
      console.error('Download error:', error);
      throw error;
    }
  }
}

// Create and export singleton instance
const apiClient = new ApiClient();

export default apiClient;

// Export individual methods for convenience
export const {
  healthCheck,
  uploadDocument,
  uploadBatch,
  getProcessingStatus,
  getAnalysisResults,
  getBatchStatus,
  getBatchResults,
  searchDocuments,
  listDocuments,
  deleteDocument,
  exportResults,
  downloadResults,
} = apiClient;