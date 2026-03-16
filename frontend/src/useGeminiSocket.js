import { useState, useRef, useCallback } from 'react';
import { AudioRecorder } from './lib/AudioRecorder';
import { AudioStreamer } from './lib/AudioStreamer';

/**
 * useGeminiSocket - WebSocket hook for bidi-streaming with FarmAI backend.
 * Handles sending audio/video/text upstream and receiving events downstream.
 */
export function useGeminiSocket(url) {
  const [status, setStatus] = useState('DISCONNECTED');
  const [lastMessage, setLastMessage] = useState(null);
  const [transcript, setTranscript] = useState([]);

  const ws = useRef(null);
  const audioRecorder = useRef(new AudioRecorder());
  const audioStreamer = useRef(new AudioStreamer());
  const streamRef = useRef(null);
  const intervalRef = useRef(null);

  const connect = useCallback(() => {
    if (ws.current?.readyState === WebSocket.OPEN) return;

    ws.current = new WebSocket(url);

    ws.current.onopen = () => {
      console.log('Connected to FarmAI');
      setStatus('CONNECTED');
    };

    ws.current.onclose = () => {
      console.log('Disconnected from FarmAI');
      setStatus('DISCONNECTED');
      stopStream();
    };

    ws.current.onerror = (err) => {
      console.error('Socket error:', err);
      setStatus('ERROR');
    };

    ws.current.onmessage = async (event) => {
      try {
        const msg = JSON.parse(event.data);

        let parts = [];
        if (msg.serverContent?.modelTurn?.parts) {
          parts = msg.serverContent.modelTurn.parts;
        } else if (msg.content?.parts) {
          parts = msg.content.parts;
        }

        if (parts.length > 0) {
          parts.forEach(part => {
            if (part.functionCall) {
              console.log('Tool Call:', part.functionCall);
              setLastMessage({ type: 'TOOL_CALL', value: part.functionCall });
            }

            if (part.text) {
              setTranscript(prev => [...prev, { role: 'ai', text: part.text }]);
              setLastMessage({ type: 'TEXT', value: part.text });
            }

            if (part.inlineData && part.inlineData.data) {
              audioStreamer.current.resume();
              audioStreamer.current.addPCM16(part.inlineData.data);
            }
          });
        }

        // Handle transcriptions
        const inputTranscript = msg.inputAudioTranscription?.finalTranscript;
        if (inputTranscript) {
          setTranscript(prev => [...prev, { role: 'farmer', text: inputTranscript }]);
        }
        const outputTranscript = msg.outputAudioTranscription?.finalTranscript;
        if (outputTranscript) {
          setTranscript(prev => {
            const last = prev[prev.length - 1];
            if (last?.role === 'ai' && last.text === outputTranscript) return prev;
            return [...prev, { role: 'ai', text: outputTranscript }];
          });
        }

      } catch (e) {
        console.error('Failed to parse message', e);
      }
    };
  }, [url]);

  const sendText = useCallback((text) => {
    if (ws.current?.readyState === WebSocket.OPEN) {
      ws.current.send(JSON.stringify({ type: 'text', text }));
      setTranscript(prev => [...prev, { role: 'farmer', text }]);
    }
  }, []);

  const startAudioStream = useCallback(async () => {
    if (ws.current?.readyState !== WebSocket.OPEN) return;

    await audioRecorder.current.start((base64Audio) => {
      if (ws.current?.readyState === WebSocket.OPEN) {
        ws.current.send(JSON.stringify({
          type: 'audio',
          data: base64Audio,
          sampleRate: 16000,
        }));
      }
    });
    console.log('Microphone recording started');
  }, []);

  const startVideoStream = useCallback(async (videoElement) => {
    if (ws.current?.readyState !== WebSocket.OPEN) return;

    const stream = await navigator.mediaDevices.getUserMedia({ video: true });
    videoElement.srcObject = stream;
    streamRef.current = stream;
    await videoElement.play();

    await audioRecorder.current.start((base64Audio) => {
      if (ws.current?.readyState === WebSocket.OPEN) {
        ws.current.send(JSON.stringify({
          type: 'audio',
          data: base64Audio,
          sampleRate: 16000,
        }));
      }
    });

    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    canvas.width = 640;
    canvas.height = 480;

    intervalRef.current = setInterval(() => {
      if (ws.current?.readyState === WebSocket.OPEN) {
        ctx.drawImage(videoElement, 0, 0, 640, 480);
        const base64 = canvas.toDataURL('image/jpeg', 0.6).split(',')[1];
        ws.current.send(JSON.stringify({
          type: 'image',
          data: base64,
          mimeType: 'image/jpeg',
        }));
      }
    }, 500);

    console.log('Video + Audio streaming started');
  }, []);

  const stopStream = useCallback(() => {
    audioRecorder.current.stop();
    audioStreamer.current.stop();

    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(t => t.stop());
      streamRef.current = null;
    }
  }, []);

  const disconnect = useCallback(() => {
    stopStream();
    if (ws.current) {
      ws.current.close();
      ws.current = null;
    }
    setStatus('DISCONNECTED');
  }, [stopStream]);

  return {
    status,
    lastMessage,
    transcript,
    connect,
    disconnect,
    sendText,
    startAudioStream,
    startVideoStream,
    stopStream,
  };
}
