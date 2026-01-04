#!/usr/bin/env python3
"""
JDownloader WebSocket Relay Server

Cloud-based relay service that connects web clients to local JDownloader instances.
Supports multiple users and multiple JDownloader instances.
"""
import asyncio
import json
import uuid
from typing import Dict, Set, Optional, List
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query, Depends, Body
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn
from collections import defaultdict
import myjdapi

# Import configuration and security modules
from src.relay.config import config
from src.relay.auth import validate_api_key, authorize_controller, validate_controller_id
from src.relay.session_manager import session_manager
from src.relay.metrics import metrics_collector, get_metrics_summary


app = FastAPI(
    title="JDownloader WebSocket Relay",
    description="Cloud relay service for accessing JDownloader instances",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RelayConnectionManager:
    """Manages connections between web clients and local controllers"""
    
    def __init__(self):
        # Web clients connected (client_id -> websocket)
        self.web_clients: Dict[str, WebSocket] = {}
        
        # Local controllers connected (controller_id -> websocket)
        self.controllers: Dict[str, WebSocket] = {}
        
        # Mapping of web clients to their controller (client_id -> controller_id)
        self.client_to_controller: Dict[str, str] = {}
        
        # Mapping of controllers to their clients (controller_id -> set of client_ids)
        self.controller_to_clients: Dict[str, Set[str]] = defaultdict(set)
        
        # Controller metadata (controller_id -> metadata dict)
        self.controller_metadata: Dict[str, dict] = {}
    
    async def connect_web_client(self, websocket: WebSocket, controller_id: Optional[str] = None) -> str:
        """Register a new web client"""
        await websocket.accept()
        
        client_id = str(uuid.uuid4())
        self.web_clients[client_id] = websocket
        
        if controller_id and controller_id in self.controllers:
            self.client_to_controller[client_id] = controller_id
            self.controller_to_clients[controller_id].add(client_id)
        
        return client_id
    
    async def connect_controller(self, websocket: WebSocket, controller_id: str, metadata: dict = None) -> bool:
        """Register a local controller"""
        await websocket.accept()
        
        self.controllers[controller_id] = websocket
        self.controller_metadata[controller_id] = metadata or {}
        
        return True
    
    def disconnect_web_client(self, client_id: str):
        """Remove a web client"""
        if client_id in self.web_clients:
            del self.web_clients[client_id]
        
        if client_id in self.client_to_controller:
            controller_id = self.client_to_controller[client_id]
            self.controller_to_clients[controller_id].discard(client_id)
            del self.client_to_controller[client_id]
    
    def disconnect_controller(self, controller_id: str):
        """Remove a controller and notify its clients"""
        if controller_id in self.controllers:
            del self.controllers[controller_id]
        
        if controller_id in self.controller_metadata:
            del self.controller_metadata[controller_id]
        
        # Notify all connected clients
        if controller_id in self.controller_to_clients:
            for client_id in self.controller_to_clients[controller_id]:
                if client_id in self.client_to_controller:
                    del self.client_to_controller[client_id]
            del self.controller_to_clients[controller_id]
    
    async def forward_to_controller(self, client_id: str, message: dict):
        """Forward message from web client to controller"""
        if client_id not in self.client_to_controller:
            return False, "No controller assigned"
        
        controller_id = self.client_to_controller[client_id]
        
        if controller_id not in self.controllers:
            return False, "Controller not connected"
        
        controller_ws = self.controllers[controller_id]
        
        # Add client_id to message for routing responses
        message["_client_id"] = client_id
        
        try:
            await controller_ws.send_json(message)
            return True, "Message forwarded"
        except Exception as e:
            return False, str(e)
    
    async def forward_to_client(self, controller_id: str, message: dict):
        """Forward message from controller to web client"""
        # Extract client_id from message
        client_id = message.pop("_client_id", None)
        
        if not client_id or client_id not in self.web_clients:
            return False, "Client not found"
        
        client_ws = self.web_clients[client_id]
        
        try:
            await client_ws.send_json(message)
            return True, "Message forwarded"
        except Exception as e:
            return False, str(e)
    
    def list_controllers(self) -> list:
        """List all connected controllers"""
        return [
            {
                "controller_id": cid,
                "connected_clients": len(self.controller_to_clients.get(cid, set())),
                "metadata": self.controller_metadata.get(cid, {})
            }
            for cid in self.controllers.keys()
        ]


# Global manager
manager = RelayConnectionManager()


@app.get("/", response_class=HTMLResponse)
async def get_root():
    """Root endpoint with service information"""
    return """
    <html>
        <head>
            <title>JDownloader WebSocket Relay</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 40px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; display: flex; align-items: center; justify-content: center; }
                .container { background: white; padding: 40px; border-radius: 12px; box-shadow: 0 10px 40px rgba(0,0,0,0.2); max-width: 800px; }
                h1 { color: #333; margin-bottom: 10px; }
                .subtitle { color: #666; margin-bottom: 30px; }
                .card { background: #f8f9fa; padding: 20px; margin: 15px 0; border-radius: 8px; border-left: 4px solid #667eea; }
                .btn { display: inline-block; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 15px 30px; text-decoration: none; border-radius: 6px; font-weight: 600; margin: 10px 10px 10px 0; }
                .btn:hover { transform: translateY(-2px); box-shadow: 0 4px 8px rgba(0,0,0,0.2); }
                code { background: #e9ecef; padding: 2px 6px; border-radius: 3px; font-family: monospace; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🌐 JDownloader WebSocket Relay</h1>
                <p class="subtitle">Cloud-based relay service for accessing JDownloader instances</p>
                
                <div class="card">
                    <h3>🚀 Quick Access</h3>
                    <a href="/demo" class="btn">Launch Web Client</a>
                    <a href="/docs" class="btn" style="background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);">API Documentation</a>
                    <a href="/sessions" class="btn" style="background: linear-gradient(135deg, #ee0979 0%, #ff6a00 100%);">View Sessions</a>
                </div>
                
                <div class="card">
                    <h3>📡 WebSocket Endpoint</h3>
                    <p><strong>Web Client:</strong> <code>ws://your-server:8080/ws/client</code></p>
                    <p><em>Connects directly to MyJDownloader using server credentials</em></p>
                </div>
                
                <div class="card">
                    <h3>🏗️ Architecture</h3>
                    <pre style="background: #2d2d2d; color: #f8f8f2; padding: 15px; border-radius: 4px; overflow-x: auto;">
Web Client (Browser)
       ↓ WebSocket
   Cloud Relay (Here)
       ↓ myjdapi
MyJDownloader Cloud
       ↓
   JDownloader Instance
                    </pre>
                </div>
            </div>
        </body>
    </html>
    """


@app.get("/demo", response_class=HTMLResponse)
async def get_demo():
    """Serve the web client demo"""
    html_file = Path(__file__).parent.parent.parent / "static" / "websocket_client.html"
    
    if not html_file.exists():
        raise HTTPException(status_code=404, detail="Demo client not found")
    
    return FileResponse(html_file)


@app.get("/controllers")
async def list_controllers(authorized: bool = Depends(validate_api_key)):
    """List all connected controllers"""
    return {
        "controllers": manager.list_controllers(),
        "timestamp": datetime.now().isoformat()
    }


@app.get("/sessions")
async def list_sessions(authorized: bool = Depends(validate_api_key)):
    """List all active sessions"""
    return {
        "sessions": session_manager.get_all_sessions(),
        "stats": session_manager.get_stats(),
        "timestamp": datetime.now().isoformat()
    }


@app.get("/metrics")
async def get_metrics(authorized: bool = Depends(validate_api_key)):
    """Get relay server metrics and statistics"""
    return get_metrics_summary()


# Pydantic models for API requests
class JDownloaderLoginRequest(BaseModel):
    email: str
    password: str


class JDownloaderDevice(BaseModel):
    id: str
    name: str
    type: str
    status: str


@app.post("/api/jdownloader/devices")
async def get_jdownloader_devices(request: JDownloaderLoginRequest):
    """
    Login to My.JDownloader and retrieve list of connected devices.
    This allows users to discover their JDownloader instance IDs.
    """
    try:
        # Initialize My.JDownloader API client
        jd = myjdapi.Myjdapi()
        jd.set_app_key("jd2-websocket-relay")
        
        # Connect to My.JDownloader with credentials
        print(f"Attempting to connect to My.JDownloader with email: {request.email}")
        success = jd.connect(request.email, request.password)
        
        if not success:
            print(f"Authentication failed for {request.email}")
            raise HTTPException(
                status_code=401,
                detail="Failed to authenticate with My.JDownloader. Check your credentials."
            )
        
        print(f"Successfully connected for {request.email}")
        
        # Update device list
        jd.update_devices()
        
        # Get list of devices
        devices = jd.list_devices()
        print(f"Found {len(devices) if devices else 0} devices")
        
        if not devices:
            return {
                "success": True,
                "devices": [],
                "message": "No devices found. Make sure JDownloader is running and connected to My.JDownloader."
            }
        
        # Format device information
        device_list = []
        for device in devices:
            # Handle both dict and object formats
            if isinstance(device, dict):
                device_info = {
                    "id": device.get("id", ""),
                    "name": device.get("name", "Unknown"),
                    "type": device.get("type", "jd"),
                    "status": device.get("status", "UNKNOWN")
                }
            else:
                device_info = {
                    "id": getattr(device, "device_id", getattr(device, "id", "")),
                    "name": getattr(device, "name", "Unknown"),
                    "type": getattr(device, "device_type", getattr(device, "type", "jd")),
                    "status": "online" if getattr(device, "status", 0) == 1 else "offline"
                }
            device_list.append(device_info)
        
        # Disconnect after getting device list
        jd.disconnect()
        
        return {
            "success": True,
            "devices": device_list,
            "message": f"Found {len(device_list)} device(s)"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in get_jdownloader_devices: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error connecting to My.JDownloader: {str(e)}"
        )


@app.websocket("/ws/client")
async def websocket_client_endpoint(
    websocket: WebSocket,
    controller_id: str = Query(..., description="ID of the controller to connect to")
):
    """WebSocket endpoint for web clients"""
    
    # Validate controller ID format
    try:
        validate_controller_id(controller_id)
    except HTTPException as e:
        await websocket.close(code=1008, reason=e.detail)
        return
    
    # Check if controller exists
    if controller_id not in manager.controllers:
        await websocket.close(code=1008, reason="Controller not found")
        return
    
    client_id = await manager.connect_web_client(websocket, controller_id)
    
    # Create session
    session_manager.create_client_session(
        client_id, 
        controller_id,
        {"controller_id": controller_id}
    )
    
    # Record connection metrics
    metrics_collector.record_connection()
    
    try:
        # Send welcome message
        await websocket.send_json({
            "type": "welcome",
            "message": "Connected to relay server",
            "client_id": client_id,
            "controller_id": controller_id,
            "timestamp": datetime.now().isoformat()
        })
        
        while True:
            # Receive message from web client
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                
                # Forward to controller
                success, result = await manager.forward_to_controller(client_id, message)
                
                if not success:
                    await websocket.send_json({
                        "type": "error",
                        "error": result,
                        "timestamp": datetime.now().isoformat()
                    })
                    
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "error": "Invalid JSON format",
                    "timestamp": datetime.now().isoformat()
                })
            except Exception as e:
                await websocket.send_json({
                    "type": "error",
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                })
    
    except WebSocketDisconnect:
        manager.disconnect_web_client(client_id)
        session_manager.remove_session(client_id)
        metrics_collector.record_disconnection()


@app.websocket("/ws/controller")
async def websocket_controller_endpoint(
    websocket: WebSocket,
    controller_id: str = Query(..., description="Unique ID for this controller"),
    name: str = Query(None, description="Display name for this controller"),
    api_key: str = Query(None, description="API key for authentication")
):
    """WebSocket endpoint for local controllers"""
    
    # Validate controller ID format
    try:
        validate_controller_id(controller_id)
    except HTTPException as e:
        await websocket.close(code=1008, reason=e.detail)
        return
    
    # Check authorization
    try:
        # Validate API key if provided in query parameter
        if config.API_KEY_ENABLED:
            if not api_key or not config.validate_api_key(api_key):
                await websocket.close(code=1008, reason="Invalid or missing API key")
                return
        
        authorize_controller(controller_id)
    except HTTPException as e:
        await websocket.close(code=1008, reason=e.detail)
        return
    
    metadata = {
        "name": name or controller_id,
        "connected_at": datetime.now().isoformat()
    }
    
    await manager.connect_controller(websocket, controller_id, metadata)
    
    # Create session
    session_id = f"controller_{controller_id}"
    session_manager.create_controller_session(
        session_id,
        controller_id,
        metadata
    )
    
    # Record connection metrics
    metrics_collector.record_connection(controller_id)
    
    try:
        # Send welcome message
        await websocket.send_json({
            "type": "welcome",
            "message": "Controller connected to relay server",
            "controller_id": controller_id,
            "timestamp": datetime.now().isoformat()
        })
        
        while True:
            # Receive message from controller
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                
                # Forward to web client
                success, result = await manager.forward_to_client(controller_id, message)
                
                if not success:
                    print(f"Failed to forward message: {result}")
                    
            except json.JSONDecodeError:
                print(f"Invalid JSON from controller {controller_id}")
            except Exception as e:
                print(f"Error processing controller message: {e}")
    
    except WebSocketDisconnect:
        manager.disconnect_controller(controller_id)
        session_manager.remove_session(f"controller_{controller_id}")
        metrics_collector.record_disconnection()


@app.websocket("/ws/jdownloader")
async def websocket_jdownloader_endpoint(
    websocket: WebSocket,
    device_id: str = Query(..., description="JDownloader device ID from My.JDownloader"),
    email: str = Query(..., description="My.JDownloader email"),
    password: str = Query(..., description="My.JDownloader password")
):
    """
    WebSocket endpoint for direct JDownloader connection via My.JDownloader API.
    This endpoint bridges the web client directly to JDownloader without requiring a separate controller.
    """
    await websocket.accept()
    
    jd = None
    device = None
    
    try:
        # Connect to My.JDownloader
        jd = myjdapi.Myjdapi()
        jd.set_app_key("jd2-websocket-relay")
        
        success = jd.connect(email, password)
        if not success:
            await websocket.send_json({
                "type": "error",
                "error": "Failed to authenticate with My.JDownloader",
                "timestamp": datetime.now().isoformat()
            })
            await websocket.close(code=1008, reason="Authentication failed")
            return
        
        # Update and get device
        jd.update_devices()
        device = jd.get_device(device_id)
        
        if not device:
            await websocket.send_json({
                "type": "error",
                "error": f"Device {device_id} not found",
                "timestamp": datetime.now().isoformat()
            })
            await websocket.close(code=1008, reason="Device not found")
            return
        
        # Send welcome message
        await websocket.send_json({
            "type": "welcome",
            "message": "Connected to JDownloader",
            "device_id": device_id,
            "device_name": device.name if hasattr(device, 'name') else "JDownloader",
            "timestamp": datetime.now().isoformat()
        })
        
        # Handle commands from web client
        while True:
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                action = message.get("action")
                
                # Execute JDownloader command
                response = await execute_jdownloader_command(device, action, message)
                
                await websocket.send_json(response)
                
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "error": "Invalid JSON format",
                    "timestamp": datetime.now().isoformat()
                })
            except Exception as e:
                await websocket.send_json({
                    "type": "error",
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                })
    
    except WebSocketDisconnect:
        print(f"JDownloader WebSocket disconnected: {device_id}")
    except Exception as e:
        print(f"Error in JDownloader WebSocket: {e}")
        try:
            await websocket.send_json({
                "type": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
        except:
            pass
    finally:
        if jd:
            try:
                jd.disconnect()
            except:
                pass


async def execute_jdownloader_command(device, action: str, message: dict) -> dict:
    """Execute a JDownloader command and return the response"""
    try:
        if action == "connect":
            # Already connected in the websocket handler
            return {
                "type": "response",
                "action": action,
                "success": True,
                "message": "Already connected to JDownloader",
                "device_name": device.name if hasattr(device, 'name') else "JDownloader",
                "timestamp": datetime.now().isoformat()
            }
        
        elif action == "get_downloads":
            # Get download list
            downloads = device.downloads.query_links()
            return {
                "type": "response",
                "action": action,
                "success": True,
                "downloads": downloads,
                "timestamp": datetime.now().isoformat()
            }
        
        elif action == "start":
            device.downloads.start_downloads()
            return {
                "type": "response",
                "action": action,
                "success": True,
                "message": "Downloads started",
                "timestamp": datetime.now().isoformat()
            }
        
        elif action == "pause":
            device.downloads.stop_downloads()
            return {
                "type": "response",
                "action": action,
                "success": True,
                "message": "Downloads paused",
                "timestamp": datetime.now().isoformat()
            }
        
        elif action == "stop":
            device.downloads.stop_downloads()
            return {
                "type": "response",
                "action": action,
                "success": True,
                "message": "Downloads stopped",
                "timestamp": datetime.now().isoformat()
            }
        
        elif action == "add_links":
            links = message.get("links", [])
            package_name = message.get("package_name", "Downloads")
            
            if links:
                device.linkgrabber.add_links([{
                    "autostart": False,
                    "links": "\n".join(links),
                    "packageName": package_name
                }])
                
                return {
                    "type": "response",
                    "action": action,
                    "success": True,
                    "message": f"Added {len(links)} link(s)",
                    "timestamp": datetime.now().isoformat()
                }
            else:
                return {
                    "type": "response",
                    "action": action,
                    "success": False,
                    "error": "No links provided",
                    "timestamp": datetime.now().isoformat()
                }
        
        elif action == "status":
            # Get download status
            status = device.downloads.get_speed_in_bytes()
            return {
                "type": "response",
                "action": action,
                "success": True,
                "speed": status,
                "timestamp": datetime.now().isoformat()
            }
        
        elif action == "get_linkgrabber":
            # Get linkgrabber list
            links = device.linkgrabber.query_links()
            return {
                "type": "response",
                "action": action,
                "success": True,
                "links": links,
                "timestamp": datetime.now().isoformat()
            }
        
        else:
            return {
                "type": "response",
                "action": action,
                "success": False,
                "error": f"Unknown action: {action}",
                "timestamp": datetime.now().isoformat()
            }
    
    except Exception as e:
        return {
            "type": "response",
            "action": action,
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "JDownloader WebSocket Relay",
        "web_clients": len(manager.web_clients),
        "controllers": len(manager.controllers),
        "timestamp": datetime.now().isoformat()
    }


if __name__ == "__main__":
    print("🌐 Starting JDownloader WebSocket Relay Server...")
    print("📡 Web Client endpoint: ws://localhost:8080/ws/client?controller_id=YOUR_ID")
    print("🖥️  Controller endpoint: ws://localhost:8080/ws/controller?controller_id=YOUR_ID")
    print("🎨 Demo Client: http://localhost:8080/demo")
    print("📚 Documentation: http://localhost:8080/docs")
    print("🌐 Web UI: http://localhost:8080/")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8080,
        log_level="info"
    )
