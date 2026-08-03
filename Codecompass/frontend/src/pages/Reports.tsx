import React from 'react';
import { 
  FileText, 
  Download, 
  Eye, 
  Sparkles, 
  TrendingUp, 
  AlertTriangle,
  FolderOpen
} from 'lucide-react';

export default function Reports() {
  const reports = [
    { id: "1", title: "API Reference Documentation", category: "API", date: "Aug 01, 2026", status: "compiled", type: "markdown", pages: "15 pages" },
    { id: "2", title: "System Architecture & Flow Analysis", category: "Architecture", date: "Aug 01, 2026", status: "compiled", type: "pdf", pages: "24 pages" },
    { id: "3", title: "Business Logic Walkthrough & Flows", category: "Developer Guide", date: "Jul 31, 2026", status: "compiled", type: "html", pages: "18 pages" },
    { id: "4", title: "Static Code Security Scanner Results", category: "Security", date: "Jul 28, 2026", status: "compiled", type: "pdf", pages: "5 pages" },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Reports & Docs</h1>
          <p className="text-sm text-muted-foreground">Access and download AI-generated code documentation and quality summaries.</p>
        </div>
        <button className="inline-flex items-center gap-1.5 rounded-lg bg-primary text-primary-foreground px-3 py-2 text-xs font-semibold hover:opacity-90 transition-all shadow-sm">
          <Sparkles className="h-4 w-4" /> Generate Report
        </button>
      </div>

      {/* Grid of Report Cards */}
      <div className="grid gap-4 md:grid-cols-2">
        {reports.map((report) => (
          <div key={report.id} className="glass rounded-xl p-5 hover:border-primary/20 transition-all space-y-4 flex flex-col justify-between">
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-semibold text-primary uppercase bg-primary/10 px-2 py-0.5 rounded-full">
                  {report.category}
                </span>
                <span className="text-xs text-muted-foreground">{report.date}</span>
              </div>
              <h3 className="font-semibold text-sm leading-snug">{report.title}</h3>
              <p className="text-xs text-muted-foreground">Contains compiled breakdowns, dependency trees, and developer guidelines ({report.pages}).</p>
            </div>

            <div className="flex items-center justify-between pt-3 border-t border-border/40">
              <span className="text-xs font-medium text-muted-foreground uppercase">Format: <span className="font-bold text-foreground">{report.type}</span></span>
              <div className="flex gap-1.5">
                <button className="inline-flex items-center gap-1 border border-border bg-background px-2.5 py-1.5 rounded-lg text-xs hover:bg-accent transition-all font-semibold">
                  <Eye className="h-3.5 w-3.5" /> View
                </button>
                <button className="inline-flex items-center gap-1 bg-primary text-primary-foreground px-2.5 py-1.5 rounded-lg text-xs hover:opacity-90 transition-all font-semibold">
                  <Download className="h-3.5 w-3.5" /> Download
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
