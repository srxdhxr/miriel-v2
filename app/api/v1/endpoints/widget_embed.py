"""
Widget embed endpoints for generating tenant-specific embeddable scripts
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.tenant import Tenant

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/{tenant_id}/embed.js")
def get_tenant_embed_script(
    tenant_id: int,
    db: Session = Depends(get_db)
):
    """Generate tenant-specific embed script"""
    logger.info(f"Generating embed script for tenant: {tenant_id}")
    
    tenant = db.query(Tenant).filter(
        Tenant.id == tenant_id,
        Tenant.status == 'active'
    ).first()

    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found or inactive")
    
    embed_script = f"""
(function() {{
  if (window.MIRIEL_CHAT_LOADED) return;
  window.MIRIEL_CHAT_LOADED = true;

  window.MIRIEL_CHAT_CONFIG = {{
    apiEndpoint: 'http://localhost:8000/api/v1/chat/sessions',
    tenantId: '{tenant_id}',
    title: 'Ask {tenant.name}',
    welcomeMessage: "Hello! I'm your {tenant.name} AI assistant. How can I help you today?",
    placeholder: 'Ask me anything...',
    style: 'drawer',
    position: 'bottom-right'
  }};
  
  // Disable auto-initialization
  window.MIRIEL_MANUAL_INIT = true;

  function initializeWidget() {{
    // Load CSS
    var link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = 'http://localhost:8000/static/chat-widget/chat-widget.css';
    document.head.appendChild(link);
    
    // Load JS and initialize when ready
    var script = document.createElement('script');
    script.src = 'http://localhost:8000/static/chat-widget/chat-widget.js';
    script.onload = function() {{
      console.log('🔧 Script loaded, ChatWidget available:', typeof window.ChatWidget);
      // Force initialization after script loads
      if (window.ChatWidget) {{
        console.log('🔧 Creating ChatWidget instance...');
        
        // Create widget configuration
        const widgetConfig = Object.assign({{}}, window.MIRIEL_CHAT_CONFIG);
        
        // Add API key if available (for production use)
        // widgetConfig.apiKey = 'your-api-key-here'; // Uncomment and set for production
        
        window.mirielChat = new window.ChatWidget(widgetConfig);
        console.log('🔧 Widget instance created:', window.mirielChat);
      }} else {{
        console.error('❌ ChatWidget class not found after script load');
      }}
    }};
    script.onerror = function(error) {{
      console.error('❌ Failed to load chat-widget.js:', error);
    }};
    document.head.appendChild(script);
  }}

  if (document.readyState === 'loading') {{
    document.addEventListener('DOMContentLoaded', initializeWidget);
  }} else {{
    initializeWidget();
  }}
}})();
"""
    
    
    return Response(
        content=embed_script,
        media_type="application/javascript",
        headers={"Cache-Control": "public, max-age=3600"}
    )