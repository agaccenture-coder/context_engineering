import React, { useState, useEffect } from 'react';
import {
  ThemeProvider,
  createTheme,
  CssBaseline,
  AppBar,
  Toolbar,
  Typography,
  Container,
  Box,
  ToggleButton,
  ToggleButtonGroup,
  Paper,
  Alert,
  Snackbar,
  IconButton,
} from '@mui/material';
import {
  Description as DescriptionIcon,
  BatchPrediction as BatchIcon,
  Close as CloseIcon,
} from '@mui/icons-material';

import FileUpload from './components/FileUpload.jsx';
import BatchUpload from './components/BatchUpload.jsx';
import ProcessingStatus from './components/ProcessingStatus.jsx';
import ResultsTable from './components/ResultsTable.jsx';
import ExportOptions from './components/ExportOptions.jsx';
import { healthCheck } from './api/contractApi.js';
import { APP_CONFIG } from './config.js';
import './App.css';

const theme = createTheme({
  palette: {
    primary: {
      main: APP_CONFIG.PRIMARY_COLOR,
    },
    secondary: {
      main: APP_CONFIG.SECONDARY_COLOR,
    },
  },
  typography: {
    h4: {
      fontWeight: 600,
    },
    h6: {
      fontWeight: 500,
    },
  },
  components: {
    MuiPaper: {
      styleOverrides: {
        root: {
          borderRadius: 12,
        },
      },
    },
    MuiButton: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          textTransform: 'none',
          fontWeight: 500,
        },
      },
    },
  },
});

const App = () => {
  const [mode, setMode] = useState('solo'); // 'solo' or 'batch'
  const [processingDocuments, setProcessingDocuments] = useState([]);
  const [completedDocuments, setCompletedDocuments] = useState([]);
  const [notification, setNotification] = useState({ open: false, message: '', severity: 'info' });
  const [systemHealth, setSystemHealth] = useState({ healthy: false, checked: false });

  // Check system health on startup
  useEffect(() => {
    const checkHealth = async () => {
      try {
        await healthCheck();
        setSystemHealth({ healthy: true, checked: true });
      } catch (error) {
        console.error('Health check failed:', error);
        setSystemHealth({ healthy: false, checked: true });
        showNotification('System health check failed - some features may not work', 'error');
      }
    };

    checkHealth();
  }, []);

  const handleModeChange = (event, newMode) => {
    if (newMode !== null) {
      setMode(newMode);
    }
  };

  const showNotification = (message, severity = 'info') => {
    setNotification({ open: true, message, severity });
  };

  const closeNotification = () => {
    setNotification({ ...notification, open: false });
  };

  const handleUploadStart = (uploadInfo) => {
    if (mode === 'solo') {
      // Single document upload
      setProcessingDocuments(prev => [...prev, {
        documentId: uploadInfo.document_id,
        filename: uploadInfo.filename,
        status: 'pending',
        progress: 0,
        startTime: Date.now(),
      }]);
    } else {
      // Batch upload
      const batchDocuments = uploadInfo.documents.map(doc => ({
        documentId: doc.document_id,
        filename: doc.filename,
        status: doc.status,
        progress: 0,
        batchId: uploadInfo.batch_id,
        startTime: Date.now(),
      }));
      setProcessingDocuments(prev => [...prev, ...batchDocuments]);
    }

    showNotification(`Processing started for ${mode === 'solo' ? '1 document' : `${uploadInfo.documents?.length || 0} documents`}`, 'success');
  };

  const handleProcessingUpdate = (documentId, status) => {
    setProcessingDocuments(prev => 
      prev.map(doc => 
        doc.documentId === documentId ? { ...doc, ...status } : doc
      )
    );

    // Move completed documents to results table
    if (status.status === 'completed') {
      setProcessingDocuments(prev => {
        const completedDoc = prev.find(doc => doc.documentId === documentId);
        const remaining = prev.filter(doc => doc.documentId !== documentId);
        
        if (completedDoc) {
          setCompletedDocuments(prevCompleted => [...prevCompleted, {
            ...completedDoc,
            ...status,
            completedTime: Date.now(),
          }]);
        }
        
        return remaining;
      });

      showNotification('Document processing completed successfully', 'success');
    } else if (status.status === 'failed') {
      showNotification(`Document processing failed: ${status.error || 'Unknown error'}`, 'error');
    }
  };

  const handleDocumentDelete = (documentId) => {
    setCompletedDocuments(prev => prev.filter(doc => doc.documentId !== documentId));
    setProcessingDocuments(prev => prev.filter(doc => doc.documentId !== documentId));
    showNotification('Document deleted successfully', 'info');
  };

  const handleError = (error) => {
    console.error('Application error:', error);
    const message = error.userMessage || error.message || 'An unexpected error occurred';
    showNotification(message, 'error');
  };

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <Box sx={{ flexGrow: 1, minHeight: '100vh', backgroundColor: '#f5f5f5' }}>
        {/* App Bar */}
        <AppBar position="static" elevation={0} sx={{ backgroundColor: 'white', color: 'text.primary' }}>
          <Toolbar>
            <DescriptionIcon sx={{ mr: 2, color: 'primary.main' }} />
            <Typography variant="h6" sx={{ flexGrow: 1, color: 'text.primary' }}>
              Contract Analysis System
            </Typography>
            {systemHealth.checked && !systemHealth.healthy && (
              <Alert severity="warning" sx={{ py: 0 }}>
                System Health Check Failed
              </Alert>
            )}
          </Toolbar>
        </AppBar>

        <Container maxWidth="xl" sx={{ py: 4 }}>
          {/* Mode Selector */}
          <Box sx={{ mb: 4, display: 'flex', justifyContent: 'center' }}>
            <Paper sx={{ p: 1 }}>
              <ToggleButtonGroup
                value={mode}
                exclusive
                onChange={handleModeChange}
                size="large"
              >
                <ToggleButton value="solo" sx={{ px: 3 }}>
                  <DescriptionIcon sx={{ mr: 1 }} />
                  Solo Mode
                </ToggleButton>
                <ToggleButton value="batch" sx={{ px: 3 }}>
                  <BatchIcon sx={{ mr: 1 }} />
                  Batch Mode
                </ToggleButton>
              </ToggleButtonGroup>
            </Paper>
          </Box>

          {/* Upload Section */}
          <Box sx={{ mb: 4 }}>
            {mode === 'solo' ? (
              <FileUpload
                onUploadStart={handleUploadStart}
                onError={handleError}
              />
            ) : (
              <BatchUpload
                onUploadStart={handleUploadStart}
                onError={handleError}
              />
            )}
          </Box>

          {/* Processing Status Section */}
          {processingDocuments.length > 0 && (
            <Box sx={{ mb: 4 }}>
              <ProcessingStatus
                documents={processingDocuments}
                onStatusUpdate={handleProcessingUpdate}
                onError={handleError}
              />
            </Box>
          )}

          {/* Results Section */}
          {completedDocuments.length > 0 && (
            <Box sx={{ mb: 4 }}>
              <Paper sx={{ p: 3 }}>
                <Typography variant="h5" gutterBottom>
                  Analysis Results
                </Typography>
                <ResultsTable
                  documents={completedDocuments}
                  onDocumentDelete={handleDocumentDelete}
                  onError={handleError}
                />
              </Paper>
            </Box>
          )}

          {/* Export Options */}
          {completedDocuments.length > 0 && (
            <Box sx={{ mb: 4 }}>
              <ExportOptions
                documents={completedDocuments}
                onError={handleError}
              />
            </Box>
          )}

          {/* Empty State */}
          {processingDocuments.length === 0 && completedDocuments.length === 0 && (
            <Box sx={{ textAlign: 'center', py: 8 }}>
              <DescriptionIcon sx={{ fontSize: 64, color: 'text.secondary', mb: 2 }} />
              <Typography variant="h5" color="text.secondary" gutterBottom>
                Ready to Analyze Contracts
              </Typography>
              <Typography variant="body1" color="text.secondary">
                {mode === 'solo' 
                  ? 'Upload a PDF contract to begin analysis'
                  : 'Upload multiple PDF contracts for batch processing'
                }
              </Typography>
            </Box>
          )}
        </Container>

        {/* Notification Snackbar */}
        <Snackbar
          open={notification.open}
          autoHideDuration={APP_CONFIG.NOTIFICATION_TIMEOUT_MS}
          onClose={closeNotification}
          anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
        >
          <Alert
            onClose={closeNotification}
            severity={notification.severity}
            variant="filled"
            action={
              <IconButton
                size="small"
                aria-label="close"
                color="inherit"
                onClick={closeNotification}
              >
                <CloseIcon fontSize="small" />
              </IconButton>
            }
          >
            {notification.message}
          </Alert>
        </Snackbar>
      </Box>
    </ThemeProvider>
  );
};

export default App;