import { create } from 'zustand';
import api from '../services/api';

interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
}

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  loading: boolean;
  error: string | null;
  login: (email: string, password: string) => Promise<boolean>;
  registerUser: (email: string, password: string, fullName: string) => Promise<boolean>;
  checkAuth: () => Promise<void>;
  logout: () => void;
  clearError: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isAuthenticated: false,
  loading: false,
  error: null,

  login: async (email, password) => {
    set({ loading: true, error: null });
    try {
      const res = await api.post('/auth/login', { email, password });
      const { access_token, refresh_token, user } = res.data;
      
      localStorage.setItem('access_token', access_token);
      localStorage.setItem('refresh_token', refresh_token);
      
      set({ 
        user, 
        isAuthenticated: true, 
        loading: false, 
        error: null 
      });
      return true;
    } catch (err: any) {
      const msg = err.response?.data?.detail || 'Failed to sign in. Please check your credentials.';
      set({ error: msg, loading: false });
      return false;
    }
  },

  registerUser: async (email, password, fullName) => {
    set({ loading: true, error: null });
    try {
      await api.post('/auth/register', { 
        email, 
        password, 
        full_name: fullName 
      });
      set({ loading: false, error: null });
      return true;
    } catch (err: any) {
      const msg = err.response?.data?.detail || 'Failed to create account.';
      set({ error: msg, loading: false });
      return false;
    }
  },

  checkAuth: async () => {
    const token = localStorage.getItem('access_token');
    if (!token) {
      set({ isAuthenticated: false, user: null, loading: false });
      return;
    }

    set({ loading: true, error: null });
    try {
      const res = await api.get('/auth/me');
      set({ 
        user: res.data, 
        isAuthenticated: true, 
        loading: false 
      });
    } catch (err) {
      // If verification fails, clear local tokens
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      set({ user: null, isAuthenticated: false, loading: false });
    }
  },

  logout: async () => {
    try {
      await api.post('/auth/logout');
    } catch (e) {
      // Ignore network errors on logout
    }
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    set({ user: null, isAuthenticated: false, error: null });
  },

  clearError: () => set({ error: null })
}));
export default useAuthStore;
