import React, { useState, useEffect, useRef } from 'react';
import { 
  MessageSquare, Plus, Trash2, Shield, AlertCircle, 
  Send, Sparkles, Code, Play, Check, Copy, ExternalLink,
  Layers, RefreshCw, X, Server, Database, Terminal
} from 'lucide-react';
import { api } from './services/api';
import type { ChatSession, ChatMessage, Artifact, HealthStatus } from './types';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

export default function App() {
  // State
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [activeModel, setActiveModel] = useState('gpt-4o');
  const [activeRoute, setActiveRoute] = useState<string | null>(null);
  const [health, setHealth] = useState<HealthStatus>({
    status: 'offline',
    database: 'checking',
    vector_db: 'checking',
    ollama: 'checking'
  });
  
  // Artifact State
  const [activeArtifact, setActiveArtifact] = useState<Omit<Artifact, 'id' | 'created_at'> | null>(null);
  const [artifactTab, setArtifactTab] = useState<'preview' | 'code'>('preview');
  const [copiedCode, setCopiedCode] = useState(false);
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const [systemError, setSystemError] = useState<string | null>(null);

  // Refs
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Load Sessions and Settings on mount
  useEffect(() => {
    fetchHealth();
    fetchSessions();
    fetchSettings();
    
    // Poll health check every 10 seconds
    const interval = setInterval(fetchHealth, 10000);
    return () => clearInterval(interval);
  }, []);

  // Fetch messages when active session changes
  useEffect(() => {
    if (activeSessionId) {
      fetchMessages(activeSessionId);
      setActiveRoute(null);
      // Don't auto-close artifact unless there isn't one
      fetchArtifacts(activeSessionId);
    } else {
      setMessages([]);
      setActiveArtifact(null);
    }
  }, [activeSessionId]);

  // Scroll to bottom on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    
    // Scan last message for active artifact
    if (messages.length > 0) {
      const lastMsg = messages[messages.length - 1];
      if (lastMsg.role === 'assistant') {
        const extracted = parseArtifactFromText(lastMsg.content);
        if (extracted) {
          setActiveArtifact(extracted);
        }
      }
    }
  }, [messages]);

  const fetchHealth = async () => {
    try {
      const status = await api.getHealth();
      setHealth(status);
      setSystemError(null);
    } catch (err) {
      setHealth({
        status: 'offline',
        database: 'offline',
        vector_db: 'offline',
        ollama: 'offline'
      });
      setSystemError('Failed to connect to backend server. Make sure the FastAPI service is running on http://localhost:8080');
    }
  };

  const fetchSessions = async () => {
    try {
      const data = await api.getSessions();
      setSessions(data);
      if (data.length > 0 && !activeSessionId) {
        setActiveSessionId(data[0].id);
      }
    } catch (err) {
      console.error('Error fetching sessions:', err);
    }
  };

  const fetchSettings = async () => {
    try {
      const settings = await api.getSettings();
      setActiveModel(settings.model);
    } catch (err) {
      console.error('Error fetching settings:', err);
    }
  };

  const fetchMessages = async (id: string) => {
    try {
      const history = await api.getMessages(id);
      setMessages(history);
    } catch (err) {
      console.error('Error fetching messages:', err);
    }
  };

  const fetchArtifacts = async (id: string) => {
    try {
      const artifactsList = await api.getArtifacts(id);
      if (artifactsList.length > 0) {
        const lastArt = artifactsList[artifactsList.length - 1];
        setActiveArtifact({
          identifier: lastArt.identifier,
          type: lastArt.type,
          title: lastArt.title,
          content: lastArt.content
        });
      } else {
        setActiveArtifact(null);
      }
    } catch (err) {
      console.error('Error fetching artifacts:', err);
    }
  };

  // Helper: Parses <lenny-artifact> tags in text stream
  const parseArtifactFromText = (text: string) => {
    const pattern = /<lenny-artifact\s+identifier="([^"]+)"\s+type="([^"]+)"\s+title="([^"]+)"[^>]*>([\s\S]*?)(?:<\/lenny-artifact>|$)/;
    const match = text.match(pattern);
    if (match) {
      return {
        identifier: match[1].trim(),
        type: match[2].trim() as any,
        title: match[3].trim(),
        content: match[4].trim()
      };
    }
    return null;
  };

  // Clean the artifact tags from message bubbles for cleaner UI display
  const removeArtifactTags = (text: string): string => {
    const pattern = /<lenny-artifact\s+identifier="([^"]+)"\s+type="([^"]+)"\s+title="([^"]+)"[^>]*>([\s\S]*?)(?:<\/lenny-artifact>|$)/g;
    return text.replace(pattern, '').trim();
  };

  const handleCreateSession = async () => {
    try {
      const newSession = await api.createSession('New Chat');
      setSessions([newSession, ...sessions]);
      setActiveSessionId(newSession.id);
    } catch (err) {
      console.error('Failed to create new session:', err);
    }
  };

  const handleDeleteSession = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await api.deleteSession(id);
      const updated = sessions.filter(s => s.id !== id);
      setSessions(updated);
      if (activeSessionId === id) {
        setActiveSessionId(updated.length > 0 ? updated[0].id : null);
      }
    } catch (err) {
      console.error('Failed to delete session:', err);
    }
  };

  const handleModelChange = async (model: string) => {
    setActiveModel(model);
    try {
      await api.updateModelSetting(model);
    } catch (err) {
      console.error('Failed to save model setting:', err);
    }
  };

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputMessage.trim() || !activeSessionId || isLoading) return;

    const userText = inputMessage;
    setInputMessage('');
    setIsLoading(true);
    setActiveRoute(null);

    // Append user message immediately
    const tempUserMsg: ChatMessage = {
      id: Math.random().toString(),
      role: 'user',
      content: userText,
      created_at: new Date().toISOString()
    };
    
    // Append assistant temporary message
    const tempAssistantMsg: ChatMessage = {
      id: 'assistant-temp',
      role: 'assistant',
      content: '',
      created_at: new Date().toISOString()
    };

    setMessages(prev => [...prev, tempUserMsg, tempAssistantMsg]);

    let assistantText = '';
    
    await api.streamChat(
      activeSessionId,
      userText,
      (token) => {
        assistantText += token;
        setMessages(prev => prev.map(m => {
          if (m.id === 'assistant-temp') {
            return { ...m, content: assistantText };
          }
          return m;
        }));
      },
      (route) => {
        setActiveRoute(route);
      },
      (err) => {
        console.error('Stream failure:', err);
        setMessages(prev => prev.map(m => {
          if (m.id === 'assistant-temp') {
            return { 
              ...m, 
              content: assistantText + `\n\n[Network Connection Failed: Make sure backend is running. Details: ${err.message || err}]` 
            };
          }
          return m;
        }));
        setIsLoading(false);
      }
    );

    setIsLoading(false);
    // Reload history to get proper database UUIDs and values
    fetchMessages(activeSessionId);
    fetchSessions();
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedCode(true);
    setTimeout(() => setCopiedCode(false), 2000);
  };

  // Quick prompt templates
  const handleQuickPrompt = (prompt: string) => {
    setInputMessage(prompt);
  };

  // Dynamic Route Badges
  const renderRouteBadge = (route: string | null) => {
    if (!route) return null;
    
    let text = 'General Assistant';
    let icon = <Sparkles className="w-3.5 h-3.5 mr-1 text-violet-400" />;
    let colors = 'bg-violet-950/40 border-violet-800 text-violet-300';

    if (route === 'TRANSCRIPT_QA') {
      text = 'Podcast Transcript Search Active';
      icon = <Database className="w-3.5 h-3.5 mr-1 text-emerald-400" />;
      colors = 'bg-emerald-950/40 border-emerald-800 text-emerald-300';
    } else if (route === 'SHIP30_ESSAY') {
      text = 'Ship30 Newsletter Essay Writer';
      icon = <Terminal className="w-3.5 h-3.5 mr-1 text-amber-400" />;
      colors = 'bg-amber-950/40 border-amber-800 text-amber-300';
    } else if (route === 'ARTIFACT_GEN') {
      text = 'Interactive Code Generation';
      icon = <Code className="w-3.5 h-3.5 mr-1 text-sky-400" />;
      colors = 'bg-sky-950/40 border-sky-800 text-sky-300';
    }

    return (
      <span className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold border ${colors}`}>
        {icon}
        {text}
      </span>
    );
  };

  return (
    <div className="flex h-screen w-screen bg-slate-950 text-slate-100 overflow-hidden font-sans">
      {/* Sidebar */}
      {isSidebarOpen && (
        <aside className="w-[280px] bg-slate-900 border-r border-slate-800 flex flex-col z-20 transition-all duration-300 shrink-0">
          {/* Header */}
          <div className="p-4 border-b border-slate-800 flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <Sparkles className="w-5 h-5 text-violet-500" />
              <h1 className="font-extrabold text-lg bg-gradient-to-r from-white to-violet-400 bg-clip-text text-transparent font-display tracking-tight">
                Lenny Assistant
              </h1>
            </div>
            <button 
              onClick={() => setIsSidebarOpen(false)}
              className="p-1 hover:bg-slate-800 rounded text-slate-400 hover:text-white"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          {/* New Chat Button */}
          <div className="p-3">
            <button 
              onClick={handleCreateSession}
              className="w-full flex items-center justify-center space-x-2 py-2.5 px-4 bg-gradient-to-r from-violet-600 to-indigo-600 hover:from-violet-500 hover:to-indigo-500 active:scale-[0.98] rounded-xl text-white font-semibold shadow-lg shadow-violet-600/10 hover:shadow-violet-600/20 transition-all"
            >
              <Plus className="w-4 h-4" />
              <span>New Conversation</span>
            </button>
          </div>

          {/* Conversations History List */}
          <div className="flex-1 overflow-y-auto px-2 space-y-1">
            {sessions.length === 0 ? (
              <div className="text-center text-xs text-slate-500 mt-8">No chats created yet</div>
            ) : (
              sessions.map((s) => (
                <div 
                  key={s.id}
                  onClick={() => setActiveSessionId(s.id)}
                  className={`group w-full flex items-center justify-between p-3 rounded-xl cursor-pointer transition-all border ${
                    activeSessionId === s.id 
                      ? 'bg-slate-800/80 border-slate-700 text-white' 
                      : 'border-transparent text-slate-400 hover:bg-slate-800/40 hover:text-slate-200'
                  }`}
                >
                  <div className="flex items-center space-x-3 overflow-hidden">
                    <MessageSquare className="w-4.5 h-4.5 text-violet-500 shrink-0" />
                    <span className="text-sm font-medium truncate">{s.title === 'New Chat' ? 'New Conversation' : s.title}</span>
                  </div>
                  <button 
                    onClick={(e) => handleDeleteSession(s.id, e)}
                    className="p-1 text-slate-500 hover:text-rose-400 opacity-0 group-hover:opacity-100 transition-opacity"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>

          {/* Model Switcher Config */}
          <div className="p-4 border-t border-slate-800 bg-slate-900/60">
            <label className="block text-xs font-semibold text-slate-400 mb-2">Active LLM Model</label>
            <select
              value={activeModel}
              onChange={(e) => handleModelChange(e.target.value)}
              className="w-full text-sm bg-slate-800 border border-slate-700 text-slate-200 rounded-xl px-3 py-2 outline-none focus:border-violet-600 transition-colors"
            >
              <optgroup label="Cloud Models (API)">
                <option value="gpt-4o">GPT-4o (OpenAI)</option>
                <option value="claude-3-5-sonnet-20241022">Claude 3.5 Sonnet</option>
                <option value="gemini-3.5-flash">Gemini 3.5 Flash (Google)</option>
                <option value="gemini-2.5-flash">Gemini 2.5 Flash (Google)</option>
                <option value="gemini-2.5-pro">Gemini 2.5 Pro (Google)</option>
              </optgroup>
              <optgroup label="Local Models (LM Studio / Llamafile)">
                <option value="local-model">Loaded Local Model</option>
                <option value="local-llama3">Llama 3 (Local)</option>
                <option value="local-mistral">Mistral (Local)</option>
              </optgroup>
            </select>
          </div>

          {/* Connection Status Footers */}
          <div className="p-4 border-t border-slate-800 bg-slate-950/40 text-xs space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-slate-500 flex items-center"><Database className="w-3 h-3 mr-1" /> Database</span>
              <span className={`h-2 w-2 rounded-full ${health.database === 'healthy' ? 'bg-emerald-500' : 'bg-rose-500'}`}></span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-500 flex items-center"><Server className="w-3 h-3 mr-1" /> Vector DB</span>
              <span className={`h-2 w-2 rounded-full ${health.vector_db === 'healthy' ? 'bg-emerald-500' : 'bg-rose-500'}`}></span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-500 flex items-center"><Terminal className="w-3 h-3 mr-1" /> Local LLM</span>
              <span className={`h-2 w-2 rounded-full ${health.ollama.includes('healthy') ? 'bg-emerald-500' : health.ollama === 'offline' ? 'bg-amber-500' : 'bg-rose-500'}`} title={health.ollama}></span>
            </div>
          </div>
        </aside>
      )}

      {/* Toggle Sidebar Button if closed */}
      {!isSidebarOpen && (
        <button 
          onClick={() => setIsSidebarOpen(true)}
          className="fixed top-4 left-4 p-2 bg-slate-900 border border-slate-800 hover:bg-slate-800 rounded-xl z-30 shadow-lg text-slate-400 hover:text-white"
        >
          <MessageSquare className="w-5 h-5" />
        </button>
      )}

      {/* Main Panel Content */}
      <main className="flex-1 flex overflow-hidden relative">
        {/* Chat Interface Column */}
        <section className={`flex-1 flex flex-col h-full bg-slate-950 transition-all ${activeArtifact ? 'w-1/2' : 'w-full'}`}>
          {/* Top Navbar */}
          <header className="h-16 border-b border-slate-800 px-6 flex items-center justify-between shrink-0">
            <div className="flex items-center space-x-4">
              {!isSidebarOpen && <div className="w-10"></div>}
              <div>
                <h2 className="text-sm font-semibold text-white">Conversation Panel</h2>
                <p className="text-xs text-slate-500">
                  {activeSessionId ? sessions.find(s => s.id === activeSessionId)?.title : 'Select a Chat'}
                </p>
              </div>
            </div>
            <div>
              {renderRouteBadge(activeRoute)}
            </div>
          </header>

          {/* System Error notice */}
          {systemError && (
            <div className="mx-6 mt-4 p-3.5 bg-rose-950/40 border border-rose-800/80 rounded-xl text-rose-300 text-xs flex items-center space-x-3 animate-fade-in shrink-0">
              <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
              <span>{systemError}</span>
            </div>
          )}

          {/* Chat Feed */}
          <div className="flex-1 overflow-y-auto p-6 space-y-6">
            {!activeSessionId ? (
              <div className="h-full flex flex-col items-center justify-center text-center px-4">
                <Sparkles className="w-12 h-12 text-violet-500 mb-4 animate-pulse" />
                <h3 className="text-xl font-bold text-white mb-2">Welcome to The Lenny Growth Assistant</h3>
                <p className="text-slate-400 max-w-md text-sm mb-6">
                  Retrieve verified insights from Lenny Rachitsky's podcast database, generate growth newsletter essays, or create web components.
                </p>
                <button 
                  onClick={handleCreateSession}
                  className="py-2.5 px-6 bg-violet-600 hover:bg-violet-500 rounded-xl text-white font-semibold transition-all"
                >
                  Start New Session
                </button>
              </div>
            ) : messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center max-w-lg mx-auto">
                <Layers className="w-10 h-10 text-slate-600 mb-3" />
                <h4 className="font-bold text-slate-300 mb-1">Welcome to a new workspace</h4>
                <p className="text-xs text-slate-500 mb-6">
                  Ask any question to search Lenny's podcast archives. You can also write a Ship30 essay or generate a rendered artifact by asking below:
                </p>
                <div className="grid grid-cols-2 gap-3 w-full">
                  <button 
                    onClick={() => handleQuickPrompt("What did Andrew Chen say about paid marketing acquisition?")}
                    className="p-3 bg-slate-900 border border-slate-800 hover:border-violet-600/50 rounded-xl text-left text-xs hover:bg-slate-800/40 transition-all text-slate-400 hover:text-slate-200"
                  >
                    🔍 <strong>Search Podcasts</strong>
                    <span className="block text-slate-500 mt-1">What did Andrew Chen say about paid acquisition?</span>
                  </button>
                  <button 
                    onClick={() => handleQuickPrompt("Write a growth newsletter essay about retention strategy")}
                    className="p-3 bg-slate-900 border border-slate-800 hover:border-violet-600/50 rounded-xl text-left text-xs hover:bg-slate-800/40 transition-all text-slate-400 hover:text-slate-200"
                  >
                    ✍️ <strong>Ship30 Essay</strong>
                    <span className="block text-slate-500 mt-1">Write an essay about retention strategy.</span>
                  </button>
                  <button 
                    onClick={() => handleQuickPrompt("Create a React component for a growth funnel calculator")}
                    className="p-3 bg-slate-900 border border-slate-800 hover:border-violet-600/50 rounded-xl text-left text-xs hover:bg-slate-800/40 transition-all text-slate-400 hover:text-slate-200"
                  >
                    💻 <strong>Generate Artifact</strong>
                    <span className="block text-slate-500 mt-1">Create a React funnel calculator component.</span>
                  </button>
                  <button 
                    onClick={() => handleQuickPrompt("What are the key lessons on product-led growth from the podcast?")}
                    className="p-3 bg-slate-900 border border-slate-800 hover:border-violet-600/50 rounded-xl text-left text-xs hover:bg-slate-800/40 transition-all text-slate-400 hover:text-slate-200"
                  >
                    📈 <strong>Ask for Advice</strong>
                    <span className="block text-slate-500 mt-1">What are the key lessons on PLG?</span>
                  </button>
                </div>
              </div>
            ) : (
              messages.map((m) => (
                <div 
                  key={m.id}
                  className={`flex space-x-4 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  <div className={`flex max-w-[85%] rounded-2xl p-4 border ${
                    m.role === 'user'
                      ? 'bg-violet-900/10 border-violet-800/50 text-white rounded-tr-none'
                      : 'bg-slate-900/60 border-slate-800/80 text-slate-100 rounded-tl-none'
                  }`}>
                    <div className="space-y-3 overflow-hidden text-sm leading-relaxed">
                      {/* Avatar/Label header */}
                      <div className="flex items-center space-x-2 pb-1 border-b border-slate-800/40">
                        {m.role === 'user' ? (
                          <div className="h-5 w-5 rounded-full bg-violet-600 flex items-center justify-center text-[10px] font-bold text-white">U</div>
                        ) : (
                          <div className="h-5 w-5 rounded-full bg-slate-800 border border-violet-600/40 flex items-center justify-center text-[10px] font-bold text-violet-400">L</div>
                        )}
                        <span className="text-xs font-bold text-slate-400">{m.role === 'user' ? 'You' : 'Lenny Assistant'}</span>
                      </div>
                      
                      {/* Markdown content */}
                      <div className="prose prose-invert prose-sm max-w-none text-slate-200">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                          {removeArtifactTags(m.content)}
                        </ReactMarkdown>
                      </div>

                      {/* Display Artifact Link Trigger if parsed */}
                      {m.role === 'assistant' && parseArtifactFromText(m.content) && (
                        <div className="pt-2">
                          <button 
                            onClick={() => {
                              const extracted = parseArtifactFromText(m.content);
                              if (extracted) {
                                setActiveArtifact(extracted);
                                setArtifactTab('preview');
                              }
                            }}
                            className="inline-flex items-center px-3.5 py-1.5 bg-slate-800 hover:bg-slate-700/80 text-violet-300 hover:text-white rounded-lg text-xs font-medium border border-slate-700 transition-colors"
                          >
                            <Layers className="w-3.5 h-3.5 mr-2 text-violet-400" />
                            Open Interactive Artifact: {parseArtifactFromText(m.content)?.title}
                          </button>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              ))
            )}
            
            {/* Scroll Anchor */}
            <div ref={messagesEndRef} />
          </div>

          {/* Loading status bar */}
          {isLoading && (
            <div className="px-6 py-2 bg-slate-900/30 flex items-center space-x-2.5 text-xs text-violet-400 border-t border-slate-900/60 shrink-0">
              <RefreshCw className="w-3.5 h-3.5 animate-spin" />
              <span className="font-semibold pulse-loading">Lenny is drafting a response...</span>
            </div>
          )}

          {/* Form Input Section */}
          <footer className="p-4 border-t border-slate-800/80 bg-slate-950/60 shrink-0">
            <form onSubmit={handleSendMessage} className="relative glass-panel rounded-2xl flex items-center overflow-hidden pr-3">
              <textarea
                value={inputMessage}
                disabled={!activeSessionId || isLoading}
                onChange={(e) => setInputMessage(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    handleSendMessage(e);
                  }
                }}
                placeholder={activeSessionId ? "Ask a search query, write a newsletter essay, or request a mockup..." : "Select or create a conversation first..."}
                className="w-full bg-transparent text-sm text-slate-100 py-4 px-5 outline-none resize-none max-h-24 min-h-[50px] placeholder-slate-500"
                rows={1}
              />
              <button 
                type="submit"
                disabled={!inputMessage.trim() || isLoading}
                className={`p-2.5 rounded-xl transition-all ${
                  inputMessage.trim() && !isLoading
                    ? 'bg-violet-600 hover:bg-violet-500 text-white cursor-pointer'
                    : 'bg-slate-800 text-slate-500 cursor-not-allowed'
                }`}
              >
                <Send className="w-4 h-4" />
              </button>
            </form>
          </footer>
        </section>

        {/* Artifact Panel Column (Split-Screen) */}
        {activeArtifact && (
          <section className="w-1/2 h-full border-l border-slate-800 bg-slate-900/90 flex flex-col z-10 animate-fade-in">
            {/* Header bar */}
            <header className="h-16 border-b border-slate-800 px-5 flex items-center justify-between shrink-0">
              <div className="flex items-center space-x-3 overflow-hidden">
                <div className="h-7 w-7 rounded-lg bg-violet-600/10 border border-violet-500/25 flex items-center justify-center">
                  <Code className="w-4 h-4 text-violet-400" />
                </div>
                <h3 className="text-sm font-bold text-white truncate max-w-[200px]" title={activeArtifact.title}>
                  {activeArtifact.title}
                </h3>
                <span className="px-2 py-0.5 bg-slate-800 border border-slate-700 text-slate-400 rounded-md text-[10px] font-bold uppercase">
                  {activeArtifact.type}
                </span>
              </div>
              
              <div className="flex items-center space-x-2">
                {/* Tabs */}
                <div className="flex bg-slate-950 border border-slate-850 p-1 rounded-lg mr-2">
                  <button 
                    onClick={() => setArtifactTab('preview')}
                    className={`px-3 py-1 text-xs font-semibold rounded-md flex items-center space-x-1.5 transition-colors ${
                      artifactTab === 'preview' 
                        ? 'bg-slate-850 text-white' 
                        : 'text-slate-400 hover:text-white'
                    }`}
                  >
                    <Play className="w-3 h-3" />
                    <span>Preview</span>
                  </button>
                  <button 
                    onClick={() => setArtifactTab('code')}
                    className={`px-3 py-1 text-xs font-semibold rounded-md flex items-center space-x-1.5 transition-colors ${
                      artifactTab === 'code' 
                        ? 'bg-slate-850 text-white' 
                        : 'text-slate-400 hover:text-white'
                    }`}
                  >
                    <Code className="w-3 h-3" />
                    <span>Code</span>
                  </button>
                </div>
                
                {/* Close Panel Button */}
                <button 
                  onClick={() => setActiveArtifact(null)}
                  className="p-1 hover:bg-slate-850 rounded text-slate-400 hover:text-white"
                >
                  <X className="w-4.5 h-4.5" />
                </button>
              </div>
            </header>

            {/* Content Body */}
            <div className="flex-1 overflow-hidden relative bg-slate-950/80">
              {artifactTab === 'preview' ? (
                /* PREVIEW TAB */
                <div className="w-full h-full p-4 overflow-auto">
                  {activeArtifact.type === 'html' ? (
                    <div className="w-full h-full bg-white rounded-xl overflow-hidden border border-slate-800 shadow-xl">
                      <iframe 
                        srcDoc={`
                          <!DOCTYPE html>
                          <html>
                            <head>
                              <meta charset="utf-8">
                              <meta name="viewport" content="width=device-width, initial-scale=1">
                              <script src="https://cdn.tailwindcss.com"></script>
                              <style>
                                body { background-color: #0f172a; color: #f1f5f9; padding: 2rem; font-family: system-ui, -apple-system, sans-serif; }
                              </style>
                            </head>
                            <body>
                              ${activeArtifact.content}
                            </body>
                          </html>
                        `} 
                        title={activeArtifact.title}
                        sandbox="allow-scripts" 
                        className="w-full h-full border-0" 
                      />
                    </div>
                  ) : activeArtifact.type === 'markdown' ? (
                    <div className="prose prose-invert prose-sm max-w-none bg-slate-900 border border-slate-800/80 rounded-xl p-6 shadow-xl text-slate-200">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {activeArtifact.content}
                      </ReactMarkdown>
                    </div>
                  ) : activeArtifact.type === 'react' ? (
                    <div className="w-full h-full flex flex-col items-center justify-center p-6 bg-slate-900 border border-slate-800 rounded-xl shadow-xl">
                      <div className="h-12 w-12 rounded-full bg-violet-600/10 border border-violet-500/25 flex items-center justify-center mb-3">
                        <Code className="w-6 h-6 text-violet-400" />
                      </div>
                      <h4 className="font-bold text-white mb-2">React Component Code View</h4>
                      <p className="text-xs text-slate-400 text-center max-w-sm mb-4 leading-relaxed">
                        This component contains React code. Live rendering of React source blocks is protected. You can copy the code from the <strong>Code</strong> tab to run in your project.
                      </p>
                      <button 
                        onClick={() => setArtifactTab('code')}
                        className="px-4 py-2 bg-violet-600 hover:bg-violet-500 text-white rounded-lg text-xs font-semibold"
                      >
                        Go to Code tab
                      </button>
                    </div>
                  ) : (
                    /* CSS or generic text */
                    <pre className="bg-slate-900 border border-slate-850 p-4 rounded-xl text-xs overflow-auto font-mono text-violet-300">
                      <code>{activeArtifact.content}</code>
                    </pre>
                  )}
                </div>
              ) : (
                /* CODE TAB */
                <div className="w-full h-full flex flex-col overflow-hidden">
                  {/* Actions toolbar */}
                  <div className="p-3 bg-slate-900/60 border-b border-slate-800 flex items-center justify-between shrink-0">
                    <span className="text-xs text-slate-500 font-mono">Source code editor (read-only)</span>
                    <button 
                      onClick={() => copyToClipboard(activeArtifact.content)}
                      className="px-3 py-1 bg-slate-850 hover:bg-slate-800 text-slate-300 hover:text-white rounded-md text-xs font-semibold flex items-center space-x-1.5 transition-colors border border-slate-700"
                    >
                      {copiedCode ? (
                        <>
                          <Check className="w-3.5 h-3.5 text-emerald-400" />
                          <span className="text-emerald-400">Copied!</span>
                        </>
                      ) : (
                        <>
                          <Copy className="w-3.5 h-3.5" />
                          <span>Copy Code</span>
                        </>
                      )}
                    </button>
                  </div>
                  
                  {/* Code Block Textarea */}
                  <div className="flex-1 p-4 overflow-auto font-mono text-xs text-slate-300 leading-relaxed select-text select-all">
                    <pre className="w-full h-full bg-transparent border-0 outline-none resize-none overflow-visible whitespace-pre">
                      <code>{activeArtifact.content}</code>
                    </pre>
                  </div>
                </div>
              )}
            </div>
          </section>
        )}
      </main>
    </div>
  );
}
