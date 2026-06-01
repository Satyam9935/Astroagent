import React, { useState } from 'react';

interface Message {
  role: 'user' | 'assistant' | 'system';
  type?: 'text' | 'tool';
  text: string;
}

interface Profile {
  name: string;
  dob: string;
  tob: string;
  city: string;
}

// --- NEW ZODIAC LOGIC ---
const getZodiacInfo = (dob: string) => {
  if (!dob) return { name: 'Aradhana', symbol: '✧', color: 'text-amber-200', glow: 'drop-shadow-[0_0_12px_rgba(251,191,36,0.8)]' };
  
  const d = new Date(dob);
  const m = d.getMonth() + 1;
  const day = d.getDate();

  if ((m === 3 && day >= 21) || (m === 4 && day <= 19)) return { name: 'Aries', symbol: '♈', color: 'text-red-400', glow: 'drop-shadow-[0_0_15px_rgba(248,113,113,0.9)]' };
  if ((m === 4 && day >= 20) || (m === 5 && day <= 20)) return { name: 'Taurus', symbol: '♉', color: 'text-emerald-400', glow: 'drop-shadow-[0_0_15px_rgba(52,211,153,0.9)]' };
  if ((m === 5 && day >= 21) || (m === 6 && day <= 20)) return { name: 'Gemini', symbol: '♊', color: 'text-yellow-400', glow: 'drop-shadow-[0_0_15px_rgba(250,204,21,0.9)]' };
  if ((m === 6 && day >= 21) || (m === 7 && day <= 22)) return { name: 'Cancer', symbol: '♋', color: 'text-slate-300', glow: 'drop-shadow-[0_0_15px_rgba(203,213,225,0.9)]' };
  if ((m === 7 && day >= 23) || (m === 8 && day <= 22)) return { name: 'Leo', symbol: '♌', color: 'text-orange-400', glow: 'drop-shadow-[0_0_15px_rgba(251,146,60,0.9)]' };
  if ((m === 8 && day >= 23) || (m === 9 && day <= 22)) return { name: 'Virgo', symbol: '♍', color: 'text-green-500', glow: 'drop-shadow-[0_0_15px_rgba(34,197,94,0.9)]' };
  if ((m === 9 && day >= 23) || (m === 10 && day <= 22)) return { name: 'Libra', symbol: '♎', color: 'text-pink-400', glow: 'drop-shadow-[0_0_15px_rgba(244,114,182,0.9)]' };
  if ((m === 10 && day >= 23) || (m === 11 && day <= 21)) return { name: 'Scorpio', symbol: '♏', color: 'text-purple-500', glow: 'drop-shadow-[0_0_15px_rgba(168,85,247,0.9)]' };
  if ((m === 11 && day >= 22) || (m === 12 && day <= 21)) return { name: 'Sagittarius', symbol: '♐', color: 'text-indigo-400', glow: 'drop-shadow-[0_0_15px_rgba(129,140,248,0.9)]' };
  if ((m === 12 && day >= 22) || (m === 1 && day <= 19)) return { name: 'Capricorn', symbol: '♑', color: 'text-slate-400', glow: 'drop-shadow-[0_0_15px_rgba(148,163,184,0.9)]' };
  if ((m === 1 && day >= 20) || (m === 2 && day <= 18)) return { name: 'Aquarius', symbol: '♒', color: 'text-cyan-400', glow: 'drop-shadow-[0_0_15px_rgba(34,211,238,0.9)]' };
  if ((m === 2 && day >= 19) || (m === 3 && day <= 20)) return { name: 'Pisces', symbol: '♓', color: 'text-teal-400', glow: 'drop-shadow-[0_0_15px_rgba(45,212,191,0.9)]' };
  
  return { name: 'Aradhana', symbol: '✧', color: 'text-amber-200', glow: 'drop-shadow-[0_0_12px_rgba(251,191,36,0.8)]' };
};
// ------------------------

export default function App() {
  const [profile, setProfile] = useState<Profile>({
    name: '',
    dob: '',
    tob: '',
    city: '',
  });
  const [profileLocked, setProfileLocked] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  // Get the active zodiac styling
  const activeZodiac = getZodiacInfo(profileLocked ? profile.dob : '');

  const sendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || !profileLocked) return;

    const userMessage: Message = { role: 'user', text: input };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setLoading(true);

    try {
      const response = await fetch('http://localhost:8000/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: input, birth_data: profile }),
      });

      if (!response.body) throw new Error("No response body");

      setMessages(prev => [...prev, { role: 'assistant', text: '' }]);
      setLoading(false); 

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let accumulatedText = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const dataStr = line.slice(6).trim();
              if (!dataStr) continue;
              
              const data = JSON.parse(dataStr);
              
              if (data.type === 'text' && data.content) {
                accumulatedText += data.content;
                
                setMessages(prev => {
                  const newMessages = [...prev];
                  newMessages[newMessages.length - 1] = {
                    ...newMessages[newMessages.length - 1],
                    text: accumulatedText
                  };
                  return newMessages;
                });
              }
            } catch (e) {}
          }
        }
      }
    } catch (error) {
      setMessages(prev => [
        ...prev, 
        { role: 'assistant', text: "The stars are clouded right now. Please try again later." }
      ]);
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen text-slate-100 flex p-6 gap-6 font-sans">
      
      {/* Sidebar Form */}
      <div className="glass-panel p-6 w-full max-w-sm h-fit shrink-0">
        <h2 className="text-xl font-serif text-slate-100 mb-4 tracking-wide">Birth Details</h2>
        <div className="space-y-4">
          <div>
            <label className="text-[10px] uppercase tracking-widest text-fuchsia-300/60 block mb-1 font-semibold">First Name</label>
            <input 
              disabled={profileLocked} 
              type="text" 
              placeholder="Enter your name" 
              className="w-full p-3 text-white placeholder-indigo-300/30 focus:outline-none transition-all" 
              value={profile.name} 
              onChange={e => setProfile({...profile, name: e.target.value})} 
            />
          </div>
          
          <div>
            <label className="text-[10px] uppercase tracking-widest text-fuchsia-300/60 block mb-1 font-semibold">Date of Birth</label>
            <input 
              disabled={profileLocked} 
              type="date" 
              className="w-full p-3 text-white placeholder-indigo-300/30 focus:outline-none transition-all" 
              value={profile.dob} 
              onChange={e => setProfile({...profile, dob: e.target.value})} 
            />
          </div>

          <div>
            <label className="text-[10px] uppercase tracking-widest text-fuchsia-300/60 block mb-1 font-semibold">Time of Birth</label>
            <input 
              disabled={profileLocked} 
              type="text" 
              placeholder="12:00" 
              className="w-full p-3 text-white placeholder-indigo-300/30 focus:outline-none transition-all" 
              value={profile.tob} 
              onChange={e => setProfile({...profile, tob: e.target.value})} 
            />
          </div>

          <div>
            <label className="text-[10px] uppercase tracking-widest text-fuchsia-300/60 block mb-1 font-semibold">City of Birth</label>
            <input 
              disabled={profileLocked} 
              type="text" 
              placeholder="City Name" 
              className="w-full p-3 text-white placeholder-indigo-300/30 focus:outline-none transition-all" 
              value={profile.city} 
              onChange={e => setProfile({...profile, city: e.target.value})} 
            />
          </div>

          <button 
            onClick={() => setProfileLocked(!profileLocked)} 
            className="magic-button text-white font-semibold py-3 px-6 rounded-lg w-full mt-4 cursor-pointer hover:brightness-110"
          >
            {profileLocked ? 'Edit Profile' : 'Save Profile'}
          </button>
        </div>
      </div>

      {/* Chat Area */}
      <div className="glass-panel flex-1 flex flex-col p-0 overflow-hidden">
        
        {/* --- DYNAMIC HEADER --- */}
        <div className="flex flex-col items-center justify-center p-8 border-b border-white/5 relative overflow-hidden shrink-0 transition-all duration-700">
          <div className="absolute top-0 left-1/2 -translate-x-1/2 w-72 h-32 bg-fuchsia-600/5 blur-[50px] rounded-full pointer-events-none"></div>
          
          <div className={`text-4xl mb-2 transition-all duration-700 ${activeZodiac.color} ${activeZodiac.glow}`}>
            {activeZodiac.symbol}
          </div>

          <h1 className="text-2xl font-bold mystic-text text-white tracking-wide transition-all duration-700">
            {profileLocked ? `${profile.name}'s Chart` : 'Aradhana'}
          </h1>
          <p className={`text-[0.6rem] font-bold tracking-[0.3em] mt-1.5 uppercase transition-all duration-700 ${activeZodiac.color} opacity-60`}>
            {profileLocked ? `${activeZodiac.name} Sun` : 'Horoscope & Astrology'}
          </p>
        </div>
        
        {/* Messages Body Container */}
        <div className="flex-1 p-6 overflow-y-auto space-y-4 flex flex-col justify-between">
          <div className="message-container-block">
            {messages.map((msg, i) => (
              <div key={i} className={`message-row ${msg.role === 'user' ? 'user-row user-variant' : 'assistant-row assistant-variant'}`}>
                <div className={`chat-bubble ${msg.role === 'user' ? 'user-style' : 'assistant-style'}`}>
                  <div className="whitespace-pre-wrap font-sans leading-relaxed">{msg.text}</div>
                </div>
              </div>
            ))}
          </div>

          {messages.length === 0 && (
            <div className="welcome-container select-none">
              <div className={`text-5xl mb-4 animate-pulse transition-colors duration-1000 ${activeZodiac.color} ${activeZodiac.glow}`}>
                 {activeZodiac.symbol}
              </div>
              <h3 className="mystic-text text-white">The Cosmos Await</h3>
              <p>
                {profileLocked 
                  ? `Your coordinates are set. Ask about your ${activeZodiac.name} placements, transits, or path.`
                  : "Please save your birth profile details in the left panel to align your natal coordinates."}
              </p>
            </div>
          )}

          {loading && (
            <div className="text-xs text-fuchsia-300/50 animate-pulse flex items-center gap-1.5 font-medium mt-2">
              <span className={activeZodiac.color}>{activeZodiac.symbol}</span> Reading the stars...
            </div>
          )}
        </div>

        {/* Input Footer Form */}
        <form onSubmit={sendMessage} className="p-4 border-t border-white/5 flex gap-2">
          <input 
            type="text" 
            value={input} 
            onChange={e => setInput(e.target.value)} 
            disabled={!profileLocked} 
            placeholder={profileLocked ? "Ask about your chart, transits, or horoscope..." : "Please save your birth profile details first"} 
            className="flex-1 p-3 text-white placeholder-indigo-300/20 focus:outline-none transition-all disabled:opacity-40" 
          />
          <button 
            type="submit" 
            disabled={!profileLocked || loading || !input.trim()} 
            className="magic-button text-white px-6 py-3 rounded-lg disabled:opacity-40 cursor-pointer"
          >
            Send
          </button>
        </form>
      </div>
    </div>
  );
}