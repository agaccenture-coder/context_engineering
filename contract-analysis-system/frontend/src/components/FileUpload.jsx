import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import apiClient from '../api/client';

const FileUpload = ({ onUploadSuccess, onUploadError, mode = 'single' }) => {
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);

  const onDrop = useCallback(async (acceptedFiles) => {
    if (acceptedFiles.length === 0) return;

    setUploading(true);
    setUploadProgress(0);

    try {
      let response;
      
      if (mode === 'single') {
        const file = acceptedFiles[0];
        response = await apiClient.uploadDocument(file, mode);
      } else {
        response = await apiClient.uploadBatch(acceptedFiles);
      }

      setUploadProgress(100);
      onUploadSuccess(response);
    } catch (error) {
      console.error('Upload error:', error);
      onUploadError(error.message);
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  }, [mode, onUploadSuccess, onUploadError]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf']
    },
    multiple: mode === 'batch',
    disabled: uploading,
  });

  return (
    <div className="file-upload">
      <div
        {...getRootProps()}
        className={`upload-area ${isDragActive ? 'dragover' : ''} ${uploading ? 'uploading' : ''}`}
      >
        <input {...getInputProps()} />
        {uploading ? (
          <div className="upload-status">
            <div className="loading"></div>
            <p>Uploading...</p>
            <div className="progress-bar">
              <div 
                className="progress-fill"
                style={{ width: `${uploadProgress}%` }}
              ></div>
            </div>
          </div>
        ) : (
          <div className="upload-prompt">
            {isDragActive ? (
              <p>Drop the files here...</p>
            ) : (
              <div>
                <p>
                  Drag and drop PDF files here, or click to select files
                </p>
                <p className="upload-hint">
                  {mode === 'single' 
                    ? 'Select a single PDF contract for analysis'
                    : 'Select multiple PDF contracts for batch processing'
                  }
                </p>
                <p className="upload-limit">
                  Maximum file size: 100MB
                </p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default FileUpload;