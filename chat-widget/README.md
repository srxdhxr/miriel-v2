# MIRIEL Chat Widget - Embeddable Integration Guide

A minimal, modern chat widget that can be embedded on any website with just one line of code.

## 🚀 Quick Start

### Option 1: One-Line Embed (Recommended)

Simply add this script tag to your website:

```html
<script>
  window.MIRIEL_CHAT_CONFIG = {
    apiEndpoint: "https://your-api-domain.com/api/v1/chat_sessions",
    tenantId: "your-tenant-id",
  };
</script>
<script src="https://your-cdn-domain.com/chat-widget/miriel-chat-embed.js"></script>
```

### Option 2: Manual Integration

Include both files in your HTML:

```html
<link rel="stylesheet" href="chat-widget.css" />
<script src="chat-widget.js"></script>
```

## ⚙️ Configuration Options

Configure the widget by setting `window.MIRIEL_CHAT_CONFIG` before loading the script:

```javascript
window.MIRIEL_CHAT_CONFIG = {
  // Required
  apiEndpoint: "https://your-api-domain.com/api/v1/chat_sessions",
  tenantId: "your-tenant-id",

  // Optional
  position: "bottom-right", // bottom-right, bottom-left, top-right, top-left
  autoOpen: false, // Auto-open widget on page load
  welcomeMessage:
    "Hello! I'm MIRIEL, your AI assistant. How can I help you today?",
  placeholder: "Ask me anything...",
  title: "Ask MIRIEL",
  theme: "default", // Future: support for custom themes
};
```

## 📁 File Structure

```
chat-widget/
├── chat-widget.css           # Standalone CSS (manual integration)
├── chat-widget.js            # Standalone JS (manual integration)
├── miriel-chat-embed.js      # All-in-one embeddable script
└── README.md                 # This documentation
```

## 🎨 Features

### ✨ Modern Design

- Clean, minimal interface with smooth animations
- Responsive design (desktop and mobile)
- Multiple positioning options
- Modern color scheme with CSS custom properties

### 💬 Chat Functionality

- Real-time messaging with typing indicators
- Auto-expanding text input
- Session management with MIRIEL API
- Error handling and user feedback

### 📚 Sources Display

- **Sources appear below AI responses**
- Clean, organized display of reference sources
- Clickable links that open in new tabs
- Properly styled with subtle backgrounds

### 🔧 Developer-Friendly

- No dependencies required
- Namespace isolation (no conflicts)
- Public API for programmatic control
- Comprehensive error handling

## 🔗 API Integration

The widget connects to your MIRIEL backend API with these endpoints:

### Create Session

```
POST /api/v1/chat_sessions?tenant_id={tenantId}
```

### Send Message

```
POST /api/v1/chat_sessions/{sessionId}/messages
Body: {
  "content": "user message",
  "tenant_id": "tenant-id"
}
```

Expected response format:

```json
{
  "response": "AI response text",
  "sources": [
    {
      "title": "Source Title",
      "url": "https://example.com/source"
    }
  ]
}
```

## 🎯 Deployment Options

### CDN Deployment

1. Upload `miriel-chat-embed.js` to your CDN
2. Update the script URL in your integration code
3. Configure API endpoint and tenant ID

### Self-Hosted

1. Host files on your own server
2. Update paths in integration code
3. Ensure CORS is configured for API calls

## 🎮 Programmatic Control

After the widget loads, you can control it programmatically:

```javascript
// Open/close widget
window.mirielChat.open();
window.mirielChat.close();

// Add custom messages
window.mirielChat.addCustomMessage("ai", "Custom message from API");
window.mirielChat.addCustomMessage("ai", "Message with sources", [
  { title: "Source 1", url: "https://example.com" },
]);
```

## 🔒 Security Considerations

### CORS Configuration

Ensure your API server allows requests from domains where the widget is embedded:

```javascript
// Example Express.js CORS setup
app.use(
  cors({
    origin: ["https://client-domain.com", "https://another-domain.com"],
    credentials: true,
  })
);
```

### Content Security Policy

If using CSP, allow the widget domain:

```html
<meta
  http-equiv="Content-Security-Policy"
  content="script-src 'self' https://your-cdn-domain.com;"
/>
```

## 📱 Browser Support

- Chrome 60+
- Firefox 60+
- Safari 12+
- Edge 79+

## 🎨 Customization

### CSS Custom Properties

Override the default theme by setting CSS variables:

```css
:root {
  --miriel-primary-color: #your-brand-color;
  --miriel-primary-hover: #your-brand-hover-color;
  /* ... other variables */
}
```

### Custom Positioning

Position the widget anywhere using the `position` config:

```javascript
window.MIRIEL_CHAT_CONFIG = {
  position: "bottom-left", // or top-right, top-left
};
```

## 🚀 Performance

- **Lazy Loading**: Widget only loads when script executes
- **Minimal Bundle**: ~15KB gzipped for full functionality
- **No Dependencies**: Pure vanilla JavaScript
- **Efficient**: Uses modern web APIs and optimization techniques

## 🐛 Troubleshooting

### Widget Not Appearing

1. Check console for JavaScript errors
2. Verify API endpoint is accessible
3. Ensure CORS is configured correctly

### API Connection Issues

1. Check network tab for failed requests
2. Verify tenant ID is correct
3. Test API endpoints manually

### Styling Conflicts

1. Check for CSS conflicts with host site
2. Verify widget uses namespaced classes
3. Check z-index values

## 📞 Support

For integration support or custom requirements, please contact your MIRIEL team.

---

**Version**: 1.0.0  
**Last Updated**: ${new Date().toISOString().split('T')[0]}
