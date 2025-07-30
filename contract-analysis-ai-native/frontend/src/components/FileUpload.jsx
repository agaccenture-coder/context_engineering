import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import {
  Paper,
  Typography,
  Box,
  Button,
  LinearProgress,
  Alert,
  Chip,
} from '@mui/material';
import {
  CloudUpload as CloudUploadIcon,
  Description as DocumentIcon,
  CheckCircle as CheckIcon,
  Error as ErrorIcon,
} from '@mui/icons-material';

import { uploadDocument, validateFile } from '../api/contractApi.js';
import { APP_CONFIG } from '../config.js';

const FileUpload = ({ onUploadStart, onError }) => {
  const [uploadState, setUploadState] = useState({
    isUploading: false,
    progress: 0,
    selectedFile: null,
    validationError: null,
  });

  const onDrop = useCallback((acceptedFiles, rejectedFiles) => {
    // Handle rejected files
    if (rejectedFiles.length > 0) {
      const rejection = rejectedFiles[0];
      const error = rejection.errors[0];
      setUploadState(prev => ({
        ...prev,
        validationError: error.message,
        selectedFile: null,
      }));
      return;
    }

    // Handle accepted file
    if (acceptedFiles.length > 0) {
      const file = acceptedFiles[0];
      
      // Validate file
      const validation = validateFile(file);
      if (!validation.isValid) {
        setUploadState(prev => ({
          ...prev,
          validationError: validation.error,
          selectedFile: null,
        }));
        return;
      }

      // File is valid
      setUploadState(prev => ({
        ...prev,
        selectedFile: file,
        validationError: null,
      }));
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive, isDragAccept, isDragReject } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf']
    },
    maxFiles: 1,
    maxSize: APP_CONFIG.MAX_FILE_SIZE_MB * 1024 * 1024,
    multiple: false,
  });

  const handleUpload = async () => {
    if (!uploadState.selectedFile) return;

    try {
      setUploadState(prev => ({ ...prev, isUploading: true, progress: 0 }));

      // Upload the file
      const result = await uploadDocument(uploadState.selectedFile);

      // Notify parent component
      if (onUploadStart) {
        onUploadStart(result);
      }

      // Reset state
      setUploadState({
        isUploading: false,
        progress: 0,
        selectedFile: null,
        validationError: null,
      });

    } catch (error) {
      console.error('Upload failed:', error);
      setUploadState(prev => ({ ...prev, isUploading: false }));
      
      if (onError) {
        onError(error);
      }
    }
  };

  const handleClearFile = () => {
    setUploadState({
      isUploading: false,
      progress: 0,
      selectedFile: null,
      validationError: null,
    });
  };

  const getDropzoneClass = () => {
    let className = 'dropzone';
    if (isDragActive) className += ' active';
    if (isDragReject || uploadState.validationError) className += ' error';
    return className;
  };

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  return (
    <Paper sx={{ p: 3 }}>
      <Typography variant="h5" gutterBottom>
        Upload Contract Document
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Upload a PDF contract for analysis. Maximum file size: {APP_CONFIG.MAX_FILE_SIZE_MB}MB
      </Typography>

      {/* Dropzone */}
      <Box
        {...getRootProps()}
        className={getDropzoneClass()}
        sx={{
          border: isDragAccept ? '2px dashed #2e7d32' : 
                 isDragReject || uploadState.validationError ? '2px dashed #d32f2f' : 
                 '2px dashed #ccc',
          backgroundColor: isDragAccept ? '#e8f5e8' :
                          isDragReject || uploadState.validationError ? '#ffebee' :
                          isDragActive ? '#e3f2fd' : '#fafafa',
          borderRadius: 2,
          p: 4,
          textAlign: 'center',
          cursor: uploadState.isUploading ? 'not-allowed' : 'pointer',
          transition: 'all 0.3s ease',
          position: 'relative',
        }}
      >
        <input {...getInputProps()} disabled={uploadState.isUploading} />
        
        <CloudUploadIcon sx={{ fontSize: 48, color: 'text.secondary', mb: 2 }} />
        
        {isDragActive ? (
          <Typography variant="h6" color="primary">
            Drop the PDF file here...
          </Typography>
        ) : (
          <>
            <Typography variant="h6" gutterBottom>
              Drag & drop a PDF file here, or click to select
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Only PDF files are accepted
            </Typography>
          </>
        )}
      </Box>

      {/* Validation Error */}
      {uploadState.validationError && (
        <Alert severity="error" sx={{ mt: 2 }}>
          <Typography variant="body2">
            {uploadState.validationError}
          </Typography>
        </Alert>
      )}

      {/* Selected File Display */}
      {uploadState.selectedFile && !uploadState.validationError && (
        <Box sx={{ mt: 2 }}>
          <Paper sx={{ p: 2, bgcolor: 'grey.50' }}>
            <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
              <DocumentIcon sx={{ mr: 1, color: 'primary.main' }} />
              <Typography variant="subtitle1" sx={{ flexGrow: 1 }}>
                {uploadState.selectedFile.name}
              </Typography>
              <Chip
                icon={<CheckIcon />}
                label="Valid PDF"
                color="success"
                size="small"
              />
            </Box>
            
            <Typography variant="body2" color="text.secondary">
              Size: {formatFileSize(uploadState.selectedFile.size)}
            </Typography>
            
            <Box sx={{ display: 'flex', gap: 1, mt: 2 }}>
              <Button
                variant="contained"
                onClick={handleUpload}
                disabled={uploadState.isUploading}
                startIcon={<CloudUploadIcon />}
              >
                {uploadState.isUploading ? 'Uploading...' : 'Start Analysis'}
              </Button>
              
              <Button
                variant="outlined"
                onClick={handleClearFile}
                disabled={uploadState.isUploading}
              >
                Clear
              </Button>
            </Box>

            {/* Upload Progress */}
            {uploadState.isUploading && (
              <Box sx={{ mt: 2 }}>
                <LinearProgress />
                <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                  Uploading and starting analysis...
                </Typography>
              </Box>
            )}
          </Paper>
        </Box>
      )}

      {/* Help Text */}
      <Box sx={{ mt: 3, p: 2, bgcolor: 'info.main', borderRadius: 2, color: 'white' }}>
        <Typography variant="body2" sx={{ mb: 1, fontWeight: 500 }}>
          What happens next:
        </Typography>
        <Typography variant="body2" component="div">
          <Box component="ol" sx={{ pl: 2, m: 0 }}>
            <li>Document is analyzed using AI Document Intelligence</li>
            <li>Contract is segmented into semantic sections</li>
            <li>Content is indexed for intelligent search</li>
            <li>Key information is extracted using RAG technology</li>
            <li>Results are presented with confidence scores</li>
          </Box>
        </Typography>
      </Box>
    </Paper>
  );
};

export default FileUpload;