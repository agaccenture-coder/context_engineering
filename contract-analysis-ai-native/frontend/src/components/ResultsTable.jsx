import React, { useState } from 'react';
import {
  Box,
  Typography,
  IconButton,
  Tooltip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  Chip,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TablePagination,
  Collapse,
  Grid,
} from '@mui/material';
import { DataGrid } from '@mui/x-data-grid';
import {
  Visibility as ViewIcon,
  Delete as DeleteIcon,
  ExpandMore as ExpandMoreIcon,
  KeyboardArrowUp as KeyboardArrowUpIcon,
  InfoOutlined as InfoIcon,
  CheckCircle as CheckIcon,
  Cancel as CancelIcon,
} from '@mui/icons-material';

import { getDocumentResults, deleteDocument } from '../api/contractApi.js';
import { FIELD_LABELS } from '../config.js';

const ResultsTable = ({ documents, onDocumentDelete, onError }) => {
  const [expandedRows, setExpandedRows] = useState({});
  const [detailsDialog, setDetailsDialog] = useState({ open: false, data: null });
  const [deleteDialog, setDeleteDialog] = useState({ open: false, documentId: null, filename: null });
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(10);

  const handleExpandRow = async (documentId) => {
    if (expandedRows[documentId]) {
      setExpandedRows(prev => ({ ...prev, [documentId]: null }));
    } else {
      try {
        const results = await getDocumentResults(documentId);
        setExpandedRows(prev => ({ ...prev, [documentId]: results }));
      } catch (error) {
        console.error('Failed to fetch results:', error);
        if (onError) onError(error);
      }
    }
  };

  const handleViewDetails = async (documentId) => {
    try {
      const results = await getDocumentResults(documentId);
      setDetailsDialog({ open: true, data: results });
    } catch (error) {
      console.error('Failed to fetch details:', error);
      if (onError) onError(error);
    }
  };

  const handleDeleteClick = (documentId, filename) => {
    setDeleteDialog({ open: true, documentId, filename });
  };

  const handleDeleteConfirm = async () => {
    const { documentId } = deleteDialog;
    setDeleteDialog({ open: false, documentId: null, filename: null });

    try {
      await deleteDocument(documentId);
      if (onDocumentDelete) {
        onDocumentDelete(documentId);
      }
    } catch (error) {
      console.error('Failed to delete document:', error);
      if (onError) onError(error);
    }
  };

  const handleChangePage = (event, newPage) => {
    setPage(newPage);
  };

  const handleChangeRowsPerPage = (event) => {
    setRowsPerPage(parseInt(event.target.value, 10));
    setPage(0);
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return '-';
    try {
      return new Date(dateStr).toLocaleDateString();
    } catch {
      return dateStr;
    }
  };

  const formatCurrency = (value) => {
    if (!value) return '-';
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
    }).format(value);
  };

  const getConfidenceChip = (score) => {
    if (!score && score !== 0) return null;
    
    let color = 'success';
    let label = 'High';
    
    if (score < 0.6) {
      color = 'error';
      label = 'Low';
    } else if (score < 0.8) {
      color = 'warning';
      label = 'Medium';
    }
    
    return (
      <Chip
        size="small"
        label={`${label} (${Math.round(score * 100)}%)`}
        color={color}
        variant="outlined"
      />
    );
  };

  const renderDetailsDialog = () => {
    const { data } = detailsDialog;
    if (!data) return null;

    return (
      <Dialog
        open={detailsDialog.open}
        onClose={() => setDetailsDialog({ open: false, data: null })}
        maxWidth="md"
        fullWidth
      >
        <DialogTitle>Contract Analysis Details</DialogTitle>
        <DialogContent>
          <Box sx={{ py: 2 }}>
            {/* Basic Information */}
            <Typography variant="h6" gutterBottom>Basic Information</Typography>
            <TableContainer component={Paper} sx={{ mb: 3 }}>
              <Table size="small">
                <TableBody>
                  <TableRow>
                    <TableCell><strong>Client Name</strong></TableCell>
                    <TableCell>{data.client_name}</TableCell>
                    <TableCell>{getConfidenceChip(data.confidence_scores?.client_name)}</TableCell>
                  </TableRow>
                  <TableRow>
                    <TableCell><strong>Contract Name</strong></TableCell>
                    <TableCell>{data.contract_name}</TableCell>
                    <TableCell>{getConfidenceChip(data.confidence_scores?.contract_metadata)}</TableCell>
                  </TableRow>
                  <TableRow>
                    <TableCell><strong>Contract ID</strong></TableCell>
                    <TableCell>{data.contract_id || '-'}</TableCell>
                    <TableCell></TableCell>
                  </TableRow>
                  <TableRow>
                    <TableCell><strong>Contract Owner</strong></TableCell>
                    <TableCell>{data.contract_owner || '-'}</TableCell>
                    <TableCell></TableCell>
                  </TableRow>
                  <TableRow>
                    <TableCell><strong>Contract Value</strong></TableCell>
                    <TableCell>{formatCurrency(data.contract_value)}</TableCell>
                    <TableCell></TableCell>
                  </TableRow>
                </TableBody>
              </Table>
            </TableContainer>

            {/* Dates */}
            <Typography variant="h6" gutterBottom>Contract Dates</Typography>
            <TableContainer component={Paper} sx={{ mb: 3 }}>
              <Table size="small">
                <TableBody>
                  <TableRow>
                    <TableCell><strong>Start Date</strong></TableCell>
                    <TableCell>{formatDate(data.dates?.start_date)}</TableCell>
                    <TableCell>{getConfidenceChip(data.confidence_scores?.dates)}</TableCell>
                  </TableRow>
                  <TableRow>
                    <TableCell><strong>End Date</strong></TableCell>
                    <TableCell>{formatDate(data.dates?.end_date)}</TableCell>
                    <TableCell></TableCell>
                  </TableRow>
                  <TableRow>
                    <TableCell><strong>First COLA Date</strong></TableCell>
                    <TableCell>{formatDate(data.dates?.first_cola_date)}</TableCell>
                    <TableCell></TableCell>
                  </TableRow>
                </TableBody>
              </Table>
            </TableContainer>

            {/* COLA Details */}
            <Typography variant="h6" gutterBottom>COLA Details</Typography>
            <TableContainer component={Paper} sx={{ mb: 3 }}>
              <Table size="small">
                <TableBody>
                  <TableRow>
                    <TableCell><strong>Has COLA</strong></TableCell>
                    <TableCell>
                      {data.cola_details?.has_cola ? (
                        <Chip icon={<CheckIcon />} label="Yes" color="success" size="small" />
                      ) : (
                        <Chip icon={<CancelIcon />} label="No" color="default" size="small" />
                      )}
                    </TableCell>
                    <TableCell>{getConfidenceChip(data.cola_details?.confidence)}</TableCell>
                  </TableRow>
                  {data.cola_details?.has_cola && (
                    <>
                      <TableRow>
                        <TableCell><strong>COLA Index</strong></TableCell>
                        <TableCell>{data.cola_details.cola_index || '-'}</TableCell>
                        <TableCell></TableCell>
                      </TableRow>
                      <TableRow>
                        <TableCell colSpan={3}>
                          <Typography variant="body2" sx={{ mt: 1 }}>
                            <strong>COLA Clause:</strong>
                          </Typography>
                          <Paper sx={{ p: 2, mt: 1, bgcolor: 'grey.50' }}>
                            <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
                              {data.cola_details.full_text || 'No clause text available'}
                            </Typography>
                          </Paper>
                        </TableCell>
                      </TableRow>
                    </>
                  )}
                </TableBody>
              </Table>
            </TableContainer>

            {/* Source Citations */}
            {data.source_citations && Object.keys(data.source_citations).length > 0 && (
              <>
                <Typography variant="h6" gutterBottom>Source Citations</Typography>
                <Paper sx={{ p: 2, bgcolor: 'grey.50' }}>
                  {Object.entries(data.source_citations).map(([field, citation]) => (
                    <Box key={field} sx={{ mb: 1 }}>
                      <Typography variant="body2">
                        <strong>{FIELD_LABELS[field] || field}:</strong> {citation}
                      </Typography>
                    </Box>
                  ))}
                </Paper>
              </>
            )}
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDetailsDialog({ open: false, data: null })}>Close</Button>
        </DialogActions>
      </Dialog>
    );
  };

  const renderDeleteDialog = () => (
    <Dialog
      open={deleteDialog.open}
      onClose={() => setDeleteDialog({ open: false, documentId: null, filename: null })}
    >
      <DialogTitle>Confirm Delete</DialogTitle>
      <DialogContent>
        <Typography>
          Are you sure you want to delete the analysis results for "{deleteDialog.filename}"?
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
          This action cannot be undone.
        </Typography>
      </DialogContent>
      <DialogActions>
        <Button onClick={() => setDeleteDialog({ open: false, documentId: null, filename: null })}>
          Cancel
        </Button>
        <Button onClick={handleDeleteConfirm} color="error" variant="contained">
          Delete
        </Button>
      </DialogActions>
    </Dialog>
  );

  const paginatedDocuments = documents.slice(
    page * rowsPerPage,
    page * rowsPerPage + rowsPerPage
  );

  return (
    <Box>
      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell width={50} />
              <TableCell>Filename</TableCell>
              <TableCell>Client</TableCell>
              <TableCell>Contract</TableCell>
              <TableCell align="center">Has COLA</TableCell>
              <TableCell align="right">Value</TableCell>
              <TableCell align="center">Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {paginatedDocuments.map((doc) => (
              <React.Fragment key={doc.documentId}>
                <TableRow hover>
                  <TableCell>
                    <IconButton
                      size="small"
                      onClick={() => handleExpandRow(doc.documentId)}
                    >
                      {expandedRows[doc.documentId] ? <KeyboardArrowUpIcon /> : <ExpandMoreIcon />}
                    </IconButton>
                  </TableCell>
                  <TableCell>{doc.filename}</TableCell>
                  <TableCell>{doc.result?.client_name || '-'}</TableCell>
                  <TableCell>{doc.result?.contract_name || '-'}</TableCell>
                  <TableCell align="center">
                    {doc.result?.cola_details?.has_cola ? (
                      <CheckIcon color="success" />
                    ) : (
                      <CancelIcon color="action" />
                    )}
                  </TableCell>
                  <TableCell align="right">
                    {formatCurrency(doc.result?.contract_value)}
                  </TableCell>
                  <TableCell align="center">
                    <Tooltip title="View Details">
                      <IconButton
                        size="small"
                        onClick={() => handleViewDetails(doc.documentId)}
                      >
                        <ViewIcon />
                      </IconButton>
                    </Tooltip>
                    <Tooltip title="Delete">
                      <IconButton
                        size="small"
                        color="error"
                        onClick={() => handleDeleteClick(doc.documentId, doc.filename)}
                      >
                        <DeleteIcon />
                      </IconButton>
                    </Tooltip>
                  </TableCell>
                </TableRow>
                {expandedRows[doc.documentId] && (
                  <TableRow>
                    <TableCell colSpan={7} sx={{ py: 0 }}>
                      <Collapse in={true} timeout="auto" unmountOnExit>
                        <Box sx={{ p: 2 }}>
                          <Typography variant="subtitle2" gutterBottom>
                            Quick Summary
                          </Typography>
                          <Grid container spacing={2}>
                            <Grid item xs={12} sm={6}>
                              <Typography variant="body2">
                                <strong>Start Date:</strong> {formatDate(expandedRows[doc.documentId].dates?.start_date)}
                              </Typography>
                              <Typography variant="body2">
                                <strong>End Date:</strong> {formatDate(expandedRows[doc.documentId].dates?.end_date)}
                              </Typography>
                            </Grid>
                            <Grid item xs={12} sm={6}>
                              <Typography variant="body2">
                                <strong>Contract ID:</strong> {expandedRows[doc.documentId].contract_id || '-'}
                              </Typography>
                              <Typography variant="body2">
                                <strong>Contract Owner:</strong> {expandedRows[doc.documentId].contract_owner || '-'}
                              </Typography>
                            </Grid>
                          </Grid>
                          {expandedRows[doc.documentId].cola_details?.has_cola && (
                            <Box sx={{ mt: 2 }}>
                              <Typography variant="body2">
                                <strong>COLA Index:</strong> {expandedRows[doc.documentId].cola_details.cola_index || '-'}
                              </Typography>
                            </Box>
                          )}
                        </Box>
                      </Collapse>
                    </TableCell>
                  </TableRow>
                )}
              </React.Fragment>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
      
      <TablePagination
        rowsPerPageOptions={[5, 10, 25]}
        component="div"
        count={documents.length}
        rowsPerPage={rowsPerPage}
        page={page}
        onPageChange={handleChangePage}
        onRowsPerPageChange={handleChangeRowsPerPage}
      />

      {renderDetailsDialog()}
      {renderDeleteDialog()}
    </Box>
  );
};

export default ResultsTable;