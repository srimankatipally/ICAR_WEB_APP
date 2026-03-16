import React, { useEffect, useRef, useState } from 'react';

export default function VideoInterface({ status, transcript, onStartVideo, onStopStream, onBack }) {
  const videoRef = useRef(null);
  const [streaming, setStreaming] = useState(false);
  const scrollRef = useRef(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [transcript]);

  const toggleStream = async () => {
    if (streaming) {
      onStopStream();
      if (videoRef.current) videoRef.current.srcObject = null;
      setStreaming(false);
    } else {
      await onStartVideo(videoRef.current);
      setStreaming(true);
    }
  };

  return (
    <div style={styles.container}>
      <div style={styles.topBar}>
        <button style={styles.backBtn} onClick={onBack}>← Back</button>
        <span style={styles.topTitle}>📹 Video Chat</span>
        <span style={{
          ...styles.statusDot,
          background: status === 'CONNECTED' ? '#4ade80' : '#f87171'
        }} />
      </div>

      <div style={styles.content}>
        <div style={styles.videoSection}>
          <video
            ref={videoRef}
            style={styles.video}
            playsInline
            muted
          />
          {!streaming && (
            <div style={styles.videoOverlay}>
              <p>Show your crops to the camera</p>
            </div>
          )}
          <button
            style={{
              ...styles.streamBtn,
              background: streaming ? '#ef4444' : '#22c55e',
            }}
            onClick={toggleStream}
          >
            {streaming ? '⏹ Stop Camera' : '📹 Start Camera'}
          </button>
        </div>

        <div style={styles.transcriptSection} ref={scrollRef}>
          <h3 style={styles.transcriptTitle}>Conversation</h3>
          {transcript.length === 0 && (
            <p style={styles.hint}>Start the camera and show your crops. Ask FarmAI about any issues you see.</p>
          )}
          {transcript.map((msg, i) => (
            <div key={i} style={{
              ...styles.bubble,
              background: msg.role === 'farmer' ? '#2563eb' : 'rgba(255,255,255,0.15)',
            }}>
              <span style={styles.role}>{msg.role === 'farmer' ? 'You' : 'FarmAI'}</span>
              <span>{msg.text}</span>
            </div>
          ))}
        </div>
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
  content: { flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' },
  videoSection: {
    position: 'relative', background: '#000', minHeight: '240px',
    display: 'flex', alignItems: 'center', justifyContent: 'center',
    flexDirection: 'column',
  },
  video: { width: '100%', maxHeight: '300px', objectFit: 'cover' },
  videoOverlay: {
    position: 'absolute', inset: 0,
    display: 'flex', alignItems: 'center', justifyContent: 'center',
    background: 'rgba(0,0,0,0.6)', fontSize: '14px', opacity: 0.7,
  },
  streamBtn: {
    position: 'absolute', bottom: '12px', right: '12px',
    padding: '10px 16px', borderRadius: '10px', border: 'none',
    color: '#fff', fontWeight: 600, cursor: 'pointer', fontSize: '13px',
  },
  transcriptSection: {
    flex: 1, overflow: 'auto', padding: '16px',
    display: 'flex', flexDirection: 'column', gap: '8px',
  },
  transcriptTitle: { fontSize: '14px', fontWeight: 600, opacity: 0.5, margin: 0 },
  hint: { fontSize: '13px', opacity: 0.4, textAlign: 'center', marginTop: '20px' },
  bubble: {
    padding: '8px 12px', borderRadius: '10px', fontSize: '13px', lineHeight: 1.4,
    display: 'flex', flexDirection: 'column', gap: '2px',
  },
  role: { fontSize: '10px', fontWeight: 600, opacity: 0.6 },
};
