import React from 'react';
import { 
  LayoutDashboard, 
  FolderGit2, 
  MessageSquareCode, 
  FileText, 
  Settings as SettingsIcon,
  Compass
} from 'lucide-react';

interface SidebarProps {
  currentTab: string;
  onChangeTab: (tab: string) => void;
}

export default function Sidebar({ currentTab, onChangeTab }: SidebarProps) {
  const menuItems = [
    { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
    { id: "repositories", label: "Repositories", icon: FolderGit2 },
    { id: "chat", label: "Repository Chat", icon: MessageSquareCode },
    { id: "reports", label: "Reports & Docs", icon: FileText },
    { id: "settings", label: "Settings", icon: SettingsIcon },
  ];

  return (
    <aside className="w-64 border-r border-border/40 bg-card/30 flex flex-col justify-between shrink-0 hidden md:flex">
      <div className="p-4 space-y-6">
        {/* Navigation list */}
        <div className="space-y-1">
          {menuItems.map((item) => {
            const Icon = item.icon;
            const active = currentTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => onChangeTab(item.id)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-semibold tracking-wide transition-all ${
                  active 
                    ? "bg-primary text-primary-foreground shadow-sm" 
                    : "text-muted-foreground hover:text-foreground hover:bg-accent"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Footer Info */}
      <div className="p-4 border-t border-border/40">
        <div className="rounded-xl bg-secondary/50 p-3 space-y-1 text-[11px] text-muted-foreground">
          <p className="font-semibold text-foreground flex items-center gap-1">
            <Compass className="h-3.5 w-3.5 text-primary" /> CodeCompass v1.0
          </p>
          <p>Local sandbox environment active.</p>
        </div>
      </div>
    </aside>
  );
}
