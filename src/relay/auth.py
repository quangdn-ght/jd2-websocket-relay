#!/usr/bin/env python3
"""
Authentication and authorization module for JDownloader WebSocket Relay

Handles API key validation, controller authentication, and access control.
"""
from typing import Optional
from datetime import datetime
from fastapi import HTTPException, Query, Header
from src.relay.config import config


class AuthenticationError(Exception):
    """Authentication failed"""
    pass


class AuthorizationError(Exception):
    """Authorization failed"""
    pass


def validate_api_key(api_key: Optional[str] = Header(None, alias="X-API-Key")) -> bool:
    """
    Validate API key from request header
    
    Args:
        api_key: API key from X-API-Key header
        
    Returns:
        True if valid or auth disabled
        
    Raises:
        HTTPException: If API key is invalid
    """
    if not config.API_KEY_ENABLED:
        return True
    
    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="API key required. Provide X-API-Key header."
        )
    
    if not config.validate_api_key(api_key):
        raise HTTPException(
            status_code=403,
            detail="Invalid API key"
        )
    
    return True


def authorize_controller(controller_id: str) -> bool:
    """
    Check if a controller is authorized to connect
    
    Args:
        controller_id: The controller identifier
        
    Returns:
        True if authorized
        
    Raises:
        HTTPException: If controller is not authorized
    """
    if not config.is_controller_allowed(controller_id):
        raise HTTPException(
            status_code=403,
            detail=f"Controller '{controller_id}' is not authorized. Contact administrator."
        )
    
    return True


def validate_controller_id(controller_id: str) -> bool:
    """
    Validate controller ID format
    
    Args:
        controller_id: The controller identifier
        
    Returns:
        True if valid
        
    Raises:
        HTTPException: If format is invalid
    """
    # Must be alphanumeric with hyphens, underscores, or dots
    # Length between 3-64 characters
    if not controller_id:
        raise HTTPException(
            status_code=400,
            detail="Controller ID is required"
        )
    
    if len(controller_id) < 3 or len(controller_id) > 64:
        raise HTTPException(
            status_code=400,
            detail="Controller ID must be between 3 and 64 characters"
        )
    
    import re
    if not re.match(r'^[a-zA-Z0-9._-]+$', controller_id):
        raise HTTPException(
            status_code=400,
            detail="Controller ID can only contain alphanumeric characters, dots, hyphens, and underscores"
        )
    
    return True


class SessionManager:
    """Manage client and controller sessions"""
    
    def __init__(self):
        self.sessions = {}
    
    def create_session(self, session_id: str, session_type: str, metadata: dict = None):
        """Create a new session"""
        self.sessions[session_id] = {
            "type": session_type,
            "created_at": datetime.now().isoformat(),
            "metadata": metadata or {},
            "last_activity": datetime.now().isoformat()
        }
    
    def get_session(self, session_id: str) -> Optional[dict]:
        """Get session information"""
        return self.sessions.get(session_id)
    
    def update_activity(self, session_id: str):
        """Update last activity timestamp"""
        if session_id in self.sessions:
            self.sessions[session_id]["last_activity"] = datetime.now().isoformat()
    
    def remove_session(self, session_id: str):
        """Remove a session"""
        if session_id in self.sessions:
            del self.sessions[session_id]
    
    def get_all_sessions(self) -> dict:
        """Get all sessions"""
        return self.sessions


# Global session manager instance
session_manager = SessionManager()
