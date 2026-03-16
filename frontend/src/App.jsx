import React, { useState, useEffect } from 'react';
import { useGeminiSocket } from './useGeminiSocket';
import WelcomeScreen from './components/WelcomeScreen';
import ChatInterface from './components/ChatInterface';
import VoiceInterface from './components/VoiceInterface';
import VideoInterface from './components/VideoInterface';

const WS_URL = `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws`;

export default function App() {
  const [mode, setMode] = useState(null);
  const {
    status, transcript, lastMessage,
    connect, disconnect, sendText,
    startAudioStream, startVideoStream, stopStream,
  } = useGeminiSocket(WS_URL);

  const handleSelectMode = (selectedMode) => {
    setMode(selectedMode);
    connect();
  };

  const handleBack = () => {
    disconnect();
    setMode(null);
  };

  if (!mode) {
    return <WelcomeScreen onSelectMode={handleSelectMode} />;
  }

  if (mode === 'text') {
    return (
      <ChatInterface
        status={status}
        transcript={transcript}
        onSendText={sendText}
        onBack={handleBack}
      />
    );
  }

  if (mode === 'audio') {
    return (
      <VoiceInterface
        status={status}
        transcript={transcript}
        onStartAudio={startAudioStream}
        onStopStream={stopStream}
        onBack={handleBack}
      />
    );
  }

  if (mode === 'video') {
    return (
      <VideoInterface
        status={status}
        transcript={transcript}
        onStartVideo={startVideoStream}
        onStopStream={stopStream}
        onBack={handleBack}
      />
    );
  }

  return null;
}
