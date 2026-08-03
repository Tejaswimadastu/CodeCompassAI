import React from 'react';
import { Compass, Moon, Sun, Bell, User, LogOut } from 'lucide-react';

interface NavbarProps {
  darkMode: boolean;
  onToggleTheme: () => void;
  onLogout: () => void;
}

export default function Navbar({ darkMode, onToggleTheme, onLogout }: NavbarProps) {
  return (
    <header className="border-b border-border/40 h-16 flex items-center justify-between px-6 bg-card/50 backdrop-blur-md sticky top-0 z-40">
      {/* Brand logo */}
      <div className="flex items-center gap-2.5">
        <div className="bg-primary rounded-xl p-2 text-primary-foreground shadow-sm">
          <Compass className="h-5 w-5" />
        </div>
        <span className="font-extrabold text-lg tracking-tight bg-gradient-to-r from-foreground to-foreground/75 bg-clip-text text-transparent">
          CodeCompass <span className="text-primary font-bold">AI</span>
        </span>
      </div>

      {/* Right controls */}
      <div className="flex items-center gap-3">
        {/* Connection status */}
        <span className="hidden sm:inline-flex items-center gap-1.5 rounded-full bg-green-500/10 px-2.5 py-1 text-xs font-semibold text-green-600">
          <span className="h-1.5 w-1.5 rounded-full bg-green-500 animate-pulse"></span>
          API Online
        </span>

        {/* Theme toggle */}
        <button 
          onClick={onToggleTheme}
          className="p-2 rounded-lg border border-border bg-background text-muted-foreground hover:text-foreground hover:bg-accent transition-all"
        >
          {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </button>

        {/* Notifications */}
        <button className="p-2 rounded-lg border border-border bg-background text-muted-foreground hover:text-foreground hover:bg-accent transition-all relative">
          <Bell className="h-4 w-4" />
          <span className="absolute top-1.5 right-1.5 h-2 w-2 rounded-full bg-primary"></span>
        </button>

        {/* Profile Avatar / Logout */}
        <div className="h-px w-6 bg-border rotate-90 hidden sm:block"></div>

        <button 
          onClick={onLogout}
          className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-background px-3 py-2 text-xs font-semibold text-muted-foreground hover:text-destructive hover:border-destructive/30 hover:bg-destructive/5 transition-all"
        >
          <LogOut className="h-3.5 w-3.5" /> <span className="hidden sm:inline">Logout</span>
        </button>
      </div>
    </header>
  );
}
