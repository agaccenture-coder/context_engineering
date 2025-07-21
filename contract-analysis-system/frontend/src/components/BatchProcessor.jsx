import React, { useState } from 'react';
import FileUpload from './FileUpload';
import ProgressTracker from './ProgressTracker';
import ResultsViewer from './ResultsViewer';

const BatchProcessor = () => {
  const [batchId, setBatchId] = useState(null);
  const [processingComplete, setProcessingComplete] = useState(false);
  const [error, setError] = useState(null);
  const [uploadedFiles, setUploadedFiles] = useState([]);

  const handleUploadSuccess = (response) => {
    setBatchId(response.batch_id);
    setUploadedFiles(response.document_ids || []);
    setError(null);
    setProcessingComplete(false);
  };

  const handleUploadError = (error) => {
    setError(error);
    setBatchId(null);
    setUploadedFiles([]);
  };

  const handleProcessingComplete = (status) => {
    setProcessingComplete(true);
    setError(null);
  };

  const handleProcessingError = (error) => {
    setError(error);
  };

  const resetBatch = () => {
    setBatchId(null);
    setProcessingComplete(false);
    setError(null);
    setUploadedFiles([]);
  };

  return (
    <div className="batch-processor">
      <div className="batch-header">
        <h2>Batch Processing</h2>
        <p>Upload multiple PDF contracts for simultaneous analysis</p>
      </div>

      {!batchId && (
        <div className="upload-section">
          <FileUpload
            mode="batch"
            onUploadSuccess={handleUploadSuccess}
            onUploadError={handleUploadError}
          />
          
          {error && (
            <div className="error">
              <p>Upload Error: {error}</p>
            </div>
          )}
        </div>
      )}

      {batchId && !processingComplete && (
        <div className="processing-section">
          <div className="processing-header">
            <h3>Processing Batch</h3>
            <p>Batch ID: {batchId}</p>
            <p>Files uploaded: {uploadedFiles.length}</p>
          </div>
          
          <ProgressTracker
            batchId={batchId}
            onComplete={handleProcessingComplete}
            onError={handleProcessingError}
          />
          
          {error && (
            <div className="error">
              <p>Processing Error: {error}</p>
              <button onClick={resetBatch}>Start New Batch</button>
            </div>
          )}
        </div>
      )}

      {processingComplete && (
        <div className="results-section">
          <div className="results-header">
            <h3>Batch Results</h3>
            <button onClick={resetBatch} className="new-batch-button">
              Process New Batch
            </button>
          </div>
          
          <ResultsViewer batchId={batchId} />
        </div>
      )}

      <div className="batch-info">
        <h3>Batch Processing Benefits</h3>
        <ul>
          <li>Process multiple contracts simultaneously</li>
          <li>Generate consolidated CSV reports</li>
          <li>Track processing progress for each document</li>
          <li>Efficient resource utilization</li>
          <li>Automatic retry for failed documents</li>
        </ul>
      </div>
    </div>
  );
};

export default BatchProcessor;