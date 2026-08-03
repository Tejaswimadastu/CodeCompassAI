import { create } from 'zustand';
import api from '../services/api';

export interface Repository {
  id: string;
  name: string;
  clone_url: string | null;
  local_path: string;
  primary_language: string | null;
  status: string;
  size_bytes: number;
  file_count: number;
  created_at: string;
  updated_at: string;
}

interface RepoState {
  repositories: Repository[];
  loading: boolean;
  error: string | null;
  fetchRepos: () => Promise<void>;
  uploadRepo: (file: File, customName?: string) => Promise<boolean>;
  importRepo: (cloneUrl: string, customName?: string) => Promise<boolean>;
  deleteRepo: (id: string) => Promise<boolean>;
  clearError: () => void;
}

export const useRepoStore = create<RepoState>((set, get) => ({
  repositories: [],
  loading: false,
  error: null,

  fetchRepos: async () => {
    set({ loading: true, error: null });
    try {
      const res = await api.get('/repositories/');
      set({ repositories: res.data, loading: false });
    } catch (err: any) {
      const msg = err.response?.data?.detail || 'Failed to fetch repositories.';
      set({ error: msg, loading: false });
    }
  },

  uploadRepo: async (file: File, customName) => {
    set({ loading: true, error: null });
    try {
      const formData = new FormData();
      formData.append('file', file);
      if (customName) {
        formData.append('name', customName);
      }

      const res = await api.post('/repositories/upload', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      
      // Append new repository and refresh list
      set((state) => ({
        repositories: [...state.repositories, res.data],
        loading: false,
        error: null,
      }));
      get().fetchRepos(); // Refresh to catch background task updates
      return true;
    } catch (err: any) {
      const msg = err.response?.data?.detail || 'Failed to upload ZIP repository.';
      set({ error: msg, loading: false });
      return false;
    }
  },

  importRepo: async (cloneUrl, customName) => {
    set({ loading: true, error: null });
    try {
      const payload: any = { clone_url: cloneUrl };
      if (customName) {
        payload.name = customName;
      }
      
      const res = await api.post('/repositories/import', payload);
      
      // Append new repository and refresh list
      set((state) => ({
        repositories: [...state.repositories, res.data],
        loading: false,
        error: null,
      }));
      get().fetchRepos(); // Refresh to catch background task updates
      return true;
    } catch (err: any) {
      const msg = err.response?.data?.detail || 'Failed to import remote repository.';
      set({ error: msg, loading: false });
      return false;
    }
  },

  deleteRepo: async (id) => {
    set({ loading: true, error: null });
    try {
      await api.delete(`/repositories/${id}`);
      set((state) => ({
        repositories: state.repositories.filter((r) => r.id !== id),
        loading: false,
        error: null,
      }));
      return true;
    } catch (err: any) {
      const msg = err.response?.data?.detail || 'Failed to delete repository.';
      set({ error: msg, loading: false });
      return false;
    }
  },

  clearError: () => set({ error: null })
}));
export default useRepoStore;
