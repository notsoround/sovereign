import React, { useState, useEffect, useRef } from 'react';
import './App.css';

const API_URL = 'http://localhost:3847';

function App() {
  const [messages, setMessages] = useState([]);
  const [isListening, setIsListening] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [continuousMode, setContinuousMode] = useState(false);
  const recognitionRef = useRef(null);
  const continuousModeRef = useRef(false);

  useEffect(() => {
    // Initialize speech recognition
    if ('webkitSpeechRecognition' in window) {
      const recognition = new window.webkitSpeechRecognition();
      recognition.continuous = false;
      recognition.interimResults = true;
      
      recognition.onstart = () => {
        setIsListening(true);
        setTranscript('');
      };
      
      recognition.onresult = (event) => {
        let interimTranscript = '';
        let finalTranscript = '';
        
        for (let i = event.resultIndex; i < event.results.length; i++) {
          const transcript = event.results[i][0].transcript;
          if (event.results[i].isFinal) {
            finalTranscript += transcript;
          } else {
            interimTranscript += transcript;
          }
        }
        
        setTranscript(finalTranscript || interimTranscript);
        
        if (finalTranscript) {
          handleVoiceCommand(finalTranscript);
        }
      };
      
      recognition.onerror = (event) => {
        console.log('Speech recognition error:', event.error);

        // Don't show error for no-speech in continuous mode
        if (event.error === 'no-speech') {
          if (continuousModeRef.current) {
            // Auto-restart after no-speech timeout in continuous mode
            setTimeout(() => {
              if (recognitionRef.current && continuousModeRef.current) {
                try {
                  recognitionRef.current.start();
                } catch (e) {
                  console.log('Restart after no-speech skipped');
                }
              }
            }, 500);
          }
          return;
        }

        // For other errors, stop listening
        setIsListening(false);
      };
      
      recognition.onend = () => {
        setIsListening(false);
      };
      
      recognitionRef.current = recognition;
    }
  }, []);

  useEffect(() => {
    // Sync continuousMode state with ref
    continuousModeRef.current = continuousMode;
  }, [continuousMode]);

  const startListening = () => {
    if (recognitionRef.current && !isListening) {
      try {
        recognitionRef.current.start();
      } catch (e) {
        console.log('Recognition start error:', e);
      }
    }
  };

  const stopListening = () => {
    if (recognitionRef.current && isListening) {
      try {
        recognitionRef.current.stop();
      } catch (e) {
        console.log('Recognition stop error:', e);
      }
    }
  };

  const handleVoiceCommand = async (text) => {
    // Add user message
    setMessages(prev => [...prev, { role: 'user', content: text }]);
    
    try {
      // First, try to parse as a command
      const parseResponse = await fetch(`${API_URL}/parse`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: text })
      });
      
      const parseData = await parseResponse.json();
      
      // Check if it's a Mac command
      if (parseData.type === 'mac_command') {
        // Execute the command
        const cmdResponse = await fetch(`${API_URL}/execute`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ 
            action: parseData.action,
            app_name: parseData.app_name 
          })
        });
        
        const cmdData = await cmdResponse.json();
        
        // Add system response
        setMessages(prev => [...prev, {
          role: 'system',
          content: `✓ ${cmdData.message}`
        }]);

        // Speak confirmation
        speakText(cmdData.message);
        
      } else {
        // It's a conversation - send to chat
        const response = await fetch(`${API_URL}/chat`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: text, include_vision: false })
        });
        
        const data = await response.json();
        
        // Add assistant response
        setMessages(prev => [...prev, { role: 'assistant', content: data.response }]);

        // Speak response
        speakText(data.response);
      }
      
    } catch (error) {
      console.error('Error:', error);
      setMessages(prev => [...prev, { role: 'error', content: 'Failed to process command' }]);
    }

    // Auto-restart listening after command is processed
    if (continuousModeRef.current) {
      setTimeout(() => {
        if (recognitionRef.current && continuousModeRef.current) {
          try {
            // Don't check isListening here - just try to start
            recognitionRef.current.start();
          } catch (e) {
            // Silently ignore if already running
            if (e.message && !e.message.includes('already')) {
              console.log('Recognition restart error:', e.message);
            }
          }
        }
      }, 1500);
    }
  };

  const speakText = (text) => {
    // Stop recognition to prevent hearing own speech
    if (recognitionRef.current && isListening) {
      try {
        recognitionRef.current.stop();
      } catch (e) {
        console.log('Stop before speaking error:', e);
      }
    }

    setIsSpeaking(true);
    const utterance = new SpeechSynthesisUtterance(text);

    utterance.onend = () => {
      setIsSpeaking(false);

      // Restart recognition after speaking if in continuous mode
      if (continuousModeRef.current) {
        setTimeout(() => {
          if (recognitionRef.current && continuousModeRef.current) {
            try {
              recognitionRef.current.start();
            } catch (e) {
              console.log('Restart after speaking error:', e);
            }
          }
        }, 500);
      }
    };

    window.speechSynthesis.speak(utterance);
  };

  const stopSpeaking = () => {
    window.speechSynthesis.cancel();
    setIsSpeaking(false);
  };

  const readScreen = async () => {
    try {
      const response = await fetch(`${API_URL}/screen`, {
        method: 'POST'
      });
      const data = await response.json();
      
      setMessages(prev => [...prev, 
        { role: 'system', content: 'Reading screen...' },
        { role: 'assistant', content: data.text }
      ]);
      
      speakText(data.text);
    } catch (error) {
      console.error('Screen read error:', error);
    }
  };

  const clearHistory = async () => {
    try {
      await fetch(`${API_URL}/clear`, { method: 'POST' });
      setMessages([]);
    } catch (error) {
      console.error('Clear error:', error);
    }
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>👑 SOVEREIGN</h1>
        <p className="subtitle">AI Voice Command Center</p>
      </header>

      <div className="chat-container">
        <div className="messages">
          {messages.map((msg, idx) => (
            <div key={idx} className={`message ${msg.role}`}>
              <div className="message-role">
                {msg.role === 'user' ? '🎤 You' : msg.role === 'assistant' ? '🤖 Sovereign' : '⚙️ System'}
              </div>
              <div className="message-content">{msg.content}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="controls">
        <div className="voice-control">
          {isListening ? (
            <button className="mic-button listening" onClick={stopListening}>
              <span className="pulse"></span>
              🎤 Listening...
            </button>
          ) : (
            <button className="mic-button" onClick={startListening}>
              🎤 Hold to Speak
            </button>
          )}
          
          {transcript && (
            <div className="transcript">{transcript}</div>
          )}
        </div>

        <div className="action-buttons">
          <button
            onClick={() => setContinuousMode(!continuousMode)}
            className={continuousMode ? 'active' : ''}
          >
            {continuousMode ? '🔄 Continuous: ON' : '⏸️ Continuous: OFF'}
          </button>

          <button onClick={readScreen} disabled={isSpeaking}>
            📖 Read Screen
          </button>

          {isSpeaking ? (
            <button onClick={stopSpeaking} className="stop-button">
              🛑 Stop Speaking
            </button>
          ) : null}

          <button onClick={clearHistory} className="clear-button">
            🗑️ Clear History
          </button>
        </div>
      </div>

      <footer className="App-footer">
        <div className="status">
          {isListening && <span className="status-indicator listening">● Listening</span>}
          {isSpeaking && <span className="status-indicator speaking">● Speaking</span>}
          {!isListening && !isSpeaking && <span className="status-indicator ready">● Ready</span>}
        </div>
      </footer>
    </div>
  );
}

export default App;
