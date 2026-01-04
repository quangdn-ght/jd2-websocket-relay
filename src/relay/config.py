#!/usr/bin/env python3
"""
Configuration management for JDownloader WebSocket Relay

Loads configuration from environment variables with sensible defaults.
"""
import os
from pathlib import Path
from typing import List, Optional
from dotenv import load_dotenv


# Load .env file if it exists
env_file = Path(__file__).parent.parent.parent / ".env"
if env_file.exists():
    load_dotenv(env_file)


class RelayConfig:
    """Configuration for the relay server"""
    
    # Server Configuration
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8080"))
    
    # Relay Configuration
    RELAY_NAME: str = os.getenv("RELAY_NAME", "JD2-Relay-Server")
    RELAY_ENVIRONMENT: str = os.getenv("RELAY_ENVIRONMENT", "development")
    
    # Authentication
    API_KEY_ENABLED: bool = os.getenv("API_KEY_ENABLED", "false").lower() == "true"
    API_KEY: Optional[str] = os.getenv("API_KEY")
    
    # Controller Allowlist
    CONTROLLER_ALLOWLIST_RAW: str = os.getenv("CONTROLLER_ALLOWLIST", "")
    CONTROLLER_ALLOWLIST: List[str] = [
        c.strip() for c in CONTROLLER_ALLOWLIST_RAW.split(",") if c.strip()
    ]
    
    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "true"
    RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
    
    # CORS Settings
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "*")
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "info").lower()
    
    @classmethod
    def is_controller_allowed(cls, controller_id: str) -> bool:
        """Check if a controller is allowed to connect"""
        if not cls.CONTROLLER_ALLOWLIST:
            # Empty allowlist = allow all
            return True
        return controller_id in cls.CONTROLLER_ALLOWLIST
    
    @classmethod
    def validate_api_key(cls, api_key: str) -> bool:
        """Validate API key if authentication is enabled"""
        if not cls.API_KEY_ENABLED:
            return True
        
        if not cls.API_KEY:
            # API key enabled but not configured - reject all
            return False
        
        return api_key == cls.API_KEY
    
    @classmethod
    def get_cors_origins(cls) -> list:
        """Get CORS origins as a list"""
        if cls.CORS_ORIGINS == "*":
            return ["*"]
        return [origin.strip() for origin in cls.CORS_ORIGINS.split(",") if origin.strip()]
    
    @classmethod
    def display_config(cls):
        """Display current configuration (without sensitive values)"""
        print("=" * 60)
        print("🔧 Relay Server Configuration")
        print("=" * 60)
        print(f"Server: {cls.HOST}:{cls.PORT}")
        print(f"Relay Name: {cls.RELAY_NAME}")
        print(f"Environment: {cls.RELAY_ENVIRONMENT}")
        print(f"API Key Auth: {'Enabled' if cls.API_KEY_ENABLED else 'Disabled'}")
        if cls.CONTROLLER_ALLOWLIST:
            print(f"Controller Allowlist: {len(cls.CONTROLLER_ALLOWLIST)} controllers")
        else:
            print("Controller Allowlist: All controllers allowed")
        print(f"Rate Limiting: {'Enabled' if cls.RATE_LIMIT_ENABLED else 'Disabled'}")
        if cls.RATE_LIMIT_ENABLED:
            print(f"Rate Limit: {cls.RATE_LIMIT_PER_MINUTE} requests/minute")
        print(f"Log Level: {cls.LOG_LEVEL}")
        print("=" * 60)


# Create a singleton instance
config = RelayConfig()


if __name__ == "__main__":
    # Display config when run directly
    config.display_config()
