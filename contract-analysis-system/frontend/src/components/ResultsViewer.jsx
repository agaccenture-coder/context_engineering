import React, { useState, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import apiClient from '../api/client';

const ResultsViewer = ({ documentId, batchId }) => {
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState(null);

  useEffect(() => {
    if (!documentId && !batchId) return;

    const fetchResults = async () => {
      try {
        let response;
        
        if (documentId) {
          response = await apiClient.getAnalysisResults(documentId);
        } else if (batchId) {
          response = await apiClient.getBatchResults(batchId);
        }

        setResults(response);
        setLoading(false);
      } catch (err) {
        setError(err.message);
        setLoading(false);
      }
    };

    fetchResults();
  }, [documentId, batchId]);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;

    try {
      const response = await apiClient.searchDocuments(searchQuery, {
        document_id: documentId,
        page: 1,
        page_size: 10
      });
      setSearchResults(response);
    } catch (err) {
      console.error('Search error:', err);
    }
  };

  const handleDownload = async (format = 'csv') => {
    try {
      if (documentId) {
        await apiClient.downloadResults(documentId, format);
      } else if (batchId && results.csv_export_path) {
        // For batch results, trigger download of existing CSV
        const link = document.createElement('a');
        link.href = results.csv_export_path;
        link.download = `${batchId}_results.csv`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
      }
    } catch (err) {
      console.error('Download error:', err);
    }
  };

  const renderConfidenceBadge = (confidence) => {
    const percentage = Math.round(confidence * 100);
    let className = 'confidence-badge ';
    
    if (confidence >= 0.8) {
      className += 'confidence-high';
    } else if (confidence >= 0.6) {
      className += 'confidence-medium';
    } else {
      className += 'confidence-low';
    }

    return (
      <span className={className}>
        {percentage}%
      </span>
    );
  };

  const renderSingleDocumentResults = () => {
    if (!results.statistics) return null;

    const stats = results.statistics;

    return (
      <div className="results-viewer">
        <div className="results-header">
          <h2>Analysis Results</h2>
          <div className="results-actions">
            <button onClick={() => handleDownload('csv')}>
              Download CSV
            </button>
            <button onClick={() => handleDownload('json')}>
              Download JSON
            </button>
          </div>
        </div>

        <div className="results-content">
          <div className="stats-overview">
            <div className="stat-card">
              <h3>Document Statistics</h3>
              <p><strong>Document ID:</strong> {stats.document_id}</p>
              <p><strong>Total Chunks:</strong> {stats.total_chunks}</p>
              <p><strong>Page Count:</strong> {stats.page_count}</p>
              <p><strong>Sections:</strong> {stats.section_count}</p>
              <p><strong>Processing Time:</strong> {results.processing_time}s</p>
            </div>

            <div className="stat-card">
              <h3>Extraction Quality</h3>
              <p><strong>Average Confidence:</strong> {renderConfidenceBadge(stats.average_confidence)}</p>
              <p><strong>COLA Clauses:</strong> {stats.cola_clauses}</p>
              <p><strong>Definitions:</strong> {stats.definitions}</p>
            </div>
          </div>

          <div className="sections-breakdown">
            <h3>Document Sections</h3>
            <div className="sections-list">
              {stats.sections.map((section, index) => (
                <span key={index} className="section-tag">
                  {section}
                </span>
              ))}
            </div>
          </div>

          <div className="search-section">
            <h3>Search Document Content</h3>
            <form onSubmit={handleSearch} className="search-form">
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search within this document..."
                className="search-input"
              />
              <button type="submit">Search</button>
            </form>

            {searchResults && (
              <div className="search-results">
                <h4>Search Results ({searchResults.pagination.total_results})</h4>
                {searchResults.results.map((result, index) => (
                  <div key={index} className="search-result">
                    <div className="result-header">
                      <span className="section-label">{result.section}</span>
                      {result.section_title && (
                        <span className="section-title">{result.section_title}</span>
                      )}
                      {renderConfidenceBadge(result.confidence)}
                    </div>
                    <div className="result-content">
                      <ReactMarkdown>{result.content}</ReactMarkdown>
                    </div>
                    {result.pages.length > 0 && (
                      <div className="result-meta">
                        Pages: {result.pages.join(', ')}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    );
  };

  const renderBatchResults = () => {
    return (
      <div className="results-viewer">
        <div className="results-header">
          <h2>Batch Processing Results</h2>
          <div className="results-actions">
            <button onClick={() => handleDownload('csv')}>
              Download CSV Report
            </button>
          </div>
        </div>

        <div className="batch-summary">
          <div className="summary-card">
            <h3>Batch Summary</h3>
            <p><strong>Batch ID:</strong> {results.batch_id}</p>
            <p><strong>Total Documents:</strong> {results.total_documents}</p>
            <p><strong>Successfully Processed:</strong> {results.processed_documents}</p>
            <p><strong>Failed:</strong> {results.failed_documents}</p>
            <p><strong>Success Rate:</strong> {Math.round(results.success_rate * 100)}%</p>
          </div>
        </div>

        <div className="batch-results">
          <h3>Individual Results</h3>
          {results.results && results.results.length > 0 ? (
            <div className="results-table-container">
              <table className="results-table">
                <thead>
                  <tr>
                    <th>Document ID</th>
                    <th>Status</th>
                    <th>Confidence</th>
                    <th>Processing Time</th>
                    <th>Pages</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {results.results.map((result, index) => (
                    <tr key={index}>
                      <td>{result.document_id}</td>
                      <td>
                        <span className={`status-badge ${result.status}`}>
                          {result.status}
                        </span>
                      </td>
                      <td>{renderConfidenceBadge(result.overall_confidence)}</td>
                      <td>{result.processing_time}s</td>
                      <td>{result.total_pages}</td>
                      <td>
                        <button
                          onClick={() => window.open(`/results/${result.document_id}`, '_blank')}
                          className="view-button"
                        >
                          View Details
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p>No detailed results available for this batch.</p>
          )}
        </div>
      </div>
    );
  };

  if (loading) {
    return (
      <div className="results-viewer">
        <div className="loading"></div>
        <p>Loading results...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="results-viewer">
        <div className="error">
          <p>Error loading results: {error}</p>
        </div>
      </div>
    );
  }

  return documentId ? renderSingleDocumentResults() : renderBatchResults();
};

export default ResultsViewer;