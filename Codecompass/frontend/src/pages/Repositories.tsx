import React, { useState, useEffect, useRef } from 'react';
import { 
  FolderGit2, 
  Search, 
  Plus, 
  Github, 
  FileArchive, 
  Trash2, 
  ExternalLink,
  RefreshCw,
  CheckCircle2,
  AlertCircle,
  X,
  ArrowUpDown,
  Calendar,
  Layers,
  HardDrive
} from 'lucide-react';
import useRepoStore from '../store/repoStore';

export default function Repositories() {
  const { 
    repositories, 
    loading, 
    error, 
    fetchRepos, 
    uploadRepo, 
    importRepo, 
    deleteRepo, 
    clearError 
  } = useRepoStore();

  const [search, setSearch] = useState("");
  const [sortBy, setSortBy] = useState<"name" | "date" | "size" | "files">("date");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc");
  
  // Modals state
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [showImportModal, setShowImportModal] = useState(false);
  
  // Form states
  const [customName, setCustomName] = useState("");
  const [cloneUrl, setCloneUrl] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Initial fetch
  useEffect(() => {
    fetchRepos();
  }, [fetchRepos]);

  // Dynamic Poller: If any repo is processing (cloning or uploading), check status every 4 seconds
  useEffect(() => {
    const hasActiveTasks = repositories.some(r => r.status === "uploading" || r.status === "cloning" || r.status === "parsing");
    if (!hasActiveTasks) return;

    const interval = setInterval(() => {
      fetchRepos();
    }, 4000);

    return () => clearInterval(interval);
  }, [repositories, fetchRepos]);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setSelectedFile(file);
      // Autofill name if empty
      if (!customName) {
        setCustomName(file.name.replace(/\.zip$/i, ''));
      }
    }
  };

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;
    const ok = await uploadRepo(selectedFile, customName);
    if (ok) {
      setShowUploadModal(false);
      setSelectedFile(null);
      setCustomName("");
    }
  };

  const handleImportSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!cloneUrl) return;
    const ok = await importRepo(cloneUrl, customName);
    if (ok) {
      setShowImportModal(false);
      setCloneUrl("");
      setCustomName("");
    }
  };

  const handleDelete = async (id: string, name: string) => {
    if (window.confirm(`Are you sure you want to delete repository "${name}"? This will erase all database indices and code chunks.`)) {
      await deleteRepo(id);
    }
  };

  // Helper to format bytes
  const formatBytes = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  // Search and Sort Filter Logic
  const filtered = repositories.filter(r => r.name.toLowerCase().includes(search.toLowerCase()));

  const sorted = [...filtered].sort((a, b) => {
    let fieldA: any = a.name;
    let fieldB: any = b.name;

    if (sortBy === "date") {
      fieldA = new Date(a.created_at).getTime();
      fieldB = new Date(b.created_at).getTime();
    } else if (sortBy === "size") {
      fieldA = a.size_bytes;
      fieldB = b.size_bytes;
    } else if (sortBy === "files") {
      fieldA = a.file_count;
      fieldB = b.file_count;
    }

    if (fieldA < fieldB) return sortOrder === "asc" ? -1 : 1;
    if (fieldA > fieldB) return sortOrder === "asc" ? 1 : -1;
    return 0;
  });

  const toggleSort = (type: typeof sortBy) => {
    if (sortBy === type) {
      setSortOrder(sortOrder === "asc" ? "desc" : "asc");
    } else {
      setSortBy(type);
      setSortOrder("desc");
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Repositories</h1>
          <p className="text-sm text-muted-foreground">Import and manage codebases linked to your account.</p>
        </div>
        
        {/* Import actions */}
        <div className="flex gap-2">
          <button 
            onClick={() => { setShowUploadModal(true); clearError(); }}
            className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-background px-3, py-2 px-4 text-xs font-semibold hover:bg-accent hover:text-accent-foreground transition-all shadow-sm"
          >
            <FileArchive className="h-4 w-4 text-primary" /> Upload ZIP
          </button>
          <button 
            onClick={() => { setShowImportModal(true); clearError(); }}
            className="inline-flex items-center gap-1.5 rounded-lg bg-primary text-primary-foreground px-4 py-2 text-xs font-semibold hover:opacity-90 transition-all shadow-sm"
          >
            <Plus className="h-4 w-4" /> Import GitHub
          </button>
        </div>
      </div>

      {/* Global Error Banner */}
      {error && (
        <div className="rounded-xl bg-destructive/10 border border-destructive/20 p-3.5 flex gap-2.5 items-start text-xs text-destructive-foreground">
          <AlertCircle className="h-4 w-4 shrink-0 text-destructive" />
          <div className="flex-1 flex justify-between items-start">
            <p className="font-semibold">{error}</p>
            <button onClick={clearError} className="p-0.5 hover:bg-destructive/10 rounded">
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      )}

      {/* Filter and Search Bar */}
      <div className="flex flex-col sm:flex-row gap-3 items-stretch sm:items-center justify-between">
        <div className="flex items-center gap-2 max-w-sm w-full glass rounded-lg px-3 py-2">
          <Search className="h-4 w-4 text-muted-foreground" />
          <input 
            type="text" 
            placeholder="Search repositories..." 
            className="bg-transparent border-0 outline-none text-sm w-full"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        {/* Sort Controls */}
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
          <span className="font-medium">Sort by:</span>
          <button 
            onClick={() => toggleSort("name")}
            className={`px-2.5 py-1 rounded-lg border transition-all ${sortBy === "name" ? "border-primary text-foreground bg-primary/5" : "border-border hover:bg-accent"}`}
          >
            Name {sortBy === "name" && (sortOrder === "asc" ? "▲" : "▼")}
          </button>
          <button 
            onClick={() => toggleSort("date")}
            className={`px-2.5 py-1 rounded-lg border transition-all ${sortBy === "date" ? "border-primary text-foreground bg-primary/5" : "border-border hover:bg-accent"}`}
          >
            Date {sortBy === "date" && (sortOrder === "asc" ? "▲" : "▼")}
          </button>
          <button 
            onClick={() => toggleSort("size")}
            className={`px-2.5 py-1 rounded-lg border transition-all ${sortBy === "size" ? "border-primary text-foreground bg-primary/5" : "border-border hover:bg-accent"}`}
          >
            Size {sortBy === "size" && (sortOrder === "asc" ? "▲" : "▼")}
          </button>
          <button 
            onClick={() => toggleSort("files")}
            className={`px-2.5 py-1 rounded-lg border transition-all ${sortBy === "files" ? "border-primary text-foreground bg-primary/5" : "border-border hover:bg-accent"}`}
          >
            Files {sortBy === "files" && (sortOrder === "asc" ? "▲" : "▼")}
          </button>
        </div>
      </div>

      {/* Grid List */}
      {loading && repositories.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-20 text-muted-foreground gap-2">
          <RefreshCw className="h-8 w-8 animate-spin text-primary" />
          <p className="text-xs">Loading repositories...</p>
        </div>
      ) : sorted.length === 0 ? (
        <div className="rounded-xl border border-dashed border-border/60 p-20 text-center space-y-3 glass">
          <div className="mx-auto rounded-full bg-secondary/50 p-4 h-12 w-12 flex items-center justify-center text-muted-foreground">
            <FolderGit2 className="h-6 w-6" />
          </div>
          <div>
            <h3 className="font-semibold text-sm">No repositories found</h3>
            <p className="text-xs text-muted-foreground mt-1 max-w-sm mx-auto">
              {search ? "No repositories match your current filter query." : "Click Upload ZIP or Import GitHub above to link your first repository."}
            </p>
          </div>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {sorted.map((repo) => (
            <div key={repo.id} className="glass rounded-xl p-5 flex flex-col justify-between hover:border-primary/20 transition-all">
              <div className="space-y-3.5">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2.5 min-w-0">
                    <div className="rounded-lg bg-primary/10 p-2 text-primary shrink-0">
                      <FolderGit2 className="h-5 w-5" />
                    </div>
                    <div className="min-w-0">
                      <h3 className="font-semibold text-sm leading-none truncate">{repo.name}</h3>
                      <span className="text-[10px] text-muted-foreground truncate block mt-1">
                        {repo.clone_url ? "GitHub" : "Local Upload"}
                      </span>
                    </div>
                  </div>
                  
                  {/* Status badges */}
                  {repo.status === "ready" && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-green-500/10 px-2 py-0.5 text-[10px] font-semibold text-green-600">
                      <CheckCircle2 className="h-3 w-3" /> Ready
                    </span>
                  )}
                  {(repo.status === "uploading" || repo.status === "cloning" || repo.status === "parsing") && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-yellow-500/10 px-2 py-0.5 text-[10px] font-semibold text-yellow-600">
                      <RefreshCw className="h-3 w-3 animate-spin" /> {repo.status}
                    </span>
                  )}
                  {repo.status === "error" && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-red-500/10 px-2 py-0.5 text-[10px] font-semibold text-red-600">
                      <AlertCircle className="h-3 w-3" /> Error
                    </span>
                  )}
                </div>

                {/* Repo Details */}
                <div className="grid grid-cols-3 gap-1 text-center bg-secondary/30 rounded-lg p-2.5 text-xs border border-border/20">
                  <div>
                    <p className="text-[9px] text-muted-foreground font-semibold uppercase flex items-center justify-center gap-0.5"><Layers className="h-2.5 w-2.5" /> Lang</p>
                    <p className="font-bold text-foreground truncate mt-0.5">{repo.primary_language || 'N/A'}</p>
                  </div>
                  <div>
                    <p className="text-[9px] text-muted-foreground font-semibold uppercase flex items-center justify-center gap-0.5"><HardDrive className="h-2.5 w-2.5" /> Size</p>
                    <p className="font-bold text-foreground truncate mt-0.5">{formatBytes(repo.size_bytes)}</p>
                  </div>
                  <div>
                    <p className="text-[9px] text-muted-foreground font-semibold uppercase flex items-center justify-center gap-0.5"><Calendar className="h-2.5 w-2.5" /> Files</p>
                    <p className="font-bold text-foreground truncate mt-0.5">{repo.file_count}</p>
                  </div>
                </div>
              </div>

              {/* Actions Footer */}
              <div className="mt-5 pt-3 border-t border-border/30 flex justify-between items-center">
                <span className="text-[10px] text-muted-foreground">
                  Added: {new Date(repo.created_at).toLocaleDateString()}
                </span>
                <div className="flex gap-1.5">
                  <button 
                    onClick={() => handleDelete(repo.id, repo.name)}
                    className="p-1.5 rounded-md hover:bg-destructive/10 hover:text-destructive text-muted-foreground transition-all"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                  {repo.clone_url && (
                    <a 
                      href={repo.clone_url} 
                      target="_blank" 
                      rel="noreferrer"
                      className="p-1.5 rounded-md hover:bg-secondary text-muted-foreground hover:text-foreground transition-all"
                    >
                      <ExternalLink className="h-4 w-4" />
                    </a>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Upload ZIP Modal */}
      {showUploadModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-background/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md glass rounded-2xl p-6 border border-border shadow-2xl relative space-y-4">
            <button 
              onClick={() => setShowUploadModal(false)}
              className="absolute top-4 right-4 p-1 hover:bg-secondary rounded-lg text-muted-foreground"
            >
              <X className="h-4 w-4" />
            </button>
            <div>
              <h3 className="font-bold text-base">Upload ZIP Codebase</h3>
              <p className="text-xs text-muted-foreground mt-0.5">Choose a ZIP archive containing your project files.</p>
            </div>
            
            <form onSubmit={handleUploadSubmit} className="space-y-4">
              <div className="space-y-1">
                <label className="text-xs font-semibold text-muted-foreground">Repository Display Name</label>
                <input 
                  type="text" 
                  required
                  placeholder="e-commerce-api" 
                  className="w-full bg-background border border-border rounded-xl px-3 py-2 text-sm outline-none focus:border-primary transition-all"
                  value={customName}
                  onChange={(e) => setCustomName(e.target.value)}
                />
              </div>

              <div className="space-y-2">
                <label className="text-xs font-semibold text-muted-foreground block">Select file (.zip)</label>
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className="w-full flex flex-col items-center justify-center border-2 border-dashed border-border rounded-xl p-6 text-center hover:border-primary hover:bg-primary/5 transition-all text-xs font-medium gap-1.5 cursor-pointer"
                >
                  <FileArchive className="h-7 w-7 text-primary" />
                  {selectedFile ? (
                    <span className="text-foreground font-semibold">{selectedFile.name} ({(selectedFile.size / 1024 / 1024).toFixed(2)} MB)</span>
                  ) : (
                    <span>Click to browse and choose files</span>
                  )}
                </button>
                <input 
                  type="file" 
                  ref={fileInputRef} 
                  accept=".zip" 
                  className="hidden" 
                  onChange={handleFileChange}
                />
              </div>

              <button
                type="submit"
                disabled={loading || !selectedFile}
                className="w-full bg-primary text-primary-foreground py-2.5 rounded-xl text-xs font-semibold hover:opacity-90 transition-all flex items-center justify-center gap-1.5 disabled:opacity-75 disabled:cursor-not-allowed"
              >
                {loading ? <RefreshCw className="h-4 w-4 animate-spin" /> : "Upload and Parse"}
              </button>
            </form>
          </div>
        </div>
      )}

      {/* Import Remote Git Modal */}
      {showImportModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-background/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md glass rounded-2xl p-6 border border-border shadow-2xl relative space-y-4">
            <button 
              onClick={() => setShowImportModal(false)}
              className="absolute top-4 right-4 p-1 hover:bg-secondary rounded-lg text-muted-foreground"
            >
              <X className="h-4 w-4" />
            </button>
            <div>
              <h3 className="font-bold text-base">Import from GitHub</h3>
              <p className="text-xs text-muted-foreground mt-0.5">Clones the latest branch using shallow depth settings.</p>
            </div>
            
            <form onSubmit={handleImportSubmit} className="space-y-4">
              <div className="space-y-1">
                <label className="text-xs font-semibold text-muted-foreground">Clone URL (HTTPS)</label>
                <div className="relative flex items-center">
                  <Github className="absolute left-3 h-4 w-4 text-muted-foreground" />
                  <input 
                    type="url" 
                    required
                    placeholder="https://github.com/username/repository.git" 
                    className="w-full bg-background border border-border rounded-xl pl-10 pr-4 py-2.5 text-sm outline-none focus:border-primary transition-all"
                    value={cloneUrl}
                    onChange={(e) => setCloneUrl(e.target.value)}
                  />
                </div>
              </div>

              <div className="space-y-1">
                <label className="text-xs font-semibold text-muted-foreground">Display Name (Optional)</label>
                <input 
                  type="text" 
                  placeholder="Leave blank to use repo name" 
                  className="w-full bg-background border border-border rounded-xl px-3 py-2.5 text-sm outline-none focus:border-primary transition-all"
                  value={customName}
                  onChange={(e) => setCustomName(e.target.value)}
                />
              </div>

              <button
                type="submit"
                disabled={loading || !cloneUrl}
                className="w-full bg-primary text-primary-foreground py-2.5 rounded-xl text-xs font-semibold hover:opacity-90 transition-all flex items-center justify-center gap-1.5 disabled:opacity-75 disabled:cursor-not-allowed"
              >
                {loading ? <RefreshCw className="h-4 w-4 animate-spin" /> : "Clone and Index"}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
