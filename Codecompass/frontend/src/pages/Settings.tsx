import React, { useState } from 'react';
import { Save, Key, Shield, Sliders, Database } from 'lucide-react';

export default function Settings() {
  const [provider, setProvider] = useState("gemini");

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Settings</h1>
        <p className="text-sm text-muted-foreground">Configure AI engines, API key integrations, and developer preferences.</p>
      </div>

      <div className="glass rounded-xl p-6 space-y-6">
        {/* Model Engine Section */}
        <div className="space-y-4">
          <h3 className="text-sm font-semibold flex items-center gap-2 border-b border-border/40 pb-2">
            <Sliders className="h-4.5 w-4.5 text-primary" /> Core AI Model Configuration
          </h3>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-muted-foreground">Default LLM Provider</label>
              <select 
                className="w-full bg-background border border-border rounded-lg px-3 py-2 text-sm outline-none"
                value={provider}
                onChange={(e) => setProvider(e.target.value)}
              >
                <option value="gemini">Gemini (Recommended)</option>
                <option value="openai">OpenAI (GPT-4)</option>
                <option value="claude">Anthropic Claude</option>
              </select>
            </div>
          </div>
        </div>

        {/* API Credentials */}
        <div className="space-y-4">
          <h3 className="text-sm font-semibold flex items-center gap-2 border-b border-border/40 pb-2">
            <Key className="h-4.5 w-4.5 text-primary" /> API Key Integrations
          </h3>
          <div className="space-y-3">
            <div className="space-y-1">
              <label className="text-xs font-semibold text-muted-foreground">Gemini API Key</label>
              <input 
                type="password" 
                placeholder="AIzaSy..." 
                className="w-full bg-background border border-border rounded-lg px-3 py-2 text-sm outline-none" 
              />
            </div>
            <div className="space-y-1">
              <label className="text-xs font-semibold text-muted-foreground">OpenAI API Key</label>
              <input 
                type="password" 
                placeholder="sk-proj-..." 
                className="w-full bg-background border border-border rounded-lg px-3 py-2 text-sm outline-none" 
              />
            </div>
          </div>
        </div>

        {/* Database configurations */}
        <div className="space-y-4">
          <h3 className="text-sm font-semibold flex items-center gap-2 border-b border-border/40 pb-2">
            <Database className="h-4.5 w-4.5 text-primary" /> Supabase Storage Connection
          </h3>
          <div className="space-y-1">
            <label className="text-xs font-semibold text-muted-foreground">Postgres Connection string (DATABASE_URL)</label>
            <input 
              type="text" 
              placeholder="postgresql://postgres:password@aws.pooler.supabase.com:6543/postgres" 
              className="w-full bg-background border border-border rounded-lg px-3 py-2 text-sm outline-none" 
            />
          </div>
        </div>

        {/* Action Button */}
        <div className="pt-4 flex justify-end">
          <button className="inline-flex items-center gap-1.5 bg-primary text-primary-foreground px-4 py-2 rounded-lg text-xs font-semibold hover:opacity-90 transition-all shadow-sm">
            <Save className="h-4 w-4" /> Save Configuration
          </button>
        </div>
      </div>
    </div>
  );
}
