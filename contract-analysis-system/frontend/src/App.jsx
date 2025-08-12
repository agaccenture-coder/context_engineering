import React, { useState, useEffect } from 'react';
import './App.css';
import FileUpload from './components/FileUpload';
import BatchProcessor from './components/BatchProcessor';
import ProgressTracker from './components/ProgressTracker';
import ResultsViewer from './components/ResultsViewer';
import apiClient from './api/client';

function App() {
  const [activeTab, setActiveTab] = useState('single');
  const [documentId, setDocumentId] = useState(null);
  const [processingComplete, setProcessingComplete] = useState(false);
  const [error, setError] = useState(null);
  const [systemStatus, setSystemStatus] = useState(null);

  useEffect(() => {
    // Check system health on startup
    const checkHealth = async () => {
      try {
        const health = await apiClient.healthCheck();
        setSystemStatus(health);
      } catch (err) {
        setSystemStatus({ status: 'unhealthy', error: err.message });
      }
    };

    checkHealth();
  }, []);

  const handleUploadSuccess = (response) => {
    setDocumentId(response.document_id);
    setError(null);
    setProcessingComplete(false);
  };

  const handleUploadError = (error) => {
    setError(error);
    setDocumentId(null);
  };

  const handleProcessingComplete = (status) => {
    setProcessingComplete(true);
    setError(null);
  };

  const handleProcessingError = (error) => {
    setError(error);
  };

  const resetDocument = () => {
    setDocumentId(null);
    setProcessingComplete(false);
    setError(null);
  };

  const renderSystemStatus = () => {
    if (!systemStatus) return null;

    return (
      <div className={`system-status ${systemStatus.status}`}>
        <div className="status-indicator">
          <span className={`status-dot ${systemStatus.status}`}></span>
          <span>System {systemStatus.status}</span>
        </div>
        {systemStatus.error && (
          <div className="status-error">
            Connection Error: {systemStatus.error}
          </div>
        )}
      </div>
    );
  };

  const renderSingleDocumentMode = () => {
    return (
      <div className="single-document-mode">
        {!documentId && (
          <div className="upload-section">
            <FileUpload
              mode="single"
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

        {documentId && !processingComplete && (
          <div className="processing-section">
            <div className="processing-header">
              <h3>Processing Document</h3>
              <p>Document ID: {documentId}</p>
            </div>
            
            <ProgressTracker
              documentId={documentId}
              onComplete={handleProcessingComplete}
              onError={handleProcessingError}
            />
            
            {error && (
              <div className="error">
                <p>Processing Error: {error}</p>
                <button onClick={resetDocument}>Upload New Document</button>
              </div>
            )}
          </div>
        )}

        {processingComplete && (
          <div className="results-section">
            <div className="results-header">
              <h3>Analysis Complete</h3>
              <button onClick={resetDocument} className="new-document-button">
                Analyze New Document
              </button>
            </div>
            
            <ResultsViewer documentId={documentId} />
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="App">
      <header className="app-header">
        <h1>Contract Analysis System</h1>
        <p>RAG-Powered Legal Document Analysis</p>
        {renderSystemStatus()}
      </header>

      <main className="app-main">
        <div className="container">
          <div className="mode-selector">
            <div className="tabs">
              <button
                className={`tab ${activeTab === 'single' ? 'active' : ''}`}
                onClick={() => setActiveTab('single')}
              >
                Single Document
              </button>
              <button
                className={`tab ${activeTab === 'batch' ? 'active' : ''}`}
                onClick={() => setActiveTab('batch')}
              >
                Batch Processing
              </button>
            </div>
          </div>

          <div className="tab-content">
            {activeTab === 'single' ? renderSingleDocumentMode() : <BatchProcessor />}
          </div>

          <div className="features-section">
            <h2>System Features</h2>
            <div className="features-grid">
              <div className="feature-card">
                <h3>🔍 RAG-Powered Analysis</h3>
                <p>Semantic document chunking with Azure Search integration for intelligent contract analysis</p>
              </div>
              <div className="feature-card">
                <h3>📊 Comprehensive Extraction</h3>
                <p>Extract client information, contract dates, COLA clauses, and metadata with confidence scoring</p>
              </div>
              <div className="feature-card">
                <h3>🔗 Cross-Reference Resolution</h3>
                <p>Automatically link definitions to their usage throughout the contract</p>
              </div>
              <div className="feature-card">
                <h3>📈 Batch Processing</h3>
                <p>Process multiple contracts simultaneously with progress tracking and consolidated reporting</p>
              </div>
              <div className="feature-card">
                <h3>📄 Multiple Export Formats</h3>
                <p>Export results in CSV or JSON format with detailed confidence scores and source citations</p>
              </div>
              <div className="feature-card">
                <h3>🎯 High Accuracy</h3>
                <p>Hybrid vector and keyword search ensures >90% accuracy in field extraction</p>
              </div>
            </div>
          </div>

          <div className="technical-specs">
            <h2>Technical Specifications</h2>
            <div className="specs-grid">
              <div className="spec-item">
                <strong>Maximum File Size:</strong> 100MB
              </div>
              <div className="spec-item">
                <strong>Supported Formats:</strong> PDF
              </div>
              <div className="spec-item">
                <strong>Processing Capacity:</strong> 1000+ pages
              </div>
              <div className="spec-item">
                <strong>Batch Size:</strong> Up to 10 documents
              </div>
              <div className="spec-item">
                <strong>Search Technology:</strong> Azure AI Search
              </div>
              <div className="spec-item">
                <strong>Analysis Engine:</strong> Azure OpenAI GPT-4
              </div>
            </div>
          </div>
        </div>
      </main>

      <footer className="app-footer">
        <p>Contract Analysis System v1.0.0 | Powered by Azure AI</p>
      </footer>
    </div>
  );
}

export default App;