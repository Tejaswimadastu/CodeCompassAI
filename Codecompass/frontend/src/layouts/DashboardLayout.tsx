import React, { useState, useEffect } from 'react';
import Navbar from '../components/Navbar';
import Sidebar from '../components/Sidebar';

interface DashboardLayoutProps {
  children: React.ReactNode;
  currentTab: string;
  onChangeTab: (tab: string) => void;
  onLogout: () => void;
}

export default function DashboardLayout({ children, currentTab, onChangeTab, onLogout }: DashboardLayoutProps) {
  const [darkMode, setDarkMode] = useState(true); // Default to sleek dark mode

  // Apply dark mode class to root HTML tag
  useEffect(() => {
    const root = window.document.documentElement;
    if (darkMode) {
      root.classList.add('dark');
    } else {
      root.classList.remove('dark');
    }
  }, [darkMode]);

  const toggleTheme = () => setDarkMode(!darkMode);

  return (
    <div className="min-h-screen flex flex-col bg-background text-foreground transition-all duration-200">
      {/* Navbar */}
      <Navbar 
        darkMode={darkMode} 
        onToggleTheme={toggleTheme} 
        onLogout={onLogout} 
      />

      {/* Main Body */}
      <div className="flex-1 flex overflow-hidden">
        {/* Sidebar */}
        <Sidebar currentTab={currentTab} onChangeTab={onChangeTab} />

        {/* Content Pane */}
        <main className="flex-1 overflow-y-auto p-6 md:p-8 bg-background">
          <div className="max-w-7xl mx-auto">
            {children}
          </div>
        </main>
      </div>

      {/* Mobile Bottom Navigation (for smaller screens) */}
      <div className="md:hidden border-t border-border/40 bg-card/60 backdrop-blur-md grid grid-cols-5 p-2 gap-1 text-[10px] text-center sticky bottom-0 z-40">
        {[
          { id: "dashboard", label: "Home" },
          { id: "repositories", label: "Repos" },
          { id: "chat", label: "Chat" },
          { id: "reports", label: "Reports" },
          { id: "settings", label: "Settings" }
        ].map((item) => {
          const active = currentTab === item.id;
          return (
            <button 
              key={item.id}
              onClick={() => onChangeTab(item.id)}
              className={`py-1 rounded-lg font-semibold ${active ? 'text-primary' : 'text-muted-foreground'}`}
            >
              {item.label}
            </button>
          );
        })}
      </div>
    </div>
  );
}
