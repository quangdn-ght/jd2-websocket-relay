#!/usr/bin/env python3
"""
JDownloader WebSocket Relay - Main Entry Point

This is the main entry point for the JDownloader WebSocket Relay service.
It initializes the FastAPI application with uvicorn server.
"""
import argparse
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

import uvicorn
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def main():
    """Main entry point for the relay server"""
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="JDownloader WebSocket Relay Server")
    parser.add_argument("--dev", action="store_true", 
                       help="Enable development mode (auto-reload on file changes)")
    parser.add_argument("--host", type=str, 
                       help="Host to bind to (default: from .env or 0.0.0.0)")
    parser.add_argument("--port", type=int, 
                       help="Port to bind to (default: from .env or 8080)")
    args = parser.parse_args()
    
    # Get configuration from environment, override with CLI args
    host = args.host or os.getenv("HOST", "0.0.0.0")
    port = args.port or int(os.getenv("PORT", "8080"))
    log_level = os.getenv("LOG_LEVEL", "info").lower()
    
    # Enable reload if --dev flag is set or RELOAD env var is true
    reload = args.dev or (os.getenv("RELOAD", "false").lower() == "true")
    
    # Display startup information
    print("=" * 70)
    print("🚀 JDownloader WebSocket Relay Server")
    print("=" * 70)
    print(f"📡 Host: {host}")
    print(f"🔌 Port: {port}")
    print(f"📝 Log Level: {log_level}")
    print(f"🔄 Auto-reload: {reload}")
    print()
    print("📍 Endpoints:")
    print(f"   🌐 Web UI:        http://localhost:{port}/")
    print(f"   🎨 Demo Client:   http://localhost:{port}/demo")
    print(f"   📚 API Docs:      http://localhost:{port}/docs")
    print(f"   ❤️  Health Check:  http://localhost:{port}/health")
    print(f"   🔌 WebSocket:     ws://localhost:{port}/ws/client")
    print()
    print("=" * 70)
    print("Press CTRL+C to stop the server")
    print("=" * 70)
    print()
    
    # Check for required environment variables
    jd_email = os.getenv("JDOWNLOADER_EMAIL")
    jd_password = os.getenv("JDOWNLOADER_PASSWORD")
    
    if not jd_email or not jd_password:
        print("⚠️  WARNING: JDownloader credentials not configured!")
        print("   Set JDOWNLOADER_EMAIL and JDOWNLOADER_PASSWORD in .env file")
        print("   The server will start but JDownloader integration may not work.")
        print()
    else:
        print(f"✅ JDownloader account: {jd_email}")
        print()
    
    # Start uvicorn server
    try:
        uvicorn.run(
            "src.relay.relay_server:app",
            host=host,
            port=port,
            log_level=log_level,
            reload=reload,
            access_log=True
        )
    except KeyboardInterrupt:
        print("\n👋 Server stopped by user")
    except Exception as e:
        print(f"\n❌ Server error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
