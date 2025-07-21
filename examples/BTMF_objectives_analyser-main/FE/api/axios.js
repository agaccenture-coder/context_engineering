import axios from 'axios';
import { api } from '../api/api.js';

const axiosInstance = axios.create({
  baseURL: api.baseURL,
  timeout: 100000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export default axiosInstance;