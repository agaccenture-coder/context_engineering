/**
 * Frontend utility helper functions
 */

/**
 * Format a date string for display
 * @param {string} dateStr - ISO date string
 * @returns {string} Formatted date
 */
export const formatDate = (dateStr) => {
  if (!dateStr) return '-';
  
  try {
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  } catch {
    return dateStr;
  }
};

/**
 * Format currency for display
 * @param {number} value - Numeric value
 * @returns {string} Formatted currency
 */
export const formatCurrency = (value) => {
  if (value === null || value === undefined) return '-';
  
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value);
};

/**
 * Format file size for display
 * @param {number} bytes - File size in bytes
 * @returns {string} Formatted file size
 */
export const formatFileSize = (bytes) => {
  if (bytes === 0) return '0 Bytes';
  
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
};

/**
 * Get confidence level from score
 * @param {number} score - Confidence score (0-1)
 * @returns {object} Level info with label and color
 */
export const getConfidenceLevel = (score) => {
  if (score >= 0.8) {
    return { label: 'High', color: 'success' };
  } else if (score >= 0.6) {
    return { label: 'Medium', color: 'warning' };
  } else {
    return { label: 'Low', color: 'error' };
  }
};

/**
 * Truncate text with ellipsis
 * @param {string} text - Text to truncate
 * @param {number} maxLength - Maximum length
 * @returns {string} Truncated text
 */
export const truncateText = (text, maxLength = 50) => {
  if (!text || text.length <= maxLength) return text;
  return text.substring(0, maxLength) + '...';
};

/**
 * Generate unique ID
 * @returns {string} Unique identifier
 */
export const generateId = () => {
  return `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
};

/**
 * Debounce function
 * @param {function} func - Function to debounce
 * @param {number} wait - Debounce delay in ms
 * @returns {function} Debounced function
 */
export const debounce = (func, wait) => {
  let timeout;
  
  return function executedFunction(...args) {
    const later = () => {
      clearTimeout(timeout);
      func(...args);
    };
    
    clearTimeout(timeout);
    timeout = setTimeout(later, wait);
  };
};

/**
 * Parse COLA percentages for display
 * @param {object} colaPercentages - Year to percentage mapping
 * @returns {string} Formatted string
 */
export const formatColaPercentages = (colaPercentages) => {
  if (!colaPercentages || Object.keys(colaPercentages).length === 0) {
    return 'N/A';
  }
  
  return Object.entries(colaPercentages)
    .map(([year, percentage]) => `${year}: ${percentage}%`)
    .join(', ');
};

/**
 * Check if a file is a PDF
 * @param {File} file - File object
 * @returns {boolean} True if PDF
 */
export const isPdfFile = (file) => {
  return file && (
    file.type === 'application/pdf' || 
    file.name.toLowerCase().endsWith('.pdf')
  );
};

/**
 * Sort documents by status priority
 * @param {Array} documents - Array of documents
 * @returns {Array} Sorted documents
 */
export const sortDocumentsByStatus = (documents) => {
  const statusPriority = {
    'processing': 1,
    'pending': 2,
    'completed': 3,
    'failed': 4,
  };
  
  return [...documents].sort((a, b) => {
    const priorityA = statusPriority[a.status] || 999;
    const priorityB = statusPriority[b.status] || 999;
    return priorityA - priorityB;
  });
};

/**
 * Calculate batch processing stats
 * @param {Array} documents - Array of documents
 * @returns {object} Statistics object
 */
export const calculateBatchStats = (documents) => {
  const stats = {
    total: documents.length,
    pending: 0,
    processing: 0,
    completed: 0,
    failed: 0,
    successRate: 0,
  };
  
  documents.forEach(doc => {
    if (doc.status in stats) {
      stats[doc.status]++;
    }
  });
  
  if (stats.completed + stats.failed > 0) {
    stats.successRate = Math.round(
      (stats.completed / (stats.completed + stats.failed)) * 100
    );
  }
  
  return stats;
};

/**
 * Export utility functions
 */
export default {
  formatDate,
  formatCurrency,
  formatFileSize,
  getConfidenceLevel,
  truncateText,
  generateId,
  debounce,
  formatColaPercentages,
  isPdfFile,
  sortDocumentsByStatus,
  calculateBatchStats,
};