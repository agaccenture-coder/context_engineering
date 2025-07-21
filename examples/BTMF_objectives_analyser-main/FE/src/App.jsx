import { useState, useEffect, useCallback } from 'react';
import Chatbot from 'react-chatbot-kit';
import 'react-chatbot-kit/build/main.css';
import './App.css';
import config from './config.jsx';
import MessageParser from './components/MessageParser.jsx';
import ActionProvider from './components/ActionProvider.jsx';
import backgroundImg from './assets/background.png';
import ReactMarkdown from 'react-markdown';
import { createRoot } from 'react-dom/client';

const App = () => {
  const [showChat, setShowChat] = useState(false);
  
  const processMessages = useCallback(() => {
    const botMessages = document.querySelectorAll(
      '.react-chatbot-kit-chat-bot-message span:not([data-markdown-processed])'
    );
    
    botMessages.forEach(span => {
      if (!span.dataset.markdownProcessed) {
        const originalText = span.textContent;
        
        if (originalText === '...') {
          const newDiv = document.createElement('div');
          newDiv.className = 'loading-spinner';
          newDiv.dataset.markdownProcessed = 'true';
          newDiv.innerHTML = `
            <div class="spinner"></div>
            <style>
              .loading-spinner {
                display: inline-block;
              }
              .spinner {
                width: 20px;
                height: 20px;
                margin-top: 6px;
                border: 3px solid #f3f3f3;
                border-top: 3px solid #9747FF;
                border-radius: 50%;
                animation: spin 1s linear infinite;
              }
              @keyframes spin {
                0% { transform: rotate(0deg); }
                100% { transform: rotate(360deg); }
              }
            </style>
          `;
          span.parentNode.replaceChild(newDiv, span);
        } else {
          const newDiv = document.createElement('div');
          newDiv.className = 'markdown-content';
          newDiv.dataset.markdownProcessed = 'true';
          span.parentNode.replaceChild(newDiv, span);
          
          try {
            const root = createRoot(newDiv);
            root.render(<ReactMarkdown>{originalText}</ReactMarkdown>);
          } catch (error) {
            console.error('Markdown rendering error:', error);
            newDiv.textContent = originalText;
          }
        }
      }
    });
  }, []);
  
  useEffect(() => {
    if (!showChat) return;

    const chatContainer = document.querySelector('.react-chatbot-kit-chat-message-container');
    let debounceTimer;
    
    if (chatContainer) {
      const observer = new MutationObserver(() => {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(processMessages, 50);
      });

      observer.observe(chatContainer, {
        childList: true,
        subtree: true
      });

      return () => {
        observer.disconnect();
        clearTimeout(debounceTimer);
      };
    }
  }, [showChat, processMessages]);

  const toggleChat = () => {
    setShowChat(!showChat);
  };

  return (
    <div className="page-container" style={{backgroundImage: `url(${backgroundImg})`}}>
      {showChat && <div className="overlay"></div>}
      <div className="content">
        {/* Your other page content goes here */}
      </div>
      <div className="chat-container">
        {showChat && (
          <div className="chatbot-container">
            <Chatbot
              config={config}
              messageParser={MessageParser}
              actionProvider={ActionProvider}
            />
          </div>
        )}
        <button 
          onClick={toggleChat}
          className="chat-button"
        >
          {showChat ? (
            '✕'
          ) : (
            <div className="button-content">
              <div className="icon-circle">
                <svg 
                  width="15" 
                  height="15" 
                  viewBox="0 0 24 24" 
                  fill="none" 
                  stroke="currentColor" 
                  strokeWidth="2" 
                  strokeLinecap="round" 
                  strokeLinejoin="round"
                >
                  <circle cx="11" cy="11" r="8" />
                  <line x1="21" y1="21" x2="16.65" y2="16.65" />
                </svg>
              </div>
              <span>Ask a question</span>
            </div>
          )}
        </button>
      </div>
    </div>
  );
};

export default App;