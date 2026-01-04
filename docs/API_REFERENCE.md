# API Reference

Complete API documentation for JDownloader WebSocket Relay.

## Overview

The relay provides both REST APIs and WebSocket endpoints:
- **REST APIs**: Health checks, controller listing, configuration
- **WebSocket APIs**: Real-time bidirectional communication

## Base URL

```
Production: https://your-relay-server.com
Development: http://localhost:8080
```

## REST API Endpoints

### GET /

Landing page with service information.

**Response**: HTML page

### GET /demo

Interactive web client demo page.

**Response**: HTML page with WebSocket client

### GET /docs

Auto-generated interactive API documentation (Swagger UI).

**Response**: HTML page with API explorer

### GET /health

Health check endpoint with system status.

**Request**:
```bash
curl http://localhost:8080/health
```

**Response**:
```json
{
  "status": "healthy",
  "service": "JDownloader WebSocket Relay",
  "version": "1.0.0",
  "web_clients": 3,
  "controllers": 2,
  "controllers_status": [
    {
      "controller_id": "home-nas",
      "connected": true,
      "clients_connected": 2,
      "uptime_seconds": 3600.5,
      "name": "Home NAS"
    }
  ],
  "session_stats": {
    "total_sessions": 5,
    "client_sessions": 3,
    "controller_sessions": 2,
    "total_messages": 1250,
    "total_errors": 5,
    "active_controllers": 2
  },
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

**Status Codes**:
- `200 OK`: Service is healthy

### GET /controllers

List all connected controllers.

**Request**:
```bash
curl http://localhost:8080/controllers
```

**Response**:
```json
{
  "controllers": [
    {
      "controller_id": "home-nas",
      "connected_clients": 2,
      "metadata": {
        "name": "Home NAS Controller",
        "connected_at": "2026-01-04T10:15:30.123456"
      }
    },
    {
      "controller_id": "work-server",
      "connected_clients": 1,
      "metadata": {
        "name": "Work Server",
        "connected_at": "2026-01-04T11:20:15.654321"
      }
    }
  ],
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

**Status Codes**:
- `200 OK`: Success

### GET /sessions

List all active sessions (requires authentication if enabled).

**Request**:
```bash
curl -H "X-API-Key: your-api-key" http://localhost:8080/sessions
```

**Response**:
```json
{
  "sessions": [
    {
      "session_id": "abc123-client",
      "type": "client",
      "metadata": {
        "controller_id": "home-nas"
      },
      "created_at": "2026-01-04T12:00:00.000000",
      "last_activity": "2026-01-04T12:30:45.000000",
      "duration_seconds": 1845.5,
      "idle_seconds": 5.2,
      "message_count": 150,
      "error_count": 2
    },
    {
      "session_id": "controller_home-nas",
      "type": "controller",
      "metadata": {
        "controller_id": "home-nas",
        "name": "Home NAS Controller",
        "connected_at": "2026-01-04T10:15:30.123456"
      },
      "created_at": "2026-01-04T10:15:30.123456",
      "last_activity": "2026-01-04T12:30:40.000000",
      "duration_seconds": 8114.88,
      "idle_seconds": 10.0,
      "message_count": 320,
      "error_count": 1
    }
  ],
  "stats": {
    "total_sessions": 2,
    "client_sessions": 1,
    "controller_sessions": 1,
    "total_messages": 470,
    "total_errors": 3,
    "active_controllers": 1
  },
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

**Headers**:
- `X-API-Key`: API key (if authentication enabled)

**Status Codes**:
- `200 OK`: Success
- `401 Unauthorized`: Missing API key
- `403 Forbidden`: Invalid API key

## WebSocket Endpoints

### WS /ws/client

WebSocket endpoint for web clients to connect to controllers.

**URL Format**:
```
ws://relay-server:8080/ws/client?controller_id=CONTROLLER_ID
```

**Query Parameters**:
- `controller_id` (required): ID of the controller to connect to

**Connection Flow**:
```
1. Client connects → WebSocket established
2. Server validates controller_id
3. Server sends welcome message
4. Client can send commands
5. Server routes messages to controller
6. Server forwards responses back to client
```

**Example (JavaScript)**:
```javascript
const ws = new WebSocket('ws://localhost:8080/ws/client?controller_id=home-nas');

ws.onopen = () => {
    console.log('Connected to relay');
};

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('Received:', data);
};

// Send command
ws.send(JSON.stringify({
    action: 'status'
}));
```

**Welcome Message**:
```json
{
  "type": "welcome",
  "message": "Connected to relay server",
  "client_id": "abc123-def456-...",
  "controller_id": "home-nas",
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

**Error Responses**:
```json
{
  "type": "error",
  "error": "Controller not found",
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

**Close Codes**:
- `1000`: Normal closure
- `1008`: Controller not found / Invalid controller_id

### WS /ws/controller

WebSocket endpoint for local controllers to connect to relay.

**URL Format**:
```
ws://relay-server:8080/ws/controller?controller_id=CONTROLLER_ID&name=NAME&api_key=KEY
```

**Query Parameters**:
- `controller_id` (required): Unique ID for this controller
- `name` (optional): Display name for this controller
- `api_key` (optional): API key for authentication

**Connection Flow**:
```
1. Controller connects → WebSocket established
2. Server validates controller_id format
3. Server checks authorization (allowlist/API key)
4. Server registers controller
5. Server sends welcome message
6. Controller receives commands from clients
7. Controller sends responses back through relay
```

**Example (Python)**:
```python
import asyncio
import websockets
import json

async def connect():
    uri = "ws://localhost:8080/ws/controller?controller_id=home-nas&name=Home NAS"
    
    async with websockets.connect(uri) as ws:
        # Receive welcome
        welcome = await ws.recv()
        print(f"Welcome: {welcome}")
        
        # Wait for commands
        async for message in ws:
            command = json.loads(message)
            
            # Process command
            response = {
                "type": "response",
                "action": command["action"],
                "success": True,
                "_client_id": command["_client_id"]
            }
            
            # Send response
            await ws.send(json.dumps(response))

asyncio.run(connect())
```

**Welcome Message**:
```json
{
  "type": "welcome",
  "message": "Controller registered with relay",
  "controller_id": "home-nas",
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

**Close Codes**:
- `1000`: Normal closure
- `1008`: Invalid controller_id / Not authorized

## WebSocket Message Formats

### Client → Relay → Controller

Messages sent from web clients to controllers through the relay.

#### Command Structure
```json
{
  "action": "command_name",
  "param1": "value1",
  "param2": "value2"
}
```

The relay adds `_client_id` for response routing:
```json
{
  "action": "command_name",
  "param1": "value1",
  "_client_id": "abc123-def456-..."
}
```

### Controller → Relay → Client

Responses sent from controllers back to clients.

#### Response Structure
```json
{
  "type": "response",
  "action": "command_name",
  "success": true,
  "message": "Optional success message",
  "data": {},
  "timestamp": "2026-01-04T12:30:45.123456",
  "_client_id": "abc123-def456-..."
}
```

The relay removes `_client_id` before forwarding to client:
```json
{
  "type": "response",
  "action": "command_name",
  "success": true,
  "message": "Optional success message",
  "data": {},
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

#### Error Response
```json
{
  "type": "error",
  "action": "command_name",
  "success": false,
  "error": "Error description",
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

## JDownloader Commands

Commands that can be sent to JDownloader through the controller.

### connect

Connect to JDownloader instance.

**Request**:
```json
{
  "action": "connect"
}
```

**Response**:
```json
{
  "type": "response",
  "action": "connect",
  "success": true,
  "device_name": "MyJDownloader",
  "message": "Connected successfully",
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

### disconnect

Disconnect from JDownloader.

**Request**:
```json
{
  "action": "disconnect"
}
```

**Response**:
```json
{
  "type": "response",
  "action": "disconnect",
  "success": true,
  "message": "Disconnected",
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

### add_links

Add download links to JDownloader.

**Request**:
```json
{
  "action": "add_links",
  "links": [
    "https://example.com/file1.zip",
    "https://example.com/file2.zip"
  ],
  "package_name": "My Downloads"
}
```

**Parameters**:
- `links` (required): Array of download URLs
- `package_name` (optional): Name for the package

**Response**:
```json
{
  "type": "response",
  "action": "add_links",
  "success": true,
  "message": "Added 2 links",
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

### start

Start downloads.

**Request**:
```json
{
  "action": "start",
  "link_ids": [123, 456]
}
```

**Parameters**:
- `link_ids` (optional): Specific link IDs to start (null for all)

**Response**:
```json
{
  "type": "response",
  "action": "start",
  "success": true,
  "message": "Downloads started",
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

### pause

Pause downloads.

**Request**:
```json
{
  "action": "pause",
  "link_ids": [123, 456]
}
```

**Parameters**:
- `link_ids` (optional): Specific link IDs to pause (null for all)

**Response**:
```json
{
  "type": "response",
  "action": "pause",
  "success": true,
  "message": "Downloads paused",
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

### stop

Stop all downloads.

**Request**:
```json
{
  "action": "stop"
}
```

**Response**:
```json
{
  "type": "response",
  "action": "stop",
  "success": true,
  "message": "All downloads stopped",
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

### remove

Remove links or packages from JDownloader.

**Request**:
```json
{
  "action": "remove",
  "link_ids": [123, 456],
  "package_ids": [789]
}
```

**Parameters**:
- `link_ids` (optional): Array of link IDs to remove
- `package_ids` (optional): Array of package IDs to remove

**Response**:
```json
{
  "type": "response",
  "action": "remove",
  "success": true,
  "message": "Items removed",
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

### status

Get current download status.

**Request**:
```json
{
  "action": "status"
}
```

**Response**:
```json
{
  "type": "response",
  "action": "status",
  "success": true,
  "active_downloads": 3,
  "total_downloads": 10,
  "progress": 45.5,
  "download_speed": 5242880,
  "eta": 1200,
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

**Response Fields**:
- `active_downloads`: Number of currently downloading files
- `total_downloads`: Total number of files in queue
- `progress`: Overall progress percentage (0-100)
- `download_speed`: Current speed in bytes/second
- `eta`: Estimated time to completion in seconds

### get_downloads

Get list of all downloads.

**Request**:
```json
{
  "action": "get_downloads"
}
```

**Response**:
```json
{
  "type": "response",
  "action": "get_downloads",
  "success": true,
  "downloads": [
    {
      "id": 123,
      "name": "file1.zip",
      "status": "downloading",
      "bytesLoaded": 52428800,
      "bytesTotal": 104857600,
      "speed": 1048576,
      "eta": 50,
      "url": "https://example.com/file1.zip"
    },
    {
      "id": 124,
      "name": "file2.zip",
      "status": "finished",
      "bytesLoaded": 209715200,
      "bytesTotal": 209715200,
      "speed": 0,
      "eta": 0,
      "url": "https://example.com/file2.zip"
    }
  ],
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

### get_linkgrabber

Get items in link grabber.

**Request**:
```json
{
  "action": "get_linkgrabber"
}
```

**Response**:
```json
{
  "type": "response",
  "action": "get_linkgrabber",
  "success": true,
  "links": [
    {
      "id": 456,
      "name": "file3.zip",
      "url": "https://example.com/file3.zip",
      "size": 104857600,
      "available": true
    }
  ],
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

### move_to_downloads

Move links from linkgrabber to downloads.

**Request**:
```json
{
  "action": "move_to_downloads",
  "link_ids": [456, 457],
  "package_ids": [789]
}
```

**Parameters**:
- `link_ids` (optional): Specific link IDs to move
- `package_ids` (optional): Specific package IDs to move

**Response**:
```json
{
  "type": "response",
  "action": "move_to_downloads",
  "success": true,
  "message": "Items moved to downloads",
  "timestamp": "2026-01-04T12:30:45.123456"
}
```

## Authentication

### API Key Authentication

When `API_KEY_ENABLED=true` in relay configuration:

**For REST endpoints**:
```bash
curl -H "X-API-Key: your-api-key" http://localhost:8080/sessions
```

**For WebSocket (controller)**:
```
ws://relay:8080/ws/controller?controller_id=my-id&api_key=your-api-key
```

### Controller Authorization

When `CONTROLLER_ALLOWLIST` is configured, only listed controllers can connect.

## Rate Limiting

When `RATE_LIMIT_ENABLED=true`:
- Default: 60 requests per minute per IP
- Configurable via `RATE_LIMIT_PER_MINUTE`
- Applies to REST endpoints only (not WebSocket)

**Response when rate limit exceeded**:
```json
{
  "detail": "Rate limit exceeded. Please try again later."
}
```

**Status Code**: `429 Too Many Requests`

## Error Codes

| Code | Status | Description |
|------|--------|-------------|
| 200 | OK | Success |
| 400 | Bad Request | Invalid parameters |
| 401 | Unauthorized | Missing authentication |
| 403 | Forbidden | Authentication failed |
| 404 | Not Found | Resource not found |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Server error |
| 1000 | WebSocket Normal | Normal closure |
| 1008 | WebSocket Policy | Policy violation (auth, not found) |

## Client Libraries

### JavaScript/Browser
```javascript
class JD2RelayClient {
    constructor(relayUrl, controllerId) {
        this.relayUrl = relayUrl;
        this.controllerId = controllerId;
        this.ws = null;
    }
    
    connect() {
        const url = `${this.relayUrl}/ws/client?controller_id=${this.controllerId}`;
        this.ws = new WebSocket(url);
        
        this.ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.handleMessage(data);
        };
    }
    
    sendCommand(action, params = {}) {
        this.ws.send(JSON.stringify({
            action: action,
            ...params
        }));
    }
    
    handleMessage(data) {
        // Override in subclass
        console.log('Received:', data);
    }
}
```

### Python (Controller)
See `src/client/controller_client.py` for full implementation.

## Versioning

Current version: **1.0.0**

API follows semantic versioning:
- Major version: Breaking changes
- Minor version: New features (backward compatible)
- Patch version: Bug fixes

## Support

- Documentation: [docs/](../docs/)
- Issues: GitHub Issues
- Examples: [static/websocket_client.html](../static/websocket_client.html)
