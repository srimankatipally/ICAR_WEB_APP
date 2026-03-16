import React from 'react';

const MODES = [
  { id: 'text', icon: '💬', label: 'Text Chat', desc: 'Type your farming questions' },
  { id: 'audio', icon: '🎙️', label: 'Voice Chat', desc: 'Talk to FarmAI' },
  { id: 'video', icon: '📹', label: 'Video Chat', desc: 'Show your crops on camera' },
];

export default function WelcomeScreen({ onSelectMode }) {
  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <div style={styles.logo}>🌾</div>
        <h1 style={styles.title}>FarmAI</h1>
        <p style={styles.subtitle}>ICAR-IIOR Agricultural Assistant</p>
        <p style={styles.desc}>
          Get real-time crop advice, disease diagnosis, and growing tips
          powered by Google Gemini AI.
        </p>
      </div>

      <div style={styles.modes}>
        {MODES.map(mode => (
          <button
            key={mode.id}
            style={styles.modeBtn}
            onClick={() => onSelectMode(mode.id)}
            onMouseOver={e => e.currentTarget.style.transform = 'translateY(-4px)'}
            onMouseOut={e => e.currentTarget.style.transform = 'translateY(0)'}
          >
            <span style={styles.modeIcon}>{mode.icon}</span>
            <span style={styles.modeLabel}>{mode.label}</span>
            <span style={styles.modeDesc}>{mode.desc}</span>
          </button>
        ))}
      </div>

      <p style={styles.footer}>
        Supported crops: Castor, Groundnut, Linseed, Niger, Rapeseed-Mustard,
        Safflower, Sesame, Soybean, Sunflower
      </p>
    </div>
  );
}

const styles = {
  container: {
    display: 'flex', flexDirection: 'column', alignItems: 'center',
    justifyContent: 'center', minHeight: '100vh', padding: '24px',
    background: 'linear-gradient(135deg, #0f4c2e 0%, #1a7a4a 50%, #2d8f5e 100%)',
    fontFamily: "'Inter', sans-serif", color: '#fff',
  },
  header: { textAlign: 'center', marginBottom: '40px' },
  logo: { fontSize: '64px', marginBottom: '8px' },
  title: { fontSize: '42px', fontWeight: 700, margin: 0, letterSpacing: '-1px' },
  subtitle: { fontSize: '16px', opacity: 0.8, marginTop: '4px', fontWeight: 500 },
  desc: { fontSize: '15px', opacity: 0.7, marginTop: '16px', maxWidth: '400px', lineHeight: 1.5 },
  modes: {
    display: 'flex', gap: '16px', flexWrap: 'wrap', justifyContent: 'center',
  },
  modeBtn: {
    display: 'flex', flexDirection: 'column', alignItems: 'center',
    padding: '24px 20px', borderRadius: '16px', border: '2px solid rgba(255,255,255,0.2)',
    background: 'rgba(255,255,255,0.1)', backdropFilter: 'blur(10px)',
    cursor: 'pointer', width: '160px', transition: 'all 0.2s ease',
    color: '#fff',
  },
  modeIcon: { fontSize: '36px', marginBottom: '12px' },
  modeLabel: { fontSize: '16px', fontWeight: 600 },
  modeDesc: { fontSize: '12px', opacity: 0.7, marginTop: '6px', textAlign: 'center' },
  footer: { fontSize: '12px', opacity: 0.5, marginTop: '40px', textAlign: 'center', maxWidth: '400px' },
};
