#!/usr/bin/env python3
"""
Unit tests for JDownloader WebSocket Relay Server

Run with: pytest tests/test_relay.py
"""
import pytest
import asyncio
from fastapi.testclient import TestClient
from src.relay.relay_server import app, manager


@pytest.fixture
def client():
    """Create test client"""
    return TestClient(app)


@pytest.fixture
def cleanup():
    """Cleanup connections after tests"""
    yield
    # Clear all connections
    manager.web_clients.clear()
    manager.controllers.clear()
    manager.client_to_controller.clear()
    manager.controller_to_clients.clear()
    manager.controller_metadata.clear()


class TestHealthEndpoint:
    """Tests for /health endpoint"""
    
    def test_health_check(self, client):
        """Test health check returns 200"""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "service" in data
        assert "web_clients" in data
        assert "controllers" in data
    
    def test_health_check_structure(self, client):
        """Test health check response structure"""
        response = client.get("/health")
        data = response.json()
        
        assert isinstance(data["web_clients"], int)
        assert isinstance(data["controllers"], int)
        assert isinstance(data["controllers_status"], list)
        assert "timestamp" in data


class TestControllersEndpoint:
    """Tests for /controllers endpoint"""
    
    def test_list_controllers_empty(self, client, cleanup):
        """Test listing controllers when none connected"""
        response = client.get("/controllers")
        assert response.status_code == 200
        
        data = response.json()
        assert data["controllers"] == []
        assert "timestamp" in data
    
    def test_list_controllers_structure(self, client):
        """Test controllers response structure"""
        response = client.get("/controllers")
        data = response.json()
        
        assert isinstance(data["controllers"], list)
        assert "timestamp" in data


class TestRootEndpoint:
    """Tests for root endpoint"""
    
    def test_root_returns_html(self, client):
        """Test root endpoint returns HTML"""
        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert b"JDownloader" in response.content
    
    def test_demo_endpoint(self, client):
        """Test demo endpoint exists"""
        response = client.get("/demo")
        # May return 404 if file doesn't exist, or 200 if it does
        assert response.status_code in [200, 404]


class TestConnectionManager:
    """Tests for RelayConnectionManager"""
    
    def test_manager_initialization(self):
        """Test manager initializes correctly"""
        assert isinstance(manager.web_clients, dict)
        assert isinstance(manager.controllers, dict)
        assert isinstance(manager.client_to_controller, dict)
        assert isinstance(manager.controller_to_clients, dict)
    
    def test_list_controllers(self, cleanup):
        """Test list_controllers method"""
        controllers = manager.list_controllers()
        assert isinstance(controllers, list)


class TestConfiguration:
    """Tests for configuration module"""
    
    def test_config_import(self):
        """Test configuration can be imported"""
        from src.relay.config import config
        assert config is not None
        assert hasattr(config, "HOST")
        assert hasattr(config, "PORT")
    
    def test_config_values(self):
        """Test configuration has expected values"""
        from src.relay.config import config
        assert isinstance(config.HOST, str)
        assert isinstance(config.PORT, int)
        assert isinstance(config.API_KEY_ENABLED, bool)


class TestAuthentication:
    """Tests for authentication module"""
    
    def test_auth_import(self):
        """Test authentication can be imported"""
        from src.relay.auth import validate_controller_id
        assert validate_controller_id is not None
    
    def test_controller_id_validation(self):
        """Test controller ID validation"""
        from src.relay.auth import validate_controller_id
        from fastapi import HTTPException
        
        # Valid IDs
        assert validate_controller_id("valid-id") == True
        assert validate_controller_id("valid_id_123") == True
        assert validate_controller_id("valid.id") == True
        
        # Invalid IDs
        with pytest.raises(HTTPException):
            validate_controller_id("")  # Empty
        
        with pytest.raises(HTTPException):
            validate_controller_id("ab")  # Too short
        
        with pytest.raises(HTTPException):
            validate_controller_id("invalid id")  # Space
        
        with pytest.raises(HTTPException):
            validate_controller_id("invalid@id")  # Invalid char


class TestSessionManager:
    """Tests for session management"""
    
    def test_session_manager_import(self):
        """Test session manager can be imported"""
        from src.relay.session_manager import session_manager
        assert session_manager is not None
    
    def test_create_client_session(self):
        """Test creating client session"""
        from src.relay.session_manager import session_manager
        
        session = session_manager.create_client_session(
            "test-client-1",
            "test-controller",
            {"test": "metadata"}
        )
        
        assert session is not None
        assert session.session_id == "test-client-1"
        assert session.session_type == "client"
        
        # Cleanup
        session_manager.remove_session("test-client-1")
    
    def test_create_controller_session(self):
        """Test creating controller session"""
        from src.relay.session_manager import session_manager
        
        session = session_manager.create_controller_session(
            "test-ctrl-1",
            "controller-1",
            {"name": "Test Controller"}
        )
        
        assert session is not None
        assert session.session_id == "test-ctrl-1"
        assert session.session_type == "controller"
        
        # Cleanup
        session_manager.remove_session("test-ctrl-1")
    
    def test_get_stats(self):
        """Test getting session statistics"""
        from src.relay.session_manager import session_manager
        
        stats = session_manager.get_stats()
        assert isinstance(stats, dict)
        assert "total_sessions" in stats
        assert "client_sessions" in stats
        assert "controller_sessions" in stats


# Integration tests would require WebSocket client
# These are basic unit tests for the HTTP endpoints


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
