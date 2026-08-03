import React from 'react';
import { 
  FolderGit2, 
  Code2, 
  Database, 
  MessageSquare, 
  TrendingUp, 
  Clock, 
  Sparkles 
} from 'lucide-react';

export default function Dashboard() {
  const stats = [
    { name: "Total Repositories", value: "8", icon: FolderGit2, color: "text-blue-500 bg-blue-500/10" },
    { name: "Total Lines of Code", value: "142,394", icon: Code2, color: "text-green-500 bg-green-500/10" },
    { name: "Indexed Code Chunks", value: "32,910", icon: Database, color: "text-purple-500 bg-purple-500/10" },
    { name: "AI Chat Conversations", value: "48", icon: MessageSquare, color: "text-orange-500 bg-orange-500/10" },
  ];

  const recentActivity = [
    { repo: "e-commerce-api", action: "Parsed 142 files in Python", time: "10 mins ago", type: "parse" },
    { repo: "react-dashboard", action: "Cloned from github.com/user/react-dashboard", time: "1 hour ago", type: "clone" },
    { repo: "auth-service", action: "Generated API Documentation report", time: "2 hours ago", type: "report" },
    { repo: "vector-search", action: "Updated FAISS vector index (4,821 vectors)", time: "1 day ago", type: "vector" },
  ];

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-violet-600 to-indigo-600 p-8 text-white shadow-lg">
        <div className="absolute -right-10 -top-10 h-40 w-40 rounded-full bg-white/10 blur-2xl"></div>
        <div className="relative z-10 space-y-2">
          <div className="inline-flex items-center gap-1.5 rounded-full bg-white/20 px-3 py-1 text-sm font-medium backdrop-blur-md">
            <Sparkles className="h-4 w-4" /> Ready to explore
          </div>
          <h1 className="text-3xl md:text-4xl font-bold tracking-tight">Welcome to CodeCompass AI</h1>
          <p className="text-violet-100 max-w-xl">
            Navigate your project structures, extract dependency graphs, and talk to your codebases in real-time.
          </p>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat, i) => {
          const Icon = stat.icon;
          return (
            <div key={i} className="glass rounded-xl p-6 transition-all hover:scale-[1.02] hover:shadow-md">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-muted-foreground">{stat.name}</span>
                <div className={`rounded-lg p-2 ${stat.color}`}>
                  <Icon className="h-5 w-5" />
                </div>
              </div>
              <div className="mt-4 flex items-baseline gap-2">
                <span className="text-2xl font-bold">{stat.value}</span>
                <span className="flex items-center gap-0.5 text-xs font-medium text-green-600">
                  <TrendingUp className="h-3 w-3" /> +12%
                </span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Content Columns */}
      <div className="grid gap-6 md:grid-cols-3">
        {/* Recent Activity */}
        <div className="glass rounded-xl p-6 md:col-span-2 space-y-4">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Clock className="h-5 w-5 text-indigo-500" /> Recent Activities
          </h2>
          <div className="divide-y divide-border/40">
            {recentActivity.map((act, i) => (
              <div key={i} className="flex items-center justify-between py-3.5 first:pt-0 last:pb-0">
                <div className="space-y-1">
                  <p className="text-sm font-semibold">{act.repo}</p>
                  <p className="text-xs text-muted-foreground">{act.action}</p>
                </div>
                <span className="text-xs text-muted-foreground">{act.time}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Language Breakdown */}
        <div className="glass rounded-xl p-6 space-y-4">
          <h2 className="text-lg font-semibold">Language Breakdown</h2>
          <div className="space-y-3">
            {[
              { lang: "TypeScript", percent: 45, color: "bg-blue-500" },
              { lang: "Python", percent: 30, color: "bg-green-500" },
              { lang: "JavaScript", percent: 15, color: "bg-yellow-500" },
              { lang: "Rust", percent: 10, color: "bg-orange-500" },
            ].map((item, i) => (
              <div key={i} className="space-y-1.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-medium">{item.lang}</span>
                  <span className="text-muted-foreground">{item.percent}%</span>
                </div>
                <div className="h-2 w-full rounded-full bg-secondary overflow-hidden">
                  <div className={`h-full ${item.color}`} style={{ width: `${item.percent}%` }}></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
