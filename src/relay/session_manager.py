#!/usr/bin/env python3
"""
Session management for relay connections

Tracks client and controller sessions, connection metadata, and activity.
"""
from typing import Dict, Optional, List
from datetime import datetime, timedelta
from collections import defaultdict


class SessionInfo:
    """Information about a connection session"""
    
    def __init__(self, session_id: str, session_type: str, metadata: dict = None):
        self.session_id = session_id
        self.session_type = session_type  # 'client' or 'controller'
        self.metadata = metadata or {}
        self.created_at = datetime.now()
        self.last_activity = datetime.now()
        self.message_count = 0
        self.error_count = 0
    
    def update_activity(self):
        """Update last activity timestamp"""
        self.last_activity = datetime.now()
    
    def increment_messages(self):
        """Increment message counter"""
        self.message_count += 1
        self.update_activity()
    
    def increment_errors(self):
        """Increment error counter"""
        self.error_count += 1
        self.update_activity()
    
    def get_session_duration(self) -> float:
        """Get session duration in seconds"""
        return (datetime.now() - self.created_at).total_seconds()
    
    def get_idle_time(self) -> float:
        """Get time since last activity in seconds"""
        return (datetime.now() - self.last_activity).total_seconds()
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "session_id": self.session_id,
            "type": self.session_type,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "last_activity": self.last_activity.isoformat(),
            "duration_seconds": self.get_session_duration(),
            "idle_seconds": self.get_idle_time(),
            "message_count": self.message_count,
            "error_count": self.error_count
        }


class SessionManager:
    """Manages all relay sessions"""
    
    def __init__(self):
        self.sessions: Dict[str, SessionInfo] = {}
        self.controller_sessions: Dict[str, str] = {}  # controller_id -> session_id
        self.client_to_controller: Dict[str, str] = {}  # client_session_id -> controller_id
    
    def create_client_session(self, session_id: str, controller_id: str, metadata: dict = None) -> SessionInfo:
        """Create a new client session"""
        session = SessionInfo(session_id, "client", metadata)
        self.sessions[session_id] = session
        
        if controller_id:
            self.client_to_controller[session_id] = controller_id
        
        return session
    
    def create_controller_session(self, session_id: str, controller_id: str, metadata: dict = None) -> SessionInfo:
        """Create a new controller session"""
        session = SessionInfo(session_id, "controller", metadata)
        session.metadata["controller_id"] = controller_id
        
        self.sessions[session_id] = session
        self.controller_sessions[controller_id] = session_id
        
        return session
    
    def get_session(self, session_id: str) -> Optional[SessionInfo]:
        """Get session by ID"""
        return self.sessions.get(session_id)
    
    def get_controller_session(self, controller_id: str) -> Optional[SessionInfo]:
        """Get controller session by controller ID"""
        session_id = self.controller_sessions.get(controller_id)
        if session_id:
            return self.sessions.get(session_id)
        return None
    
    def remove_session(self, session_id: str):
        """Remove a session"""
        session = self.sessions.get(session_id)
        
        if session:
            # Clean up mappings
            if session.session_type == "controller":
                controller_id = session.metadata.get("controller_id")
                if controller_id and controller_id in self.controller_sessions:
                    del self.controller_sessions[controller_id]
            
            elif session.session_type == "client":
                if session_id in self.client_to_controller:
                    del self.client_to_controller[session_id]
            
            # Remove session
            del self.sessions[session_id]
    
    def get_client_controller(self, client_session_id: str) -> Optional[str]:
        """Get the controller ID for a client session"""
        return self.client_to_controller.get(client_session_id)
    
    def get_controller_clients(self, controller_id: str) -> List[str]:
        """Get all client session IDs connected to a controller"""
        return [
            sid for sid, cid in self.client_to_controller.items()
            if cid == controller_id
        ]
    
    def get_stats(self) -> dict:
        """Get overall session statistics"""
        client_sessions = [s for s in self.sessions.values() if s.session_type == "client"]
        controller_sessions = [s for s in self.sessions.values() if s.session_type == "controller"]
        
        total_messages = sum(s.message_count for s in self.sessions.values())
        total_errors = sum(s.error_count for s in self.sessions.values())
        
        return {
            "total_sessions": len(self.sessions),
            "client_sessions": len(client_sessions),
            "controller_sessions": len(controller_sessions),
            "total_messages": total_messages,
            "total_errors": total_errors,
            "active_controllers": len(self.controller_sessions)
        }
    
    def get_all_sessions(self) -> List[dict]:
        """Get all sessions as dictionaries"""
        return [session.to_dict() for session in self.sessions.values()]
    
    def cleanup_idle_sessions(self, idle_timeout_seconds: int = 300):
        """Remove sessions that have been idle for too long"""
        now = datetime.now()
        idle_sessions = []
        
        for session_id, session in self.sessions.items():
            if (now - session.last_activity).total_seconds() > idle_timeout_seconds:
                idle_sessions.append(session_id)
        
        for session_id in idle_sessions:
            self.remove_session(session_id)
        
        return len(idle_sessions)


# Global session manager instance
session_manager = SessionManager()
