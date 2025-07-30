import React, { useState } from 'react';
import {
  Paper,
  Typography,
  Box,
  Button,
  FormControl,
  FormLabel,
  RadioGroup,
  FormControlLabel,
  Radio,
  Checkbox,
  FormGroup,
  Chip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Alert,
  CircularProgress,
  Grid,
} from '@mui/material';
import {
  Download as DownloadIcon,
  FileDownload as FileDownloadIcon,
  CheckCircle as CheckIcon,
  Cancel as CancelIcon,
} from '@mui/icons-material';

import { exportResults } from '../api/contractApi.js';
import { EXPORT_FIELDS, FIELD_LABELS } from '../config.js';

const ExportOptions = ({ documents, onError }) => {
  const [exportDialog, setExportDialog] = useState(false);
  const [exportSettings, setExportSettings] = useState({
    format: 'csv',
    fields: [...EXPORT_FIELDS], // Select all fields by default
    includeConfidence: true,
    includeSources: false,
  });
  const [isExporting, setIsExporting] = useState(false);
  const [exportResult, setExportResult] = useState(null);

  const handleExportClick = () => {
    setExportDialog(true);
    setExportResult(null);
  };

  const handleFormatChange = (event) => {
    setExportSettings(prev => ({
      ...prev,
      format: event.target.value
    }));
  };

  const handleFieldToggle = (field) => {
    setExportSettings(prev => ({
      ...prev,
      fields: prev.fields.includes(field)
        ? prev.fields.filter(f => f !== field)
        : [...prev.fields, field]
    }));
  };

  const handleSelectAllFields = () => {
    setExportSettings(prev => ({
      ...prev,
      fields: prev.fields.length === EXPORT_FIELDS.length ? [] : [...EXPORT_FIELDS]
    }));
  };

  const handleOptionChange = (option) => {
    setExportSettings(prev => ({
      ...prev,
      [option]: !prev[option]
    }));
  };

  const handleExport = async () => {
    if (exportSettings.fields.length === 0) {
      if (onError) {
        onError(new Error('Please select at least one field to export'));
      }
      return;
    }

    try {
      setIsExporting(true);
      
      const exportRequest = {
        document_ids: documents.map(doc => doc.documentId),
        format: exportSettings.format,
        fields: exportSettings.fields,
        include_confidence: exportSettings.includeConfidence,
        include_sources: exportSettings.includeSources,
      };

      const result = await exportResults(exportRequest);
      
      if (exportSettings.format === 'csv') {
        setExportResult({ success: true, message: 'CSV file downloaded successfully' });
      } else {
        setExportResult({ success: true, data: result });
      }

      // Close dialog after successful export
      setTimeout(() => {
        setExportDialog(false);
        setExportResult(null);
      }, 2000);

    } catch (error) {
      console.error('Export failed:', error);
      setExportResult({ success: false, error: error.message });
      if (onError) {
        onError(error);
      }
    } finally {
      setIsExporting(false);
    }
  };

  const getCompletedDocuments = () => {
    return documents.filter(doc => doc.status === 'completed' && doc.result);
  };

  const completedDocs = getCompletedDocuments();

  if (completedDocs.length === 0) {
    return null;
  }

  return (
    <>
      <Paper sx={{ p: 3, background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)', color: 'white' }}>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap' }}>
          <Box>
            <Typography variant="h6" gutterBottom>
              Export Analysis Results
            </Typography>
            <Typography variant="body2" sx={{ opacity: 0.9 }}>
              {completedDocs.length} document{completedDocs.length > 1 ? 's' : ''} ready for export
            </Typography>
          </Box>
          
          <Button
            variant="contained"
            size="large"
            startIcon={<DownloadIcon />}
            onClick={handleExportClick}
            sx={{
              bgcolor: 'rgba(255, 255, 255, 0.2)',
              color: 'white',
              border: '1px solid rgba(255, 255, 255, 0.3)',
              '&:hover': {
                bgcolor: 'rgba(255, 255, 255, 0.3)',
              }
            }}
          >
            Export Data
          </Button>
        </Box>

        {/* Quick Stats */}
        <Box sx={{ mt: 3, display: 'flex', gap: 2, flexWrap: 'wrap' }}>
          <Chip
            icon={<CheckIcon />}
            label={`${completedDocs.filter(d => d.result?.cola_details?.has_cola).length} with COLA`}
            sx={{ bgcolor: 'rgba(255, 255, 255, 0.2)', color: 'white' }}
          />
          <Chip
            icon={<CancelIcon />}
            label={`${completedDocs.filter(d => !d.result?.cola_details?.has_cola).length} without COLA`}
            sx={{ bgcolor: 'rgba(255, 255, 255, 0.2)', color: 'white' }}
          />
          <Chip
            label={`${completedDocs.filter(d => d.result?.contract_value).length} with value data`}
            sx={{ bgcolor: 'rgba(255, 255, 255, 0.2)', color: 'white' }}
          />
        </Box>
      </Paper>

      {/* Export Dialog */}
      <Dialog
        open={exportDialog}
        onClose={() => !isExporting && setExportDialog(false)}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>Export Options</DialogTitle>
        <DialogContent>
          <Box sx={{ py: 2 }}>
            {/* Format Selection */}
            <FormControl component="fieldset" sx={{ mb: 3 }}>
              <FormLabel component="legend">Export Format</FormLabel>
              <RadioGroup
                value={exportSettings.format}
                onChange={handleFormatChange}
              >
                <FormControlLabel 
                  value="csv" 
                  control={<Radio />} 
                  label="CSV (Excel compatible)"
                  disabled={isExporting}
                />
                <FormControlLabel 
                  value="json" 
                  control={<Radio />} 
                  label="JSON (Structured data)"
                  disabled={isExporting}
                />
              </RadioGroup>
            </FormControl>

            {/* Field Selection */}
            <FormControl component="fieldset" sx={{ mb: 3, width: '100%' }}>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                <FormLabel component="legend" sx={{ flexGrow: 1 }}>
                  Fields to Export
                </FormLabel>
                <Button 
                  size="small" 
                  onClick={handleSelectAllFields}
                  disabled={isExporting}
                >
                  {exportSettings.fields.length === EXPORT_FIELDS.length ? 'Deselect All' : 'Select All'}
                </Button>
              </Box>
              
              <Paper variant="outlined" sx={{ p: 2, maxHeight: 200, overflow: 'auto' }}>
                <Grid container spacing={1}>
                  {EXPORT_FIELDS.map((field) => (
                    <Grid item xs={12} sm={6} key={field}>
                      <FormControlLabel
                        control={
                          <Checkbox
                            checked={exportSettings.fields.includes(field)}
                            onChange={() => handleFieldToggle(field)}
                            disabled={isExporting}
                          />
                        }
                        label={
                          <Typography variant="body2">
                            {FIELD_LABELS[field] || field}
                          </Typography>
                        }
                      />
                    </Grid>
                  ))}
                </Grid>
              </Paper>
            </FormControl>

            {/* Additional Options */}
            <FormControl component="fieldset">
              <FormLabel component="legend">Additional Options</FormLabel>
              <FormGroup>
                <FormControlLabel
                  control={
                    <Checkbox
                      checked={exportSettings.includeConfidence}
                      onChange={() => handleOptionChange('includeConfidence')}
                      disabled={isExporting}
                    />
                  }
                  label="Include confidence scores"
                />
                <FormControlLabel
                  control={
                    <Checkbox
                      checked={exportSettings.includeSources}
                      onChange={() => handleOptionChange('includeSources')}
                      disabled={isExporting}
                    />
                  }
                  label="Include source citations"
                />
              </FormGroup>
            </FormControl>

            {/* Export Result */}
            {exportResult && (
              <Box sx={{ mt: 3 }}>
                {exportResult.success ? (
                  <Alert severity="success">
                    {exportResult.message || 'Export completed successfully!'}
                  </Alert>
                ) : (
                  <Alert severity="error">
                    Export failed: {exportResult.error}
                  </Alert>
                )}
              </Box>
            )}

            {/* Summary */}
            <Box sx={{ mt: 3, p: 2, bgcolor: 'grey.50', borderRadius: 1 }}>
              <Typography variant="body2" color="text.secondary">
                This will export {completedDocs.length} document{completedDocs.length > 1 ? 's' : ''} with {exportSettings.fields.length} selected field{exportSettings.fields.length > 1 ? 's' : ''}.
              </Typography>
            </Box>
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setExportDialog(false)} disabled={isExporting}>
            Cancel
          </Button>
          <Button 
            onClick={handleExport} 
            variant="contained"
            disabled={isExporting || exportSettings.fields.length === 0}
            startIcon={isExporting ? <CircularProgress size={20} /> : <FileDownloadIcon />}
          >
            {isExporting ? 'Exporting...' : 'Export'}
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
};

export default ExportOptions;