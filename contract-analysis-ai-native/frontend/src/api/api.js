/**
 * Base API configuration for axios
 */

import axios from 'axios';
import { API_BASE_URL } from '../config.js';

// Create axios instance with base configuration
const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000, // 2 minutes timeout for file uploads
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor
api.interceptors.request.use(
  (config) => {
    // Log requests in development
    if (import.meta.env.DEV) {
      console.log(`API Request: ${config.method?.toUpperCase()} ${config.url}`);
    }
    return config;
  },
  (error) => {
    console.error('Request error:', error);
    return Promise.reject(error);
  }
);

// Response interceptor
api.interceptors.response.use(
  (response) => {
    // Log responses in development
    if (import.meta.env.DEV) {
      console.log(`API Response: ${response.status} ${response.config.url}`);
    }
    return response;
  },
  (error) => {
    // Handle common errors
    if (error.response) {
      const { status, data } = error.response;
      
      switch (status) {
        case 400:
          console.error('Bad Request:', data.error);
          break;
        case 404:
          console.error('Not Found:', data.error);
          break;
        case 413:
          console.error('File Too Large:', data.error);
          break;
        case 500:
          console.error('Server Error:', data.error);
          break;
        default:
          console.error(`API Error ${status}:`, data.error);
      }
      
      // Attach user-friendly error message
      error.userMessage = data.error || `Request failed with status ${status}`;
    } else if (error.request) {
      console.error('Network Error:', error.message);
      error.userMessage = 'Network error - please check your connection';
    } else {
      console.error('Request Setup Error:', error.message);
      error.userMessage = 'Request configuration error';
    }
    
    return Promise.reject(error);
  }
);

export default api;