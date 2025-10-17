/**
 * MIRIEL Chat Widget
 * Minimal Modern Chat Interface with AI Response and Sources Display
 */

class ChatWidget {
  constructor(options = {}) {
    this.apiEndpoint = options.apiEndpoint || '/api/v1/chat/sessions';
    this.tenantId = options.tenantId || '1';
    this.apiKey = options.apiKey || null;
    this.sessionKey = null;
    this.isTyping = false;
    
    // Widget placement options
    this.container = options.container || null;
    this.style = options.style || 'hero';
    this.compact = options.compact || false;
    this.brandColor = options.brandColor || '#2563eb';
    
    this.init();
  }

  init() {
    this.createWidget();
    this.attachEventListeners();
    this.createSession();
  }

  createWidget() {
    // Create widget container with flexible styling
    const widget = document.createElement('div');
    widget.className = `chat-widget style-${this.style}${this.compact ? ' compact' : ''}`;
    
    // Apply brand color if specified
    if (this.brandColor !== '#2563eb') {
      widget.style.setProperty('--primary-color', this.brandColor);
    }
    
    // Get configuration for dynamic content
    const config = window.MIRIEL_CHAT_CONFIG || {};
    const title = config.title || 'Ask AI Assistant';
    const welcomeMessage = config.welcomeMessage || "Hello! I'm your AI assistant trained on this website. How can I help you today?";
    const placeholder = config.placeholder || 'Ask me anything about this website...';
    
    // Create different layouts based on style
    if (this.style === 'header-banner') {
      widget.innerHTML = `
        <div style="display: flex; align-items: center; gap: 15px;">
          <span style="font-size: 18px;">💬</span>
          <span style="font-weight: 600;">${title}</span>
          <button class="chat-expand-btn" style="background: rgba(255,255,255,0.2); border: 1px solid rgba(255,255,255,0.3); color: white; padding: 8px 16px; border-radius: 20px; cursor: pointer;">Ask Question</button>
        </div>
      `;
    } else if (this.style === 'drawer') {
      // Create trigger button
      const trigger = document.createElement('button');
      trigger.className = 'chat-drawer-trigger';
      trigger.innerHTML = `
        <div class="chat-drawer-trigger-icon">💬</div>
        <div class="chat-drawer-trigger-text">AI HELP</div>
      `;
      
      // Create drawer widget
      widget.innerHTML = `
        <div class="chat-drawer-header">
          <h3 class="chat-drawer-title">${title}</h3>
          <button class="chat-drawer-close">✕</button>
        </div>
        <div class="chat-messages" id="chat-messages"></div>
        <div class="chat-input-container">
          <div class="chat-input-wrapper">
            <textarea 
              class="chat-input" 
              placeholder="${placeholder}"
              rows="1"
              maxlength="1000"
            ></textarea>
            <button class="chat-send" aria-label="Send message">➤</button>
          </div>
        </div>
      `;
      
      // Add trigger to body first
      document.body.appendChild(trigger);
      this.trigger = trigger;
      
    } else {
      widget.innerHTML = `
        <div class="chat-hero-header">
          <h1 class="chat-hero-title">${title}</h1>
          <p class="chat-hero-subtitle">AI assistant trained on this website's content</p>
        </div>
        <div class="chat-messages" id="chat-messages"></div>
        <div class="chat-input-container">
          <div class="chat-input-wrapper">
            <textarea 
              class="chat-input" 
              placeholder="${placeholder}"
              rows="1"
              maxlength="1000"
            ></textarea>
            <button class="chat-send" aria-label="Send message">➤</button>
          </div>
        </div>
      `;
    }

    // Find target container
    let targetContainer;
    if (this.container) {
      targetContainer = document.querySelector(this.container);
    }
    
    if (!targetContainer) {
      targetContainer = document.querySelector('#miriel-chat-container') || 
                       document.querySelector('main') || 
                       document.querySelector('.container') ||
                       document.body;
    }
    
    // Insert widget based on style
    if (this.style === 'floating' || this.style === 'drawer') {
      document.body.appendChild(widget);
    } else if (this.style === 'sidebar') {
      targetContainer.appendChild(widget);
    } else {
      targetContainer.insertBefore(widget, targetContainer.firstChild);
    }
    
    // Store references
    this.widget = widget;
    this.messagesContainer = widget.querySelector('#chat-messages');
    this.input = widget.querySelector('.chat-input');
    this.sendButton = widget.querySelector('.chat-send');
    this.expandButton = widget.querySelector('.chat-expand-btn');
    this.closeButton = widget.querySelector('.chat-drawer-close');
    this.isDrawerOpen = false;
    
    // Add expand functionality for header banner
    if (this.expandButton) {
      this.expandButton.addEventListener('click', () => this.expandHeaderWidget());
    }
    
    // Add drawer functionality
    if (this.style === 'drawer') {
      this.trigger.addEventListener('click', () => this.toggleDrawer());
      if (this.closeButton) {
        this.closeButton.addEventListener('click', () => this.closeDrawer());
      }
      
      // Add escape key listener
      document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && this.isDrawerOpen) {
          this.closeDrawer();
        }
      });
    }
    
    // Add initial welcome message (except for header banner and drawer)
    if (this.style !== 'header-banner' && this.style !== 'drawer') {
      setTimeout(() => {
        this.addMessage('ai', welcomeMessage);
      }, 500);
    }
  }
  
  expandHeaderWidget() {
    // Convert header banner to floating widget when clicked
    this.style = 'floating';
    this.widget.className = 'chat-widget style-floating';
    
    const config = window.MIRIEL_CHAT_CONFIG || {};
    const title = config.title || 'Ask AI Assistant';
    const welcomeMessage = config.welcomeMessage || "Hello! I'm your AI assistant. How can I help you today?";
    const placeholder = config.placeholder || 'Ask me anything...';
    
    this.widget.innerHTML = `
      <div class="chat-hero-header">
        <h1 class="chat-hero-title">${title}</h1>
        <button class="chat-close" style="background: none; border: none; color: white; font-size: 20px; cursor: pointer;">✕</button>
      </div>
      <div class="chat-messages" id="chat-messages"></div>
      <div class="chat-input-container">
        <div class="chat-input-wrapper">
          <textarea 
            class="chat-input" 
            placeholder="${placeholder}"
            rows="1"
            maxlength="1000"
          ></textarea>
          <button class="chat-send" aria-label="Send message">➤</button>
        </div>
      </div>
    `;
    
    // Move to body for floating
    document.body.appendChild(this.widget);
    
    // Re-initialize references
    this.messagesContainer = this.widget.querySelector('#chat-messages');
    this.input = this.widget.querySelector('.chat-input');
    this.sendButton = this.widget.querySelector('.chat-send');
    const closeButton = this.widget.querySelector('.chat-close');
    
    // Add close functionality
    closeButton.addEventListener('click', () => {
      this.widget.remove();
    });
    
    // Re-attach event listeners
    this.attachEventListeners();
    
    // Add welcome message
    this.addMessage('ai', welcomeMessage);
  }

  // Drawer functionality
  toggleDrawer() {
    if (this.isDrawerOpen) {
      this.closeDrawer();
    } else {
      this.openDrawer();
    }
  }

  openDrawer() {
    this.isDrawerOpen = true;
    this.widget.classList.add('open');
    this.trigger.classList.add('open');
    
    // Add welcome message if first time opening
    if (this.messagesContainer.children.length === 0) {
      const config = window.MIRIEL_CHAT_CONFIG || {};
      const welcomeMessage = config.welcomeMessage || "Hello! I'm your AI assistant. How can I help you today?";
      setTimeout(() => {
        this.addMessage('ai', welcomeMessage);
      }, 300);
    }
    
    // Focus input after animation
    setTimeout(() => {
      this.input.focus();
    }, 350);
  }

  closeDrawer() {
    this.isDrawerOpen = false;
    this.widget.classList.remove('open');
    this.trigger.classList.remove('open');
  }

  attachEventListeners() {
    // Send message
    this.sendButton.addEventListener('click', () => this.sendMessage());
    
    // Input handling
    this.input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        this.sendMessage();
      }
    });
    
    // Auto-resize textarea
    this.input.addEventListener('input', () => this.autoResizeInput());
  }

  // Hero widget is always visible - no toggle needed

  autoResizeInput() {
    this.input.style.height = 'auto';
    this.input.style.height = Math.min(this.input.scrollHeight, 100) + 'px';
  }

  async createSession() {
    try {
      // Prepare headers
      const headers = {
        'Content-Type': 'application/json',
      };
      
      // Add API key if available
      if (this.apiKey) {
        headers['X-API-Key'] = this.apiKey;
      }
      
      // Prepare request body
      const requestBody = {
        tenant_id: this.tenantId
      };
      
      console.log('Creating chat session...', { tenantId: this.tenantId, hasApiKey: !!this.apiKey });
      
      const response = await fetch(this.apiEndpoint, {
        method: 'POST',
        headers: headers,
        body: JSON.stringify(requestBody)
      });
      
      if (response.ok) {
        const data = await response.json();
        this.sessionKey = data.session_key;
        console.log('Chat session created:', data.session_key);
      } else {
        const errorText = await response.text();
        console.error('Failed to create session:', response.status, errorText);
        throw new Error(`Failed to create session: ${response.status} ${errorText}`);
      }
    } catch (error) {
      console.error('Failed to create chat session:', error);
      this.addMessage('ai', 'Sorry, I encountered an error connecting to the chat service. Please refresh the page and try again.');
    }
  }

  async sendMessage() {
    const message = this.input.value.trim();
    if (!message || this.isTyping) return;
    
    // Add user message
    this.addMessage('user', message);
    this.input.value = '';
    this.autoResizeInput();
    
    // Show typing indicator
    this.showTypingIndicator();
    
    try {
      await this.sendToAPI(message);
    } catch (error) {
      this.hideTypingIndicator();
      this.addMessage('ai', 'Sorry, I encountered an error. Please try again.');
      console.error('Chat error:', error);
    }
  }

  async sendToAPI(message) {
    if (!this.sessionKey) {
      await this.createSession();
    }
    
    if (!this.sessionKey) {
      throw new Error('No active session available');
    }
    
    // Prepare headers
    const headers = {
      'Content-Type': 'application/json',
    };
    
    // Add API key if available
    if (this.apiKey) {
      headers['X-API-Key'] = this.apiKey;
    }
    
    console.log('Sending message to session:', this.sessionKey);
    
    const response = await fetch(`${this.apiEndpoint}/${this.sessionKey}/messages`, {
      method: 'POST',
      headers: headers,
      body: JSON.stringify({
        content: message
      })
    });
    
    if (!response.ok) {
      const errorText = await response.text();
      console.error('Failed to send message:', response.status, errorText);
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }
    
    const data = await response.json();
    this.hideTypingIndicator();
    
    // Extract response from the API structure
    const aiResponse = data.assistant_message?.content || data.response || 'Sorry, I could not generate a response.';
    const sources = data.source_urls || [];
    
    // Add AI response with sources
    this.addMessage('ai', aiResponse, sources);
  }

  addMessage(type, content, sources = null) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;
    
    const bubbleDiv = document.createElement('div');
    bubbleDiv.className = 'message-bubble';
    
    // Format AI responses with markdown-style rendering
    if (type === 'ai') {
      bubbleDiv.innerHTML = this.formatAIResponse(content);
    } else {
      bubbleDiv.textContent = content;
    }
    
    messageDiv.appendChild(bubbleDiv);
    
    // Add sources if provided
    if (sources && sources.length > 0) {
      const sourcesDiv = document.createElement('div');
      sourcesDiv.className = 'message-sources';
      
      const sourcesTitle = document.createElement('div');
      sourcesTitle.className = 'sources-title';
      sourcesTitle.textContent = 'Sources';
      sourcesDiv.appendChild(sourcesTitle);
      
      sources.forEach((source, index) => {
        const sourceLink = document.createElement('a');
        sourceLink.className = 'source-item';
        
        // Handle both string URLs and source objects
        if (typeof source === 'string') {
          sourceLink.href = source;
          sourceLink.textContent = source;
        } else {
          sourceLink.href = source.url || '#';
          sourceLink.textContent = source.title || source.url || `Source ${index + 1}`;
        }
        
        sourceLink.target = '_blank';
        sourceLink.rel = 'noopener noreferrer';
        sourcesDiv.appendChild(sourceLink);
      });
      
      messageDiv.appendChild(sourcesDiv);
    }
    
    this.messagesContainer.appendChild(messageDiv);
    this.scrollToBottom();
  }

  showTypingIndicator() {
    if (this.isTyping) return;
    
    this.isTyping = true;
    this.sendButton.disabled = true;
    
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message ai';
    typingDiv.innerHTML = `
      <div class="typing-indicator">
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
      </div>
    `;
    typingDiv.id = 'typing-indicator';
    
    this.messagesContainer.appendChild(typingDiv);
    this.scrollToBottom();
  }

  hideTypingIndicator() {
    this.isTyping = false;
    this.sendButton.disabled = false;
    
    const typingIndicator = document.getElementById('typing-indicator');
    if (typingIndicator) {
      typingIndicator.remove();
    }
  }

  scrollToBottom() {
    this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
  }

  formatAIResponse(content) {
    // Escape HTML to prevent XSS, then apply formatting
    let formatted = content
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');

    // Format headers (### Header)
    formatted = formatted.replace(/^###\s+(.+)$/gm, '<h3 class="ai-header">$1</h3>');
    formatted = formatted.replace(/^##\s+(.+)$/gm, '<h2 class="ai-header ai-header-large">$1</h2>');
    formatted = formatted.replace(/^\*\*(.+)\*\*$/gm, '<h3 class="ai-header">$1</h3>');

    // Format bold text (**text**)
    formatted = formatted.replace(/\*\*([^*]+)\*\*/g, '<strong class="ai-bold">$1</strong>');

    // Format italic text (*text*)
    formatted = formatted.replace(/\*([^*]+)\*/g, '<em class="ai-italic">$1</em>');

    // Format numbered lists (1. item)
    formatted = formatted.replace(/^(\d+\.\s+)(.+)$/gm, '<div class="ai-list-item ai-numbered-item"><span class="ai-list-number">$1</span>$2</div>');

    // Format bullet points (- item)
    formatted = formatted.replace(/^-\s+(.+)$/gm, '<div class="ai-list-item ai-bullet-item"><span class="ai-bullet">•</span>$1</div>');

    // Format line breaks
    formatted = formatted.replace(/\n\n/g, '</p><p class="ai-paragraph">');
    formatted = formatted.replace(/\n/g, '<br>');

    // Wrap in paragraph if not already wrapped
    if (!formatted.includes('<h2>') && !formatted.includes('<h3>') && !formatted.includes('<div class="ai-list-item">')) {
      formatted = '<p class="ai-paragraph">' + formatted + '</p>';
    } else {
      // Add paragraph wrapper for text that's not in headers or lists
      formatted = formatted.replace(/^([^<][^<>]*(?:<(?:strong|em|br)[^>]*>[^<>]*)*[^>])$/gm, '<p class="ai-paragraph">$1</p>');
    }

    return formatted;
  }

  // Public methods for external control
  open() {
    this.openWidget();
  }

  close() {
    this.closeWidget();
  }

  addCustomMessage(type, content, sources = null) {
    this.addMessage(type, content, sources);
  }
}

// Make ChatWidget available globally for manual initialization
window.ChatWidget = ChatWidget;

// Auto-initialize when DOM is ready (unless manual init is requested)
document.addEventListener('DOMContentLoaded', () => {
  // Skip auto-init if manual initialization is requested
  if (window.MIRIEL_MANUAL_INIT) {
    return;
  }
  
  // Check if chat widget should be initialized
  const chatConfig = window.MIRIEL_CHAT_CONFIG || {};
  
  // Initialize chat widget
  window.mirielChat = new ChatWidget({
    apiEndpoint: chatConfig.apiEndpoint || '/api/v1/chat/sessions',
    tenantId: chatConfig.tenantId || '1',
    style: chatConfig.style || 'drawer'
  });
});

// Export for module usage
if (typeof module !== 'undefined' && module.exports) {
  module.exports = ChatWidget;
}

// Example usage:
/*
<!-- Include in your HTML -->
<link rel="stylesheet" href="chat-widget.css">
<script src="chat-widget.js"></script>

<!-- Optional: Configure before the script loads -->
<script>
window.MIRIEL_CHAT_CONFIG = {
  apiEndpoint: 'https://your-api.com/api/v1/chat_sessions',
  tenantId: 'your-tenant-id'
};
</script>

<!-- Manual initialization (if not using auto-init) -->
<script>
const chat = new ChatWidget({
  apiEndpoint: '/api/v1/chat_sessions',
  tenantId: '1'
});
</script>
*/
