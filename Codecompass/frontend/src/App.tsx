import React, { useState, useEffect } from 'react';
import { Compass } from 'lucide-react';
import useAuthStore from './store/authStore';
import Login from './pages/Login';
import DashboardLayout from './layouts/DashboardLayout';
import Dashboard from './pages/Dashboard';
import Repositories from './pages/Repositories';
import Chat from './pages/Chat';
import Reports from './pages/Reports';
import Settings from './pages/Settings';

export default function App() {
  const { isAuthenticated, checkAuth, logout, loading } = useAuthStore();
  const [currentTab, setCurrentTab] = useState("dashboard");

  // Verify auth tokens on startup
  useEffect(() => {
    checkAuth();
  }, [checkAuth]);

  // Loading page spinner
  if (loading && !isAuthenticated) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <div className="flex flex-col items-center gap-3">
          <Compass className="h-8 w-8 animate-spin text-primary" />
          <p className="text-xs text-muted-foreground">Checking active session...</p>
        </div>
      </div>
    );
  }

  // If not logged in, render authentication view
  if (!isAuthenticated) {
    return <Login />;
  }

  // Dashboard content renderer based on active menu option
  return (
    <DashboardLayout 
      currentTab={currentTab} 
      onChangeTab={setCurrentTab} 
      onLogout={logout}
    >
      {currentTab === "dashboard" && <Dashboard />}
      {currentTab === "repositories" && <Repositories />}
      {currentTab === "chat" && <Chat />}
      {currentTab === "reports" && <Reports />}
      {currentTab === "settings" && <Settings />}
    </DashboardLayout>
  );
}
