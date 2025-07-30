import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import {
  Paper,
  Typography,
  Box,
  Button,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  ListItemSecondaryAction,
  IconButton,
  Chip,
  Alert,
  LinearProgress,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Divider,
} from '@mui/material';
import {
  CloudUpload as CloudUploadIcon,
  Description as DocumentIcon,
  Clear as ClearIcon,
  CheckCircle as CheckIcon,
  Error as ErrorIcon,
  Warning as WarningIcon,
  FolderOpen as FolderIcon,
} from '@mui/icons-material';

import { uploadDocumentsBatch, validateBatchFiles } from '../api/contractApi.js';
import { APP_CONFIG } from '../config.js';

const BatchUpload = ({ onUploadStart, onError }) => {
  const [files, setFiles] = useState([]);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [validationResults, setValidationResults] = useState(null);
  const [confirmDialog, setConfirmDialog] = useState(false);

  const onDrop = useCallback((acceptedFiles, rejectedFiles) => {
    // Combine new files with existing ones
    const newFiles = [...files];
    
    acceptedFiles.forEach(file => {
      // Check if file already exists
      if (!newFiles.find(f => f.name === file.name && f.size === file.size)) {
        newFiles.push(file);
      }
    });

    // Limit to max batch size
    if (newFiles.length > APP_CONFIG.MAX_BATCH_SIZE) {
      newFiles.splice(APP_CONFIG.MAX_BATCH_SIZE);
      if (onError) {
        onError(new Error(`Maximum ${APP_CONFIG.MAX_BATCH_SIZE} files allowed per batch`));
      }
    }

    setFiles(newFiles);
    
    // Validate the batch
    const validation = validateBatchFiles(newFiles);
    setValidationResults(validation);
  }, [files]);

  const { getRootProps, getInputProps, isDragActive, isDragAccept, isDragReject } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf']
    },
    maxSize: APP_CONFIG.MAX_FILE_SIZE_MB * 1024 * 1024,
    multiple: true,
  });

  const removeFile = (index) => {
    const newFiles = files.filter((_, i) => i !== index);
    setFiles(newFiles);
    
    if (newFiles.length > 0) {
      const validation = validateBatchFiles(newFiles);
      setValidationResults(validation);
    } else {
      setValidationResults(null);
    }
  };

  const clearAll = () => {
    setFiles([]);
    setValidationResults(null);
  };

  const handleUploadClick = () => {
    if (!validationResults || !validationResults.isValid) return;
    
    // Show confirmation dialog if there are invalid files
    if (validationResults.invalidFiles && validationResults.invalidFiles.length > 0) {
      setConfirmDialog(true);
    } else {
      handleUpload();
    }
  };

  const handleUpload = async () => {
    setConfirmDialog(false);
    
    try {
      setIsUploading(true);
      setUploadProgress(0);

      // Filter out invalid files
      const validFiles = files.filter((file, index) => {
        const result = validationResults.results.find(r => r.index === index);
        return result && result.isValid;
      });

      // Upload the batch
      const result = await uploadDocumentsBatch(validFiles);

      // Notify parent component
      if (onUploadStart) {
        onUploadStart(result);
      }

      // Reset state
      setFiles([]);
      setValidationResults(null);
      setIsUploading(false);
      setUploadProgress(0);

    } catch (error) {
      console.error('Batch upload failed:', error);
      setIsUploading(false);
      
      if (onError) {
        onError(error);
      }
    }
  };

  const getFileIcon = (file, validation) => {
    if (!validation) return <DocumentIcon />;
    
    if (validation.isValid) {
      return <CheckIcon color="success" />;
    } else {
      return <ErrorIcon color="error" />;
    }
  };

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const getDropzoneClass = () => {
    let className = 'dropzone';
    if (isDragActive) className += ' active';
    if (isDragReject) className += ' error';
    return className;
  };

  return (
    <Paper sx={{ p: 3 }}>
      <Typography variant="h5" gutterBottom>
        Batch Upload Contracts
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Upload multiple PDF contracts for batch processing. Maximum {APP_CONFIG.MAX_BATCH_SIZE} files per batch.
      </Typography>

      {/* Dropzone */}
      <Box
        {...getRootProps()}
        className={getDropzoneClass()}
        sx={{
          border: isDragAccept ? '2px dashed #2e7d32' : 
                 isDragReject ? '2px dashed #d32f2f' : 
                 '2px dashed #ccc',
          backgroundColor: isDragAccept ? '#e8f5e8' :
                          isDragReject ? '#ffebee' :
                          isDragActive ? '#e3f2fd' : '#fafafa',
          borderRadius: 2,
          p: 4,
          textAlign: 'center',
          cursor: isUploading ? 'not-allowed' : 'pointer',
          transition: 'all 0.3s ease',
        }}
      >
        <input {...getInputProps()} disabled={isUploading} />
        
        <FolderIcon sx={{ fontSize: 48, color: 'text.secondary', mb: 2 }} />
        
        {isDragActive ? (
          <Typography variant="h6" color="primary">
            Drop the PDF files here...
          </Typography>
        ) : (
          <>
            <Typography variant="h6" gutterBottom>
              Drag & drop PDF files here, or click to select
            </Typography>
            <Typography variant="body2" color="text.secondary">
              You can select multiple files at once
            </Typography>
          </>
        )}
      </Box>

      {/* File List */}
      {files.length > 0 && (
        <Box sx={{ mt: 3 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
            <Typography variant="h6" sx={{ flexGrow: 1 }}>
              Selected Files ({files.length})
            </Typography>
            <Button
              size="small"
              onClick={clearAll}
              disabled={isUploading}
              startIcon={<ClearIcon />}
            >
              Clear All
            </Button>
          </Box>

          {/* Validation Summary */}
          {validationResults && (
            <Box sx={{ mb: 2 }}>
              {validationResults.isValid ? (
                <Alert severity="success">
                  {validationResults.validFiles} valid file{validationResults.validFiles > 1 ? 's' : ''} ready for upload
                  {validationResults.invalidFiles.length > 0 && (
                    <> ({validationResults.invalidFiles.length} invalid file{validationResults.invalidFiles.length > 1 ? 's' : ''} will be skipped)</>
                  )}
                </Alert>
              ) : (
                <Alert severity="error">
                  No valid files to upload. Please check the files and try again.
                </Alert>
              )}
            </Box>
          )}

          <Paper variant="outlined" sx={{ maxHeight: 300, overflow: 'auto' }}>
            <List>
              {files.map((file, index) => {
                const validation = validationResults?.results.find(r => r.index === index);
                return (
                  <React.Fragment key={index}>
                    <ListItem>
                      <ListItemIcon>
                        {getFileIcon(file, validation)}
                      </ListItemIcon>
                      <ListItemText
                        primary={file.name}
                        secondary={
                          <Box>
                            <Typography variant="caption" component="span">
                              {formatFileSize(file.size)}
                            </Typography>
                            {validation && !validation.isValid && (
                              <Typography variant="caption" color="error" component="div">
                                {validation.error}
                              </Typography>
                            )}
                          </Box>
                        }
                      />
                      <ListItemSecondaryAction>
                        <IconButton
                          edge="end"
                          onClick={() => removeFile(index)}
                          disabled={isUploading}
                          size="small"
                        >
                          <ClearIcon />
                        </IconButton>
                      </ListItemSecondaryAction>
                    </ListItem>
                    {index < files.length - 1 && <Divider variant="inset" component="li" />}
                  </React.Fragment>
                );
              })}
            </List>
          </Paper>

          {/* Upload Button and Progress */}
          <Box sx={{ mt: 3 }}>
            <Button
              variant="contained"
              size="large"
              fullWidth
              onClick={handleUploadClick}
              disabled={isUploading || !validationResults?.isValid}
              startIcon={<CloudUploadIcon />}
            >
              {isUploading ? 'Uploading...' : `Start Batch Processing (${validationResults?.validFiles || 0} files)`}
            </Button>

            {isUploading && (
              <Box sx={{ mt: 2 }}>
                <LinearProgress variant="indeterminate" />
                <Typography variant="body2" color="text.secondary" sx={{ mt: 1, textAlign: 'center' }}>
                  Uploading files and starting batch processing...
                </Typography>
              </Box>
            )}
          </Box>
        </Box>
      )}

      {/* Info Box */}
      <Box sx={{ mt: 3, p: 2, bgcolor: 'info.main', borderRadius: 2, color: 'white' }}>
        <Typography variant="body2" sx={{ mb: 1, fontWeight: 500 }}>
          Batch Processing Benefits:
        </Typography>
        <Typography variant="body2" component="div">
          <Box component="ul" sx={{ pl: 2, m: 0 }}>
            <li>Process up to {APP_CONFIG.MAX_BATCH_SIZE} contracts simultaneously</li>
            <li>Automated parallel processing for faster results</li>
            <li>Individual progress tracking for each document</li>
            <li>Bulk export options for all results</li>
            <li>Efficient resource utilization</li>
          </Box>
        </Typography>
      </Box>

      {/* Confirmation Dialog */}
      <Dialog
        open={confirmDialog}
        onClose={() => setConfirmDialog(false)}
      >
        <DialogTitle>Confirm Batch Upload</DialogTitle>
        <DialogContent>
          <Typography gutterBottom>
            {validationResults?.validFiles} file{validationResults?.validFiles > 1 ? 's' : ''} will be uploaded.
          </Typography>
          {validationResults?.invalidFiles && validationResults.invalidFiles.length > 0 && (
            <Alert severity="warning" sx={{ mt: 2 }}>
              {validationResults.invalidFiles.length} file{validationResults.invalidFiles.length > 1 ? 's' : ''} will be skipped due to validation errors.
            </Alert>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfirmDialog(false)}>Cancel</Button>
          <Button onClick={handleUpload} variant="contained">
            Proceed with Upload
          </Button>
        </DialogActions>
      </Dialog>
    </Paper>
  );
};

export default BatchUpload;