import React, { useState } from 'react';
import { Compass, Mail, Lock, Sparkles, Github, UserPlus, AlertCircle, RefreshCw } from 'lucide-react';
import useAuthStore from '../store/authStore';

export default function Login() {
  const [isSignUp, setIsSignUp] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const { login, registerUser, error, loading, clearError } = useAuthStore();

  const handleToggleMode = () => {
    setIsSignUp(!isSignUp);
    clearError();
    setSuccessMsg("");
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (isSignUp) {
      const ok = await registerUser(email, password, fullName);
      if (ok) {
        setSuccessMsg("Account created successfully! Please sign in.");
        setIsSignUp(false);
        setPassword("");
      }
    } else {
      await login(email, password);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-background px-4 relative overflow-hidden">
      {/* Decorative Blur Backgrounds */}
      <div className="absolute top-1/4 left-1/4 h-72 w-72 rounded-full bg-primary/10 blur-3xl"></div>
      <div className="absolute bottom-1/4 right-1/4 h-72 w-72 rounded-full bg-indigo-500/10 blur-3xl"></div>

      <div className="w-full max-w-md space-y-6 relative z-10">
        {/* Brand Header */}
        <div className="text-center space-y-2">
          <div className="inline-flex items-center justify-center rounded-2xl bg-primary/10 p-3.5 text-primary border border-primary/20">
            <Compass className="h-8 w-8 animate-pulse" />
          </div>
          <h2 className="text-3xl font-extrabold tracking-tight">CodeCompass AI</h2>
          <p className="text-sm text-muted-foreground">The intelligent repository-aware copilot and navigation suite.</p>
        </div>

        {/* Auth Card */}
        <div className="glass rounded-2xl p-8 border border-border/40 shadow-xl space-y-6">
          
          {/* Error Alert */}
          {error && (
            <div className="rounded-xl bg-destructive/10 border border-destructive/20 p-3 flex gap-2.5 items-start text-xs text-destructive-foreground">
              <AlertCircle className="h-4 w-4 shrink-0 text-destructive" />
              <p className="font-semibold">{error}</p>
            </div>
          )}

          {/* Success Alert */}
          {successMsg && (
            <div className="rounded-xl bg-green-500/10 border border-green-500/20 p-3 flex gap-2.5 items-start text-xs text-green-600">
              <p className="font-semibold">{successMsg}</p>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {/* Full Name Field (Sign Up Only) */}
            {isSignUp && (
              <div className="space-y-1">
                <label className="text-xs font-semibold text-muted-foreground">Full Name</label>
                <div className="relative flex items-center">
                  <UserPlus className="absolute left-3 h-4 w-4 text-muted-foreground" />
                  <input 
                    type="text" 
                    required
                    placeholder="John Doe" 
                    className="w-full bg-background border border-border rounded-xl pl-10 pr-4 py-2.5 text-sm outline-none focus:border-primary transition-all"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                  />
                </div>
              </div>
            )}

            {/* Email Field */}
            <div className="space-y-1">
              <label className="text-xs font-semibold text-muted-foreground">Email Address</label>
              <div className="relative flex items-center">
                <Mail className="absolute left-3 h-4 w-4 text-muted-foreground" />
                <input 
                  type="email" 
                  required
                  placeholder="name@company.com" 
                  className="w-full bg-background border border-border rounded-xl pl-10 pr-4 py-2.5 text-sm outline-none focus:border-primary transition-all"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </div>
            </div>

            {/* Password Field */}
            <div className="space-y-1">
              <div className="flex items-center justify-between">
                <label className="text-xs font-semibold text-muted-foreground">Password</label>
                {!isSignUp && <a href="#" className="text-xs text-primary hover:underline">Forgot password?</a>}
              </div>
              <div className="relative flex items-center">
                <Lock className="absolute left-3 h-4 w-4 text-muted-foreground" />
                <input 
                  type="password" 
                  required
                  placeholder="••••••••" 
                  className="w-full bg-background border border-border rounded-xl pl-10 pr-4 py-2.5 text-sm outline-none focus:border-primary transition-all"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </div>
            </div>

            {/* Submit Button */}
            <button 
              type="submit" 
              disabled={loading}
              className="w-full bg-primary text-primary-foreground py-2.5 rounded-xl text-sm font-semibold hover:opacity-95 transition-all shadow-sm flex items-center justify-center gap-1.5 disabled:opacity-70"
            >
              {loading ? (
                <RefreshCw className="h-4 w-4 animate-spin" />
              ) : (
                <>
                  {isSignUp ? "Create Account" : "Sign In"} 
                  <Sparkles className="h-4 w-4" />
                </>
              )}
            </button>
          </form>

          {/* Mode Switcher */}
          <div className="text-center text-xs">
            <button 
              type="button"
              onClick={handleToggleMode}
              className="text-primary font-semibold hover:underline"
            >
              {isSignUp ? "Already have an account? Sign In" : "Don't have an account? Sign Up"}
            </button>
          </div>

          <div className="relative flex py-2 items-center">
            <div className="flex-grow border-t border-border/60"></div>
            <span className="flex-shrink mx-4 text-muted-foreground text-xs font-medium">Or continue with</span>
            <div className="flex-grow border-t border-border/60"></div>
          </div>

          {/* Social Logins */}
          <div className="grid grid-cols-2 gap-2">
            <button 
              type="button"
              className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-border bg-background px-3 py-2.5 text-xs font-semibold hover:bg-accent transition-all"
            >
              <svg className="h-4 w-4" viewBox="0 0 24 24" fill="currentColor">
                <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/>
                <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
                <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z" fill="#FBBC05"/>
                <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z" fill="#EA4335"/>
              </svg>
              Google
            </button>
            <button 
              type="button"
              className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-border bg-background px-3 py-2.5 text-xs font-semibold hover:bg-accent transition-all"
            >
              <Github className="h-4 w-4" /> GitHub
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
