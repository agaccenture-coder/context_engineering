import React, { useEffect, useState } from 'react';
import {
  Paper,
  Typography,
  Box,
  LinearProgress,
  Grid,
  Card,
  CardContent,
  Chip,
  IconButton,
  Collapse,
  List,
  ListItem,
  ListItemText,
  CircularProgress,
} from '@mui/material';
import {
  Schedule as ScheduleIcon,
  CheckCircle as CheckIcon,
  Error as ErrorIcon,
  ExpandMore as ExpandMoreIcon,
  ExpandLess as ExpandLessIcon,
  Description as DocumentIcon,
} from '@mui/icons-material';

import { pollDocumentStatus } from '../api/contractApi.js';
import { PROCESSING_STATUS, APP_CONFIG } from '../config.js';

const ProcessingStatus = ({ documents, onStatusUpdate, onError }) => {
  const [expandedCards, setExpandedCards] = useState({});
  const [pollingDocuments, setPollingDocuments] = useState(new Set());

  useEffect(() => {
    // Start polling for documents that need it
    documents.forEach(doc => {
      if (doc.status === PROCESSING_STATUS.PENDING || doc.status === PROCESSING_STATUS.PROCESSING) {
        if (!pollingDocuments.has(doc.documentId)) {
          startPolling(doc.documentId);
        }
      }
    });
  }, [documents]);

  const startPolling = async (documentId) => {
    if (pollingDocuments.has(documentId)) return;

    setPollingDocuments(prev => new Set([...prev, documentId]));

    try {
      await pollDocumentStatus(
        documentId,
        (status) => {
          if (onStatusUpdate) {
            onStatusUpdate(documentId, status);
          }
        },
        APP_CONFIG.POLLING_INTERVAL_MS
      );
    } catch (error) {
      console.error(`Polling failed for document ${documentId}:`, error);
      if (onError) {
        onError(error);
      }
    } finally {
      setPollingDocuments(prev => {
        const newSet = new Set(prev);
        newSet.delete(documentId);
        return newSet;
      });
    }
  };

  const toggleExpanded = (documentId) => {
    setExpandedCards(prev => ({
      ...prev,
      [documentId]: !prev[documentId]
    }));
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case PROCESSING_STATUS.COMPLETED:
        return <CheckIcon color="success" />;
      case PROCESSING_STATUS.FAILED:
        return <ErrorIcon color="error" />;
      case PROCESSING_STATUS.PROCESSING:
        return <CircularProgress size={20} />;
      default:
        return <ScheduleIcon color="action" />;
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case PROCESSING_STATUS.COMPLETED:
        return 'success';
      case PROCESSING_STATUS.FAILED:
        return 'error';
      case PROCESSING_STATUS.PROCESSING:
        return 'primary';
      default:
        return 'default';
    }
  };

  const getProgressText = (progress, status) => {
    if (status === PROCESSING_STATUS.COMPLETED) return 'Analysis Complete';
    if (status === PROCESSING_STATUS.FAILED) return 'Processing Failed';
    if (status === PROCESSING_STATUS.PENDING) return 'Waiting to Start';
    
    if (progress < 20) return 'Uploading Document';
    if (progress < 40) return 'Analyzing Structure';
    if (progress < 60) return 'Chunking Content';
    if (progress < 80) return 'Indexing Sections';
    if (progress < 100) return 'Extracting Information';
    return 'Finalizing';
  };

  const getElapsedTime = (startTime) => {
    if (!startTime) return '';
    const elapsed = Date.now() - startTime;
    const seconds = Math.floor(elapsed / 1000);
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = seconds % 60;
    
    if (minutes > 0) {
      return `${minutes}m ${remainingSeconds}s`;
    }
    return `${seconds}s`;
  };

  const getProcessingSteps = (progress) => {
    const steps = [
      { name: 'Document Upload', threshold: 10, completed: progress >= 10 },
      { name: 'Document Intelligence Analysis', threshold: 30, completed: progress >= 30 },
      { name: 'Content Chunking', threshold: 50, completed: progress >= 50 },
      { name: 'Search Indexing', threshold: 70, completed: progress >= 70 },
      { name: 'Information Extraction', threshold: 90, completed: progress >= 90 },
      { name: 'Results Compilation', threshold: 100, completed: progress >= 100 },
    ];
    return steps;
  };

  if (documents.length === 0) {
    return null;
  }

  return (
    <Paper sx={{ p: 3 }}>
      <Typography variant="h5" gutterBottom>
        Processing Status
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Tracking {documents.length} document{documents.length > 1 ? 's' : ''}
      </Typography>

      <Grid container spacing={2}>
        {documents.map((doc) => (
          <Grid item xs={12} key={doc.documentId}>
            <Card 
              className={`processing-card ${doc.status === PROCESSING_STATUS.COMPLETED ? 'completed-card' : ''} ${doc.status === PROCESSING_STATUS.FAILED ? 'failed-card' : ''}`}
              sx={{ 
                borderLeft: `4px solid`,
                borderLeftColor: doc.status === PROCESSING_STATUS.COMPLETED ? 'success.main' :
                               doc.status === PROCESSING_STATUS.FAILED ? 'error.main' : 'primary.main'
              }}
            >
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                  <DocumentIcon sx={{ mr: 1, color: 'text.secondary' }} />
                  <Typography variant="h6" component="div" sx={{ flexGrow: 1, mr: 2 }} className="text-truncate">
                    {doc.filename}
                  </Typography>
                  <Chip
                    icon={getStatusIcon(doc.status)}
                    label={doc.status.charAt(0).toUpperCase() + doc.status.slice(1)}
                    color={getStatusColor(doc.status)}
                    size="small"
                    sx={{ mr: 1 }}
                  />
                  <Typography variant="body2" color="text.secondary">
                    {getElapsedTime(doc.startTime)}
                  </Typography>
                  <IconButton
                    size="small"
                    onClick={() => toggleExpanded(doc.documentId)}
                    sx={{ ml: 1 }}
                  >
                    {expandedCards[doc.documentId] ? <ExpandLessIcon /> : <ExpandMoreIcon />}
                  </IconButton>
                </Box>

                {/* Progress Bar */}
                <Box sx={{ mb: 1 }}>
                  <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                    <Box sx={{ flexGrow: 1, mr: 2 }}>
                      <LinearProgress 
                        variant="determinate" 
                        value={doc.progress || 0}
                        sx={{ height: 8, borderRadius: 4 }}
                      />
                    </Box>
                    <Typography variant="body2" color="text.secondary" sx={{ minWidth: 50 }}>
                      {doc.progress || 0}%
                    </Typography>
                  </Box>
                  <Typography variant="body2" color="text.secondary">
                    {getProgressText(doc.progress || 0, doc.status)}
                  </Typography>
                </Box>

                {/* Error Message */}
                {doc.status === PROCESSING_STATUS.FAILED && doc.error && (
                  <Box sx={{ mt: 2, p: 2, bgcolor: 'error.light', borderRadius: 1 }}>
                    <Typography variant="body2" color="error.dark">
                      Error: {doc.error}
                    </Typography>
                  </Box>
                )}

                {/* Expanded Details */}
                <Collapse in={expandedCards[doc.documentId]} timeout="auto" unmountOnExit>
                  <Box sx={{ mt: 2, pt: 2, borderTop: 1, borderColor: 'divider' }}>
                    <Typography variant="subtitle2" gutterBottom>
                      Processing Steps:
                    </Typography>
                    <List dense>
                      {getProcessingSteps(doc.progress || 0).map((step, index) => (
                        <ListItem key={index} disablePadding>
                          <ListItemText
                            primary={
                              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                                {step.completed ? (
                                  <CheckIcon color="success" sx={{ mr: 1, fontSize: 18 }} />
                                ) : (
                                  <Box sx={{ width: 18, height: 18, mr: 1 }} />
                                )}
                                <Typography 
                                  variant="body2" 
                                  color={step.completed ? 'text.primary' : 'text.secondary'}
                                >
                                  {step.name}
                                </Typography>
                              </Box>
                            }
                          />
                        </ListItem>
                      ))}
                    </List>
                    
                    <Box sx={{ mt: 2 }}>
                      <Typography variant="caption" color="text.secondary">
                        Document ID: {doc.documentId}
                      </Typography>
                    </Box>
                  </Box>
                </Collapse>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      {/* Summary Stats */}
      <Box sx={{ mt: 3, p: 2, bgcolor: 'grey.50', borderRadius: 2 }}>
        <Grid container spacing={2}>
          <Grid item xs={12} sm={4}>
            <Box sx={{ textAlign: 'center' }}>
              <Typography variant="h4" color="primary">
                {documents.filter(d => d.status === PROCESSING_STATUS.PROCESSING).length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Processing
              </Typography>
            </Box>
          </Grid>
          <Grid item xs={12} sm={4}>
            <Box sx={{ textAlign: 'center' }}>
              <Typography variant="h4" color="success.main">
                {documents.filter(d => d.status === PROCESSING_STATUS.COMPLETED).length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Completed
              </Typography>
            </Box>
          </Grid>
          <Grid item xs={12} sm={4}>
            <Box sx={{ textAlign: 'center' }}>
              <Typography variant="h4" color="error.main">
                {documents.filter(d => d.status === PROCESSING_STATUS.FAILED).length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Failed
              </Typography>
            </Box>
          </Grid>
        </Grid>
      </Box>
    </Paper>
  );
};

export default ProcessingStatus;