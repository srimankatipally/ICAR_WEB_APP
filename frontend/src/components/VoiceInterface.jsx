import React, { useEffect, useRef, useState } from 'react';

export default function VoiceInterface({ status, transcript, onStartAudio, onStopStream, onBack }) {
  const [listening, setListening] = useState(false);
  const scrollRef = useRef(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [transcript]);

  const toggleMic = () => {
    if (listening) {
      onStopStream();
      setListening(false);
    } else {
      onStartAudio();
      setListening(true);
    }
  };

  return (
    <div style={styles.container}>
      <div style={styles.topBar}>
        <button style={styles.backBtn} onClick={onBack}>← Back</button>
        <span style={styles.topTitle}>🎙️ Voice Chat</span>
        <span style={{
          ...styles.statusDot,
          background: status === 'CONNECTED' ? '#4ade80' : '#f87171'
        }} />
      </div>

      <div style={styles.transcriptArea} ref={scrollRef}>
        {transcript.length === 0 && (
          <p style={styles.hint}>Tap the microphone and start speaking about your crops.</p>
        )}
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

      <div style={styles.micArea}>
        <button
          style={{
            ...styles.micBtn,
            background: listening ? '#ef4444' : '#22c55e',
            boxShadow: listening ? '0 0 30px rgba(239,68,68,0.5)' : '0 0 30px rgba(34,197,94,0.3)',
          }}
          onClick={toggleMic}
        >
          {listening ? '⏹' : '🎙️'}
        </button>
        <p style={styles.micLabel}>{listening ? 'Listening... Tap to stop' : 'Tap to speak'}</p>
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
  transcriptArea: {
    flex: 1, overflow: 'auto', padding: '16px',
    display: 'flex', flexDirection: 'column', gap: '12px',
  },
  hint: { textAlign: 'center', opacity: 0.5, fontSize: '14px', marginTop: '40px' },
  bubble: {
    maxWidth: '80%', padding: '10px 14px', borderRadius: '12px',
    fontSize: '14px', lineHeight: 1.5,
    display: 'flex', flexDirection: 'column', gap: '4px',
  },
  role: { fontSize: '11px', fontWeight: 600, opacity: 0.6 },
  micArea: { display: 'flex', flexDirection: 'column', alignItems: 'center', padding: '24px' },
  micBtn: {
    width: '80px', height: '80px', borderRadius: '50%', border: 'none',
    fontSize: '32px', cursor: 'pointer', transition: 'all 0.2s ease',
  },
  micLabel: { fontSize: '13px', opacity: 0.6, marginTop: '12px' },
};
