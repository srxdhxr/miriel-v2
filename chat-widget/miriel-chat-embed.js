/**
 * MIRIEL Chat Widget - Embeddable Script
 * This script can be embedded on any website to add the MIRIEL chat widget
 * Usage: <script src="https://your-domain.com/chat-widget/miriel-chat-embed.js"></script>
 */

(function() {
  'use strict';

  // Prevent multiple initializations
  if (window.MIRIEL_CHAT_LOADED) {
    return;
  }
  window.MIRIEL_CHAT_LOADED = true;

  // Default configuration
  const DEFAULT_CONFIG = {
    apiEndpoint: 'https://your-api-domain.com/api/v1/chat_sessions',
    tenantId: '1',
    version: '1.0.0',
    cdnBase: 'https://your-cdn-domain.com/chat-widget',
    theme: 'glassmorphism',
    style: 'drawer',
    position: 'bottom-right', // bottom-right, bottom-left, top-right, top-left
    autoOpen: false,
    welcomeMessage: "Hello! I'm MIRIEL, your AI assistant. How can I help you today?",
    placeholder: 'Ask me anything...',
    title: 'Ask MIRIEL'
  };

  // Merge user config with defaults
  const config = Object.assign({}, DEFAULT_CONFIG, window.MIRIEL_CHAT_CONFIG || {});

  // Generate unique widget ID to avoid conflicts
  const WIDGET_ID = 'miriel-chat-' + Math.random().toString(36).substr(2, 9);

  /**
   * Load CSS dynamically
   */
  function loadCSS(href) {
    return new Promise((resolve, reject) => {
      const link = document.createElement('link');
      link.rel = 'stylesheet';
      link.type = 'text/css';
      link.href = href;
      link.onload = resolve;
      link.onerror = reject;
      
      // Add to head
      document.head.appendChild(link);
    });
  }

  /**
   * Load JavaScript dynamically
   */
  function loadJS(src) {
    return new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.type = 'text/javascript';
      script.src = src;
      script.onload = resolve;
      script.onerror = reject;
      
      // Add to head
      document.head.appendChild(script);
    });
  }

  /**
   * Inject CSS directly into the page
   */
  function injectCSS() {
    const css = `
/* MIRIEL Chat Widget - Embedded Styles */
:root {
  --miriel-primary-color: #2563eb;
  --miriel-primary-hover: #1d4ed8;
  --miriel-background: #ffffff;
  --miriel-surface: #f8fafc;
  --miriel-border: #e2e8f0;
  --miriel-text-primary: #1e293b;
  --miriel-text-secondary: #64748b;
  --miriel-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
  --miriel-shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
}

.miriel-chat-widget {
  position: fixed;
  ${config.position.includes('bottom') ? 'bottom: 20px;' : 'top: 20px;'}
  ${config.position.includes('right') ? 'right: 20px;' : 'left: 20px;'}
  width: 420px;
  height: 600px;
  max-height: 80vh;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  border: 1px solid rgba(226, 232, 240, 0.3);
  border-radius: 20px;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  display: none;
  flex-direction: column;
  z-index: 999999;
  overflow: hidden;
  transform: translateY(calc(100% + 40px)) scale(0.95);
  transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
}

.miriel-chat-widget.open {
  display: flex;
  transform: translateY(0) scale(1);
}

.miriel-chat-toggle {
  position: fixed;
  ${config.position.includes('bottom') ? 'bottom: 30px;' : 'top: 30px;'}
  ${config.position.includes('right') ? 'right: 30px;' : 'left: 30px;'}
  width: 64px;
  height: 64px;
  background: linear-gradient(135deg, var(--miriel-primary-color) 0%, var(--miriel-primary-hover) 100%);
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 20px;
  color: white;
  cursor: pointer;
  box-shadow: 0 8px 32px rgba(31, 38, 135, 0.15), 0 0 20px rgba(99, 102, 241, 0.2);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  z-index: 1000000;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
}

.miriel-chat-toggle:hover {
  transform: translateY(-2px) scale(1.05);
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04), 0 0 30px rgba(99, 102, 241, 0.2);
}

.miriel-chat-toggle:active {
  transform: translateY(0) scale(0.98);
}

.miriel-chat-trigger-icon {
  color: white;
  font-size: 28px;
  filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.1));
}

.miriel-chat-trigger-text {
  color: white;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.5px;
  text-transform: uppercase;
  opacity: 0.95;
  filter: drop-shadow(0 1px 2px rgba(0, 0, 0, 0.1));
}

.miriel-chat-header {
  padding: 20px;
  background: var(--miriel-primary-color);
  color: white;
  border-radius: 16px 16px 0 0;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.miriel-chat-header h3 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
}

.miriel-chat-close {
  background: none;
  border: none;
  color: white;
  font-size: 20px;
  cursor: pointer;
  padding: 0;
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.miriel-chat-messages {
  flex: 1;
  padding: 20px;
  overflow-y: auto;
  max-height: 400px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.miriel-chat-messages::-webkit-scrollbar {
  width: 4px;
}

.miriel-chat-messages::-webkit-scrollbar-track {
  background: var(--miriel-surface);
}

.miriel-chat-messages::-webkit-scrollbar-thumb {
  background: var(--miriel-border);
  border-radius: 2px;
}

.miriel-message {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.miriel-message.user {
  align-items: flex-end;
}

.miriel-message.ai {
  align-items: flex-start;
}

.miriel-message-bubble {
  max-width: 80%;
  padding: 12px 16px;
  border-radius: 18px;
  font-size: 14px;
  line-height: 1.4;
  word-wrap: break-word;
}

.miriel-message.user .miriel-message-bubble {
  background: var(--miriel-primary-color);
  color: white;
  border-bottom-right-radius: 4px;
}

.miriel-message.ai .miriel-message-bubble {
  background: var(--miriel-surface);
  color: var(--miriel-text-primary);
  border-bottom-left-radius: 4px;
}

.miriel-message-sources {
  margin-top: 8px;
  padding: 12px;
  background: #f1f5f9;
  border-radius: 8px;
  max-width: 80%;
}

.miriel-sources-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--miriel-text-secondary);
  margin-bottom: 8px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.miriel-source-item {
  display: block;
  padding: 6px 0;
  font-size: 13px;
  color: var(--miriel-primary-color);
  text-decoration: none;
  border-bottom: 1px solid #e2e8f0;
}

.miriel-source-item:last-child {
  border-bottom: none;
}

.miriel-source-item:hover {
  color: var(--miriel-primary-hover);
}

.miriel-typing-indicator {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 12px 16px;
  background: var(--miriel-surface);
  border-radius: 18px;
  border-bottom-left-radius: 4px;
  max-width: 80%;
}

.miriel-typing-dot {
  width: 8px;
  height: 8px;
  background: var(--miriel-text-secondary);
  border-radius: 50%;
  animation: miriel-typing 1.4s infinite ease-in-out;
}

.miriel-typing-dot:nth-child(2) {
  animation-delay: 0.2s;
}

.miriel-typing-dot:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes miriel-typing {
  0%, 80%, 100% {
    opacity: 0.3;
    transform: scale(0.8);
  }
  40% {
    opacity: 1;
    transform: scale(1);
  }
}

.miriel-chat-input-container {
  padding: 20px;
  border-top: 1px solid var(--miriel-border);
  border-radius: 0 0 16px 16px;
  background: var(--miriel-background);
}

.miriel-chat-input-wrapper {
  display: flex;
  gap: 8px;
  align-items: flex-end;
}

.miriel-chat-input {
  flex: 1;
  resize: none;
  border: 1px solid var(--miriel-border);
  border-radius: 20px;
  padding: 12px 16px;
  font-size: 14px;
  font-family: inherit;
  outline: none;
  transition: border-color 0.2s ease;
  max-height: 100px;
  min-height: 44px;
}

.miriel-chat-input:focus {
  border-color: var(--miriel-primary-color);
}

.miriel-chat-send {
  background: var(--miriel-primary-color);
  color: white;
  border: none;
  border-radius: 50%;
  width: 44px;
  height: 44px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background-color 0.2s ease;
  font-size: 16px;
}

.miriel-chat-send:hover {
  background: var(--miriel-primary-hover);
}

.miriel-chat-send:disabled {
  background: var(--miriel-text-secondary);
  cursor: not-allowed;
}

@media (max-width: 480px) {
  .miriel-chat-widget {
    width: calc(100vw - 20px);
    right: 10px !important;
    left: 10px !important;
    max-height: calc(100vh - 40px);
  }
  
  .miriel-chat-toggle {
    right: 10px !important;
  }
}

.miriel-chat-widget {
  animation: miriel-slideIn 0.3s ease-out;
}

@keyframes miriel-slideIn {
  from {
    opacity: 0;
    transform: translateY(20px) scale(0.95);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}
`;

    const style = document.createElement('style');
    style.type = 'text/css';
    style.textContent = css;
    document.head.appendChild(style);
  }

  /**
   * Initialize the chat widget
   */
  function initializeWidget() {
    // Create the widget HTML
    const widgetHTML = `
      <button class="miriel-chat-toggle" id="${WIDGET_ID}-toggle" aria-label="Open chat">
        <div class="miriel-chat-trigger-icon">✨</div>
        <div class="miriel-chat-trigger-text">AI HELP</div>
      </button>
      <div class="miriel-chat-widget" id="${WIDGET_ID}">
        <div class="miriel-chat-header">
          <h3>${config.title}</h3>
          <button class="miriel-chat-close" id="${WIDGET_ID}-close" aria-label="Close chat">✕</button>
        </div>
        <div class="miriel-chat-messages" id="${WIDGET_ID}-messages"></div>
        <div class="miriel-chat-input-container">
          <div class="miriel-chat-input-wrapper">
            <textarea 
              class="miriel-chat-input" 
              id="${WIDGET_ID}-input"
              placeholder="${config.placeholder}"
              rows="1"
              maxlength="1000"
            ></textarea>
            <button class="miriel-chat-send" id="${WIDGET_ID}-send" aria-label="Send message">➤</button>
          </div>
        </div>
      </div>
    `;

    // Create container and add to page
    const container = document.createElement('div');
    container.innerHTML = widgetHTML;
    document.body.appendChild(container);

    // Initialize widget functionality
    const widget = new MirielChatWidget(WIDGET_ID, config);
    
    // Store reference globally
    window.mirielChat = widget;

    // Auto-open if configured
    if (config.autoOpen) {
      setTimeout(() => widget.open(), 1000);
    }
  }

  /**
   * Simplified Chat Widget Class for Embedded Use
   */
  class MirielChatWidget {
    constructor(widgetId, config) {
      this.widgetId = widgetId;
      this.config = config;
      this.sessionId = null;
      this.isOpen = false;
      this.isTyping = false;
      
      this.initElements();
      this.attachEventListeners();
      this.createSession();
    }

    initElements() {
      this.toggleButton = document.getElementById(this.widgetId + '-toggle');
      this.widget = document.getElementById(this.widgetId);
      this.closeButton = document.getElementById(this.widgetId + '-close');
      this.messagesContainer = document.getElementById(this.widgetId + '-messages');
      this.input = document.getElementById(this.widgetId + '-input');
      this.sendButton = document.getElementById(this.widgetId + '-send');
    }

    attachEventListeners() {
      this.toggleButton.addEventListener('click', () => this.toggleWidget());
      this.closeButton.addEventListener('click', () => this.closeWidget());
      this.sendButton.addEventListener('click', () => this.sendMessage());
      
      this.input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
          e.preventDefault();
          this.sendMessage();
        }
      });
      
      this.input.addEventListener('input', () => this.autoResizeInput());
    }

    toggleWidget() {
      if (this.isOpen) {
        this.closeWidget();
      } else {
        this.openWidget();
      }
    }

    openWidget() {
      this.isOpen = true;
      this.widget.classList.add('open');
      this.toggleButton.style.display = 'none';
      this.input.focus();
      
      if (this.messagesContainer.children.length === 0) {
        this.addMessage('ai', this.config.welcomeMessage);
      }
    }

    closeWidget() {
      this.isOpen = false;
      this.widget.classList.remove('open');
      this.toggleButton.style.display = 'flex';
    }

    autoResizeInput() {
      this.input.style.height = 'auto';
      this.input.style.height = Math.min(this.input.scrollHeight, 100) + 'px';
    }

    async createSession() {
      try {
        const response = await fetch(`${this.config.apiEndpoint}?tenant_id=${this.config.tenantId}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ tenant_id: this.config.tenantId })
        });
        
        if (response.ok) {
          const data = await response.json();
          this.sessionId = data.session_id;
        }
      } catch (error) {
        console.error('Failed to create MIRIEL chat session:', error);
      }
    }

    async sendMessage() {
      const message = this.input.value.trim();
      if (!message || this.isTyping) return;
      
      this.addMessage('user', message);
      this.input.value = '';
      this.autoResizeInput();
      this.showTypingIndicator();
      
      try {
        await this.sendToAPI(message);
      } catch (error) {
        this.hideTypingIndicator();
        this.addMessage('ai', 'Sorry, I encountered an error. Please try again.');
        console.error('MIRIEL chat error:', error);
      }
    }

    async sendToAPI(message) {
      if (!this.sessionId) await this.createSession();
      
      const response = await fetch(`${this.config.apiEndpoint}/${this.sessionId}/messages`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          content: message,
          tenant_id: this.config.tenantId
        })
      });
      
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      
      const data = await response.json();
      this.hideTypingIndicator();
      this.addMessage('ai', data.response, data.sources);
    }

    addMessage(type, content, sources = null) {
      const messageDiv = document.createElement('div');
      messageDiv.className = `miriel-message ${type}`;
      
      const bubbleDiv = document.createElement('div');
      bubbleDiv.className = 'miriel-message-bubble';
      bubbleDiv.textContent = content;
      messageDiv.appendChild(bubbleDiv);
      
      if (sources && sources.length > 0) {
        const sourcesDiv = document.createElement('div');
        sourcesDiv.className = 'miriel-message-sources';
        
        const sourcesTitle = document.createElement('div');
        sourcesTitle.className = 'miriel-sources-title';
        sourcesTitle.textContent = 'Sources';
        sourcesDiv.appendChild(sourcesTitle);
        
        sources.forEach(source => {
          const sourceLink = document.createElement('a');
          sourceLink.className = 'miriel-source-item';
          sourceLink.href = source.url || '#';
          sourceLink.target = '_blank';
          sourceLink.rel = 'noopener noreferrer';
          sourceLink.textContent = source.title || source.url || 'Source';
          sourcesDiv.appendChild(sourceLink);
        });
        
        messageDiv.appendChild(sourcesDiv);
      }
      
      this.messagesContainer.appendChild(messageDiv);
      this.scrollToBottom();
    }

    showTypingIndicator() {
      this.isTyping = true;
      this.sendButton.disabled = true;
      
      const typingDiv = document.createElement('div');
      typingDiv.className = 'miriel-message ai';
      typingDiv.innerHTML = `
        <div class="miriel-typing-indicator">
          <div class="miriel-typing-dot"></div>
          <div class="miriel-typing-dot"></div>
          <div class="miriel-typing-dot"></div>
        </div>
      `;
      typingDiv.id = this.widgetId + '-typing';
      
      this.messagesContainer.appendChild(typingDiv);
      this.scrollToBottom();
    }

    hideTypingIndicator() {
      this.isTyping = false;
      this.sendButton.disabled = false;
      
      const typingIndicator = document.getElementById(this.widgetId + '-typing');
      if (typingIndicator) typingIndicator.remove();
    }

    scrollToBottom() {
      this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
    }

    // Public API
    open() { this.openWidget(); }
    close() { this.closeWidget(); }
    addCustomMessage(type, content, sources = null) {
      this.addMessage(type, content, sources);
    }
  }

  /**
   * Initialize when DOM is ready
   */
  function init() {
    // Inject CSS
    injectCSS();
    
    // Initialize widget
    initializeWidget();
    
    console.log('MIRIEL Chat Widget loaded successfully');
  }

  // Start initialization
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

})();
