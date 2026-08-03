import React, { useState } from 'react';
import { 
  Send, 
  Bot, 
  User, 
  Database, 
  Sparkles, 
  ExternalLink,
  ChevronDown,
  Layers,
  Laptop
} from 'lucide-react';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  sources?: { file: string; lines: string }[];
  model?: string;
}

export default function Chat() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: "1",
      role: "assistant",
      content: "Hello! I am your CodeCompass assistant. I've parsed your `e-commerce-api` repository. Ask me anything about its architecture, database design, or logical flows.",
      model: "Gemini 1.5 Flash"
    },
    {
      id: "2",
      role: "user",
      content: "How is user authentication set up in this repository?"
    },
    {
      id: "3",
      role: "assistant",
      content: "User authentication is implemented using **JWT (JSON Web Tokens)** with OAuth2 password flow in FastAPI.\n\nHere is how the flow is structured:\n1. The login endpoint in `backend/app/api/auth.py` receives user credentials and verifies the password hash via `bcrypt`.\n2. Upon validation, the server generates a token via the JWT creation service in `backend/app/core/security.py`.\n3. The token contains the user's UUID and email as sub claims, signed with the HMAC-SHA256 algorithm.\n\nHere is the core login router implementation:",
      sources: [
        { file: "backend/app/api/auth.py", lines: "L45-L68" },
        { file: "backend/app/core/security.py", lines: "L12-L35" }
      ],
      model: "Gemini 1.5 Flash"
    }
  ]);
  const [input, setInput] = useState("");
  const [model, setModel] = useState("gemini");
  const [activeRepo, setActiveRepo] = useState("e-commerce-api");

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userMsg: Message = { id: Date.now().toString(), role: 'user', content: input };
    setMessages(prev => [...prev, userMsg]);
    setInput("");

    // Simulate AI response
    setTimeout(() => {
      const aiMsg: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: `I analyzed your question about "${input}" within \`${activeRepo}\`. I see that the codebase utilizes standard patterns here. I can write tests or explain specific modules if you'd like.`,
        model: model === 'gemini' ? 'Gemini 1.5 Flash' : model === 'openai' ? 'GPT-4o' : 'Claude 3.5 Sonnet',
        sources: [
          { file: "backend/app/main.py", lines: "L1-L25" }
        ]
      };
      setMessages(prev => [...prev, aiMsg]);
    }, 1000);
  };

  return (
    <div className="flex flex-col h-[calc(100vh-10rem)] border border-border/60 rounded-xl overflow-hidden glass">
      {/* Top Chat Header */}
      <div className="border-b border-border/40 p-4 flex flex-wrap items-center justify-between gap-4 bg-secondary/20">
        <div className="flex items-center gap-3">
          <div className="bg-primary/10 rounded-lg p-2 text-primary">
            <Layers className="h-5 w-5" />
          </div>
          <div>
            <h3 className="font-semibold text-sm">Repository Chat</h3>
            <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
              <span>Active:</span>
              <span className="font-semibold text-foreground bg-secondary px-1.5 py-0.5 rounded">{activeRepo}</span>
            </div>
          </div>
        </div>

        {/* Configurations */}
        <div className="flex gap-2 text-xs">
          {/* Repo selector */}
          <div className="relative inline-flex items-center gap-1 border border-border bg-background rounded-lg px-2.5 py-1.5 hover:bg-accent cursor-pointer">
            <span>e-commerce-api</span>
            <ChevronDown className="h-3.5 w-3.5 text-muted-foreground" />
          </div>

          {/* Model selector */}
          <select 
            className="bg-background border border-border rounded-lg px-2 py-1.5 outline-none cursor-pointer"
            value={model}
            onChange={(e) => setModel(e.target.value)}
          >
            <option value="gemini">Gemini 1.5 Flash (Default)</option>
            <option value="openai">OpenAI GPT-4o</option>
            <option value="claude">Anthropic Claude 3.5</option>
          </select>
        </div>
      </div>

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {messages.map((msg) => {
          const isAi = msg.role === 'assistant';
          return (
            <div key={msg.id} className={`flex gap-4 max-w-3xl ${isAi ? '' : 'ml-auto flex-row-reverse'}`}>
              {/* Avatar */}
              <div className={`rounded-xl h-9 w-9 flex items-center justify-center shrink-0 border ${
                isAi ? 'bg-primary/10 text-primary border-primary/20' : 'bg-secondary text-foreground border-border'
              }`}>
                {isAi ? <Bot className="h-5 w-5" /> : <User className="h-5 w-5" />}
              </div>

              {/* Message Bubble */}
              <div className="space-y-2">
                <div className={`rounded-2xl px-4 py-3 text-sm leading-relaxed border ${
                  isAi 
                    ? 'bg-card/50 text-foreground border-border/40' 
                    : 'bg-primary text-primary-foreground border-primary'
                }`}>
                  <p className="whitespace-pre-line">{msg.content}</p>
                </div>

                {/* AI Metadata: Source and Model */}
                {isAi && (msg.sources || msg.model) && (
                  <div className="flex flex-wrap items-center gap-3 text-xs text-muted-foreground px-1">
                    {msg.model && (
                      <span className="inline-flex items-center gap-1 bg-secondary/60 px-2 py-0.5 rounded-full font-medium text-[10px]">
                        <Sparkles className="h-3 w-3 text-violet-500" /> {msg.model}
                      </span>
                    )}
                    
                    {msg.sources && msg.sources.map((src, i) => (
                      <span key={i} className="inline-flex items-center gap-1 hover:text-foreground cursor-pointer bg-secondary/40 px-2 py-0.5 rounded-full text-[10px]">
                        <Database className="h-3 w-3" /> {src.file} ({src.lines}) <ExternalLink className="h-2.5 w-2.5" />
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Input container */}
      <div className="border-t border-border/40 p-4 bg-secondary/10">
        <form onSubmit={handleSend} className="flex gap-2 bg-background border border-border rounded-xl p-1.5 focus-within:ring-2 focus-within:ring-primary/20 focus-within:border-primary transition-all">
          <input 
            type="text" 
            placeholder={`Ask a question about the active repository...`} 
            className="flex-1 bg-transparent border-0 outline-none px-3 py-2 text-sm"
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <button 
            type="submit" 
            className="bg-primary text-primary-foreground p-2 rounded-lg hover:opacity-90 transition-all flex items-center justify-center shadow-sm"
          >
            <Send className="h-4 w-4" />
          </button>
        </form>
      </div>
    </div>
  );
}
