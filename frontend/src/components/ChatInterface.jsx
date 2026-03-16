import React, { useState, useRef, useEffect } from 'react';

export default function ChatInterface({ status, transcript, onSendText, onBack }) {
  const [input, setInput] = useState('');
  const scrollRef = useRef(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [transcript]);

  const handleSend = () => {
    if (!input.trim()) return;
    onSendText(input.trim());
    setInput('');
  };

  return (
    <div style={styles.container}>
      <div style={styles.topBar}>
        <button style={styles.backBtn} onClick={onBack}>← Back</button>
        <span style={styles.topTitle}>💬 Text Chat</span>
        <span style={{
          ...styles.statusDot,
          background: status === 'CONNECTED' ? '#4ade80' : '#f87171'
        }} />
      </div>

      <div style={styles.messages} ref={scrollRef}>
        {transcript.map((msg, i) => (
          <div key={i} style={{
            ...styles.bubble,
            alignSelf: msg.role === 'farmer' ? 'flex-end' : 'flex-start',
            background: msg.role === 'farmer' ? '#2563eb' : 'rgba(255,255,255,0.15)',
          }}>
            <span style={styles.role}>{msg.role === 'farmer' ? 'You' : 'FarmAI'}</span>
            <span>{msg.text}</span>
          </div>
        ))}
      </div>

      <div style={styles.inputBar}>
        <input
          style={styles.input}
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && handleSend()}
          placeholder="Ask about your crops..."
        />
        <button style={styles.sendBtn} onClick={handleSend}>Send</button>
      </div>
    </div>
  );
}

const styles = {
  container: {
    display: 'flex', flexDirection: 'column', height: '100vh',
    background: '#0f1a12', fontFamily: "'Inter', sans-serif", color: '#fff',
  },
  topBar: {
    display: 'flex', alignItems: 'center', gap: '12px',
    padding: '12px 16px', borderBottom: '1px solid rgba(255,255,255,0.1)',
  },
  backBtn: {
    background: 'none', border: 'none', color: '#4ade80', cursor: 'pointer',
    fontSize: '14px', fontWeight: 600,
  },
  topTitle: { fontSize: '16px', fontWeight: 600, flex: 1 },
  statusDot: { width: 10, height: 10, borderRadius: '50%' },
  messages: {
    flex: 1, overflow: 'auto', padding: '16px',
    display: 'flex', flexDirection: 'column', gap: '12px',
  },
  bubble: {
    maxWidth: '80%', padding: '10px 14px', borderRadius: '12px',
    fontSize: '14px', lineHeight: 1.5,
    display: 'flex', flexDirection: 'column', gap: '4px',
  },
  role: { fontSize: '11px', fontWeight: 600, opacity: 0.6 },
  inputBar: {
    display: 'flex', gap: '8px', padding: '12px 16px',
    borderTop: '1px solid rgba(255,255,255,0.1)',
  },
  input: {
    flex: 1, padding: '12px 16px', borderRadius: '12px',
    border: '1px solid rgba(255,255,255,0.2)', background: 'rgba(255,255,255,0.08)',
    color: '#fff', fontSize: '14px', outline: 'none',
  },
  sendBtn: {
    padding: '12px 20px', borderRadius: '12px', border: 'none',
    background: '#22c55e', color: '#000', fontWeight: 600,
    cursor: 'pointer', fontSize: '14px',
  },
};
