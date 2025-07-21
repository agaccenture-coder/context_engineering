import React, { useState, useEffect } from 'react';
import apiClient from '../api/client';

const ProgressTracker = ({ documentId, batchId, onComplete, onError }) => {
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!documentId && !batchId) return;

    const pollStatus = async () => {
      try {
        let response;
        
        if (documentId) {
          response = await apiClient.getProcessingStatus(documentId);
        } else if (batchId) {
          response = await apiClient.getBatchStatus(batchId);
        }

        setStatus(response);
        setLoading(false);

        // Check if processing is complete
        if (documentId && response.status === 'completed') {
          onComplete(response);
          return;
        } else if (batchId && response.is_complete) {
          onComplete(response);
          return;
        } else if (documentId && response.status === 'failed') {
          onError(response.error || 'Processing failed');
          return;
        }

        // Continue polling if not complete
        setTimeout(pollStatus, 2000);
      } catch (err) {
        setError(err.message);
        setLoading(false);
        onError(err.message);
      }
    };

    pollStatus();
  }, [documentId, batchId, onComplete, onError]);

  if (loading) {
    return (
      <div className="progress-tracker">
        <div className="loading"></div>
        <p>Initializing...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="progress-tracker">
        <div className="error">
          <p>Error: {error}</p>
        </div>
      </div>
    );
  }

  const renderSingleDocumentProgress = () => {
    const progress = status.progress || 0;
    const progressPercentage = Math.round(progress * 100);

    return (
      <div className="progress-tracker">
        <h3>Processing Document</h3>
        <div className="progress-info">
          <p><strong>Document ID:</strong> {status.document_id}</p>
          <p><strong>Status:</strong> {status.status}</p>
          <p><strong>Progress:</strong> {progressPercentage}%</p>
          {status.message && <p><strong>Message:</strong> {status.message}</p>}
        </div>
        
        <div className="progress-bar">
          <div 
            className="progress-fill"
            style={{ width: `${progressPercentage}%` }}
          ></div>
        </div>
        
        <div className="progress-stages">
          <div className={`stage ${progress >= 0.1 ? 'completed' : ''}`}>
            PDF Processing
          </div>
          <div className={`stage ${progress >= 0.3 ? 'completed' : ''}`}>
            Document Chunking
          </div>
          <div className={`stage ${progress >= 0.5 ? 'completed' : ''}`}>
            Search Indexing
          </div>
          <div className={`stage ${progress >= 0.7 ? 'completed' : ''}`}>
            Data Extraction
          </div>
          <div className={`stage ${progress >= 1.0 ? 'completed' : ''}`}>
            Complete
          </div>
        </div>
      </div>
    );
  };

  const renderBatchProgress = () => {
    const totalDocs = status.total_documents || 0;
    const processedDocs = status.processed_documents || 0;
    const failedDocs = status.failed_documents || 0;
    const successRate = status.success_rate || 0;

    return (
      <div className="progress-tracker">
        <h3>Batch Processing</h3>
        <div className="batch-info">
          <p><strong>Batch ID:</strong> {status.batch_id}</p>
          <p><strong>Total Documents:</strong> {totalDocs}</p>
          <p><strong>Processed:</strong> {processedDocs}</p>
          <p><strong>Failed:</strong> {failedDocs}</p>
          <p><strong>Success Rate:</strong> {Math.round(successRate * 100)}%</p>
        </div>
        
        <div className="progress-bar">
          <div 
            className="progress-fill"
            style={{ width: `${(processedDocs + failedDocs) / totalDocs * 100}%` }}
          ></div>
        </div>
        
        <div className="batch-breakdown">
          <div className="breakdown-item">
            <div className="breakdown-bar">
              <div 
                className="breakdown-fill success"
                style={{ width: `${processedDocs / totalDocs * 100}%` }}
              ></div>
            </div>
            <span>Successful: {processedDocs}</span>
          </div>
          <div className="breakdown-item">
            <div className="breakdown-bar">
              <div 
                className="breakdown-fill error"
                style={{ width: `${failedDocs / totalDocs * 100}%` }}
              ></div>
            </div>
            <span>Failed: {failedDocs}</span>
          </div>
        </div>
      </div>
    );
  };

  return documentId ? renderSingleDocumentProgress() : renderBatchProgress();
};

export default ProgressTracker;