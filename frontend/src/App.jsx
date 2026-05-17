import React, { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Send, Bot, User, Menu, Plus, MessageSquare, Activity, Settings, Database } from 'lucide-react';

const API_URL = 'http://localhost:8000';
const USERNAME = 'admin'; // Hardcoded for demo

export default function App() {
  const [conversations, setConversations] = useState([]);
  const [activeConv, setActiveConv] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [stats, setStats] = useState({ total_tokens: 0, total_cost: 0 });
  const [researchMode, setResearchMode] = useState(false);
  const messagesEndRef = useRef(null);

  // Fetch initial data
  useEffect(() => {
    fetchUsersAndData();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const fetchUsersAndData = async () => {
    try {
      await fetch(`${API_URL}/users?username=${USERNAME}`, { method: 'POST' });
      await fetchStats();
      await fetchConversations();
    } catch (e) {
      console.error('Error initializing:', e);
    }
  };

  const fetchStats = async () => {
    try {
      const res = await fetch(`${API_URL}/stats/${USERNAME}`);
      const data = await res.json();
      setStats(data);
    } catch (e) {
      console.error(e);
    }
  };

  const fetchConversations = async () => {
    try {
      const res = await fetch(`${API_URL}/conversations/${USERNAME}`);
      const data = await res.json();
      setConversations(data);
      if (data.length > 0 && !activeConv) {
        loadConversation(data[0].conversation_id);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const loadConversation = async (convId) => {
    setActiveConv(convId);
    try {
      const res = await fetch(`${API_URL}/history/${convId}`);
      const data = await res.json();
      // Filter out system messages for UI
      setMessages(data.messages.filter(m => m.role !== 'system'));
    } catch (e) {
      console.error(e);
    }
  };

  const handleNewChat = () => {
    setActiveConv(null);
    setMessages([]);
  };

  const sendMessage = async (e) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userQuery = input.trim();
    setInput('');
    setIsLoading(true);

    const newMsgs = [...messages, { role: 'user', content: userQuery }];
    setMessages(newMsgs);

    try {
      const res = await fetch(`${API_URL}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          username: USERNAME,
          conversation_id: activeConv,
          message: userQuery,
          research_mode: researchMode
        })
      });

      if (!res.body) throw new Error('ReadableStream not supported in this browser.');

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let aiResponse = '';
      
      // Temporary message object to update in real-time
      setMessages([...newMsgs, { role: 'assistant', content: '' }]);

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const chunk = decoder.decode(value);
        
        // Handle conv id initialization via stream if it's a new chat
        if (chunk.startsWith('CONV_ID:')) {
          const newConvId = chunk.split('\n')[0].replace('CONV_ID:', '').trim();
          if (!activeConv) {
            setActiveConv(newConvId);
            fetchConversations();
          }
          const remaining = chunk.substring(chunk.indexOf('\n') + 1);
          if (remaining) aiResponse += remaining;
        } else {
          aiResponse += chunk;
        }

        setMessages((prev) => {
          const updated = [...prev];
          updated[updated.length - 1].content = aiResponse;
          return updated;
        });
      }
      
      fetchStats();
      fetchConversations();
    } catch (err) {
      console.error(err);
      setMessages([...newMsgs, { role: 'assistant', content: '⚠️ An error occurred while communicating with the server.' }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex h-screen bg-slate-900 text-slate-100 overflow-hidden font-sans selection:bg-indigo-500/30">
      
      {/* Sidebar */}
      <aside className="w-72 flex-shrink-0 border-r border-white/10 glass-panel flex flex-col z-10 hidden md:flex">
        <div className="p-5 flex items-center justify-between border-b border-white/10">
          <div className="flex items-center gap-2 text-indigo-400">
            <Database size={24} className="animate-pulse" />
            <h1 className="text-xl font-bold tracking-tight bg-gradient-to-r from-indigo-400 to-purple-400 bg-clip-text text-transparent">
              NexusAI
            </h1>
          </div>
        </div>

        <div className="p-4">
          <button 
            onClick={handleNewChat}
            className="w-full flex items-center justify-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-3 rounded-xl transition-all shadow-[0_0_15px_rgba(79,70,229,0.3)] hover:shadow-[0_0_25px_rgba(79,70,229,0.5)] font-medium"
          >
            <Plus size={18} /> New Conversation
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-3 space-y-1 custom-scrollbar">
          <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-3 px-2 pt-2">Recent Chats</div>
          {conversations.map((conv) => (
            <button
              key={conv.conversation_id}
              onClick={() => loadConversation(conv.conversation_id)}
              className={`w-full flex items-center gap-3 px-3 py-3 rounded-lg transition-colors text-left truncate ${
                activeConv === conv.conversation_id 
                  ? 'bg-white/10 text-indigo-300' 
                  : 'text-slate-400 hover:bg-white/5 hover:text-slate-200'
              }`}
            >
              <MessageSquare size={16} className="opacity-70 flex-shrink-0" />
              <span className="truncate text-sm">{conv.title || 'New Chat'}</span>
            </button>
          ))}
        </div>

        <div className="p-4 border-t border-white/10 bg-black/20">
          <div className="flex items-center gap-3 mb-3 text-sm text-slate-400">
            <Activity size={16} className="text-emerald-400" />
            <span>Tokens: <strong className="text-emerald-400">{stats.total_tokens.toLocaleString()}</strong></span>
          </div>
          <div className="flex items-center gap-3 text-sm text-slate-400">
            <span className="w-4 flex justify-center text-rose-400">$</span>
            <span>Cost: <strong className="text-rose-400">${stats.total_cost.toFixed(4)}</strong></span>
          </div>
        </div>
      </aside>

      {/* Main Chat Area */}
      <main className="flex-1 flex flex-col relative">
        {/* Header */}
        <header className="h-16 flex items-center justify-between px-6 border-b border-white/10 glass-panel absolute top-0 w-full z-10">
          <div className="flex items-center gap-4">
            <button className="md:hidden text-slate-400 hover:text-white">
              <Menu size={24} />
            </button>
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.8)]"></span>
              <span className="text-sm font-medium text-slate-300">Agentic Engine Online</span>
            </div>
          </div>
          
          <div className="flex items-center gap-4">
            <label className="flex items-center gap-2 cursor-pointer group">
              <span className={`text-sm font-medium transition-colors ${researchMode ? 'text-purple-400' : 'text-slate-500'}`}>
                Research Mode
              </span>
              <div className="relative">
                <input 
                  type="checkbox" 
                  className="sr-only" 
                  checked={researchMode} 
                  onChange={() => setResearchMode(!researchMode)} 
                />
                <div className={`block w-10 h-6 rounded-full transition-colors ${researchMode ? 'bg-purple-600' : 'bg-slate-700'}`}></div>
                <div className={`dot absolute left-1 top-1 bg-white w-4 h-4 rounded-full transition-transform ${researchMode ? 'transform translate-x-4' : ''}`}></div>
              </div>
            </label>
            <button className="w-8 h-8 rounded-full bg-slate-800 flex items-center justify-center border border-white/10 text-slate-400 hover:text-white transition-colors">
              <Settings size={16} />
            </button>
          </div>
        </header>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto pt-24 pb-8 px-4 md:px-8 custom-scrollbar">
          <div className="max-w-3xl mx-auto space-y-8">
            {messages.length === 0 ? (
              <motion.div 
                initial={{ opacity: 0, y: 20 }} 
                animate={{ opacity: 1, y: 0 }}
                className="h-full flex flex-col items-center justify-center text-center mt-32"
              >
                <div className="w-20 h-20 bg-indigo-500/20 rounded-2xl flex items-center justify-center mb-6 border border-indigo-500/30">
                  <Bot size={40} className="text-indigo-400" />
                </div>
                <h2 className="text-3xl font-bold mb-3 bg-gradient-to-r from-white to-slate-400 bg-clip-text text-transparent">How can I help you today?</h2>
                <p className="text-slate-400 max-w-md">
                  NexusAI is an autonomous research assistant. Toggle Research Mode for complex analysis and verified facts.
                </p>
              </motion.div>
            ) : (
              messages.map((msg, i) => (
                <motion.div 
                  key={i} 
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className={`flex gap-4 ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}
                >
                  <div className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center shadow-lg ${
                    msg.role === 'user' ? 'bg-indigo-600 text-white' : 'bg-slate-800 border border-white/10 text-purple-400'
                  }`}>
                    {msg.role === 'user' ? <User size={16} /> : <Bot size={16} />}
                  </div>
                  <div className={`px-5 py-4 rounded-2xl max-w-[85%] ${
                    msg.role === 'user' 
                      ? 'bg-indigo-600 text-white rounded-tr-sm shadow-[0_4px_15px_rgba(79,70,229,0.2)]' 
                      : 'bg-white/5 border border-white/10 text-slate-200 rounded-tl-sm shadow-xl'
                  }`}>
                    <div className="prose prose-invert max-w-none whitespace-pre-wrap text-sm leading-relaxed">
                      {msg.content || <span className="animate-pulse">Thinking...</span>}
                    </div>
                  </div>
                </motion.div>
              ))
            )}
            <div ref={messagesEndRef} />
          </div>
        </div>

        {/* Input Area */}
        <div className="p-4 md:px-8 pb-6 bg-gradient-to-t from-slate-900 via-slate-900 to-transparent">
          <div className="max-w-3xl mx-auto relative group">
            <div className="absolute -inset-1 bg-gradient-to-r from-indigo-500 to-purple-500 rounded-2xl blur opacity-25 group-hover:opacity-40 transition duration-1000 group-hover:duration-200"></div>
            <form onSubmit={sendMessage} className="relative flex items-end gap-2 bg-slate-800 border border-white/10 rounded-2xl shadow-2xl p-2">
              <textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    sendMessage(e);
                  }
                }}
                placeholder="Message NexusAI..."
                className="w-full max-h-32 min-h-[44px] bg-transparent resize-none outline-none px-3 py-3 text-slate-200 placeholder:text-slate-500 text-sm custom-scrollbar"
                rows="1"
              />
              <button 
                type="submit"
                disabled={isLoading || !input.trim()}
                className={`p-3 rounded-xl flex-shrink-0 transition-all ${
                  input.trim() && !isLoading
                    ? 'bg-indigo-600 text-white hover:bg-indigo-500 shadow-[0_0_15px_rgba(79,70,229,0.4)]'
                    : 'bg-white/5 text-slate-500 cursor-not-allowed'
                }`}
              >
                <Send size={18} />
              </button>
            </form>
            <div className="text-center mt-2">
              <p className="text-[11px] text-slate-500">NexusAI can make mistakes. Consider verifying important information.</p>
            </div>
          </div>
        </div>
      </main>
      
      {/* Global styles for custom scrollbar within App to avoid touching index.css again if unnecessary */}
      <style dangerouslySetInnerHTML={{__html: `
        .custom-scrollbar::-webkit-scrollbar {
          width: 6px;
        }
        .custom-scrollbar::-webkit-scrollbar-track {
          background: transparent;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb {
          background-color: rgba(255, 255, 255, 0.1);
          border-radius: 10px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb:hover {
          background-color: rgba(255, 255, 255, 0.2);
        }
      `}} />
    </div>
  );
}
