# Architecture Overview

## System Architecture

The JDownloader WebSocket Relay is a cloud-based relay service that enables remote access to local JDownloader instances through a 2-tier WebSocket architecture.

```
┌─────────────────┐
│   Web Browser   │
│   (Client UI)   │
└────────┬────────┘
         │ WebSocket
         │ ws://relay-server:8080/ws/client?controller_id=X
         ▼
┌─────────────────────────────────────────┐
│     Cloud Relay Server (FastAPI)        │
│  ┌───────────────────────────────────┐  │
│  │  Connection Manager               │  │
│  │  • Routes messages between        │  │
│  │    clients and controllers        │  │
│  │  • Tracks active connections      │  │
│  │  • Handles authentication         │  │
│  └───────────────────────────────────┘  │
└────────┬────────────────────────────────┘
         │ WebSocket
         │ ws://relay-server:8080/ws/controller?controller_id=X
         ▼
┌─────────────────────────────────────────┐
│   Local Controller (NAS/Home Server)    │
│  ┌───────────────────────────────────┐  │
│  │  controller_client.py             │  │
│  │  • Connects to relay              │  │
│  │  • Forwards commands to JD        │  │
│  │  • Auto-reconnects on failure     │  │
│  └──────────┬────────────────────────┘  │
└───────────┬─┘
            │ myjdapi Python library
            ▼
┌─────────────────────────────────────────┐
│      MyJDownloader Cloud Service        │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────┐
│  JDownloader    │
│  Instance       │
└─────────────────┘
```

## Components

### 1. Web Client (Browser)
- **Technology**: HTML5 + JavaScript + WebSocket API
- **Location**: Runs in user's web browser
- **Purpose**: Provides UI for controlling JDownloader
- **Connection**: Connects to relay server via WebSocket

**Key Features:**
- Real-time connection status
- Controller selection
- Download management interface
- Auto-reconnection with exponential backoff
- Persistent settings (localStorage)

### 2. Cloud Relay Server
- **Technology**: Python + FastAPI + uvicorn
- **Location**: Cloud server (DigitalOcean, AWS, etc.)
- **Purpose**: Routes messages between clients and controllers
- **Ports**: 8080 (default, configurable)

**Key Features:**
- Multi-client, multi-controller support
- Connection routing and management
- API key authentication (optional)
- Controller allowlist
- Session management
- Health monitoring
- RESTful API endpoints

**Endpoints:**
- `GET /` - Landing page with service info
- `GET /demo` - Web client demo
- `GET /docs` - Auto-generated API documentation
- `GET /health` - Health check with metrics
- `GET /controllers` - List connected controllers
- `GET /sessions` - Session information (requires auth)
- `WS /ws/client?controller_id=X` - Client WebSocket
- `WS /ws/controller?controller_id=X` - Controller WebSocket

### 3. Local Controller Client
- **Technology**: Python + websockets + myjdapi
- **Location**: NAS, home server, or local machine
- **Purpose**: Bridges relay to local JDownloader instance
- **Requirements**: Python 3.8+, jd2-controller library

**Key Features:**
- Auto-connection to relay
- Auto-reconnection with exponential backoff
- Command processing and validation
- Error handling and logging
- Background service capability (systemd)

### 4. JDownloader Instance
- **Technology**: Java application
- **Location**: Local machine/NAS
- **Connection**: Via MyJDownloader cloud service
- **Access**: Through myjdapi Python library

## Message Flow

### 1. Client Connects to Controller

```
Client                  Relay                   Controller
  │                      │                          │
  ├─ WS Connect ────────>│                          │
  │  ?controller_id=X    │                          │
  │                      │                          │
  │<──── Welcome ────────┤                          │
  │  {type: "welcome"}   │                          │
```

### 2. Client Sends Command

```
Client                  Relay                   Controller
  │                      │                          │
  ├─ {action:"status"}──>│                          │
  │                      │                          │
  │                      ├─ + _client_id ─────────>│
  │                      │  {action:"status",       │
  │                      │   _client_id:"abc123"}   │
  │                      │                          │
  │                      │                          ├─ Process
  │                      │                          │  command
  │                      │                          │
  │                      │<─────── Response ────────┤
  │                      │  {type:"response",       │
  │                      │   success:true,          │
  │                      │   _client_id:"abc123"}   │
  │                      │                          │
  │<──── Response ───────┤                          │
  │  {type:"response",   │                          │
  │   success:true}      │                          │
```

### 3. Controller Disconnects

```
Client                  Relay                   Controller
  │                      │                          │
  │                      │<──── Disconnect ─────────┤
  │                      │                          X
  │                      │                          
  │                      ├─ Clean up mappings
  │                      ├─ Notify connected clients
  │                      │
  │<──── Error ──────────┤
  │  "Controller not     │
  │   connected"         │
```

## Security Model

### Authentication Levels

1. **No Authentication** (default for development)
   - All controllers allowed
   - No API key required
   - Suitable for private deployments

2. **API Key Authentication**
   - Controllers must provide API key
   - Configured via `API_KEY` environment variable
   - Key sent in query parameter or header

3. **Controller Allowlist**
   - Whitelist specific controller IDs
   - Configured via `CONTROLLER_ALLOWLIST` environment variable
   - Empty list = allow all

### Session Management

- Each connection gets a unique session ID
- Session tracking includes:
  - Connection timestamp
  - Last activity time
  - Message count
  - Error count
  - Metadata (controller ID, name, etc.)

### Network Security

- **TLS/SSL**: Recommended for production (wss://)
- **CORS**: Configurable origins
- **Rate Limiting**: Configurable per-minute limits
- **Firewall**: Only expose necessary ports

## Scalability Considerations

### Current Architecture (Single Server)
- Handles hundreds of concurrent connections
- In-memory state (sessions, connections)
- No database required
- Stateless HTTP endpoints

### Future Scaling Options

1. **Horizontal Scaling**
   - Use Redis for shared state
   - Load balancer for multiple relay servers
   - Sticky sessions for WebSocket connections

2. **Database Backend**
   - Store controller metadata
   - Persistent session history
   - Usage analytics

3. **Message Queue**
   - RabbitMQ/Redis for message buffering
   - Async processing for heavy operations

## Error Handling

### Client-Side Errors
- Connection failures → Auto-reconnect
- Invalid controller ID → Close with error
- Timeout → Reconnect with backoff

### Server-Side Errors
- Controller not found → Close connection
- Invalid API key → Reject connection
- Rate limit exceeded → Temporary block
- Internal error → Log and notify

### Controller-Side Errors
- Relay connection lost → Auto-reconnect
- JDownloader unavailable → Return error response
- Command processing error → Return error response

## Performance Characteristics

### Latency
- **Client → Relay**: Depends on internet connection
- **Relay processing**: < 5ms
- **Relay → Controller**: Depends on internet connection
- **Controller → JDownloader**: ~100-500ms (MyJDownloader API)
- **Total round-trip**: Typically 200-1000ms

### Throughput
- **Message rate**: Up to 1000 msg/sec per connection
- **Concurrent connections**: Limited by server resources
- **Bandwidth**: Minimal (JSON messages, typically < 1KB)

### Resource Usage
- **Memory**: ~50MB base + ~1MB per active connection
- **CPU**: Minimal (event-driven I/O)
- **Network**: ~1-10 KB/s per connection (idle to active)

## Deployment Patterns

### Pattern 1: Public Relay + Private Controllers
- Relay on public cloud (DigitalOcean, AWS, etc.)
- Controllers on home networks/NAS devices
- Most common deployment

### Pattern 2: Private Network Only
- All components on same network
- No public exposure
- For corporate/private use

### Pattern 3: VPN-based
- Controllers connect via VPN
- Additional security layer
- For sensitive environments

## Technology Stack

### Backend (Relay Server)
- **Python 3.8+**
- **FastAPI** - Modern async web framework
- **uvicorn** - ASGI server
- **websockets** - WebSocket support
- **python-dotenv** - Configuration management

### Frontend (Web Client)
- **HTML5** - Structure
- **CSS3** - Styling with gradients and animations
- **Vanilla JavaScript** - WebSocket handling
- **LocalStorage API** - Persistent settings

### Controller Client
- **Python 3.8+**
- **websockets** - WebSocket client
- **myjdapi** - JDownloader API wrapper
- **asyncio** - Async operation

## Configuration Management

### Environment Variables
All configuration via environment variables:
- Server settings (host, port)
- Authentication (API key, allowlist)
- Security (CORS, rate limiting)
- Logging (level, format)

### Configuration Files
- `.env` - Runtime configuration
- `.env.example` - Template with defaults
- `.env.controller.example` - Controller template

### Systemd Services
- `jd2-relay.service` - Relay server
- `jd2-controller-client.service` - Controller client
- Auto-start on boot
- Auto-restart on failure
