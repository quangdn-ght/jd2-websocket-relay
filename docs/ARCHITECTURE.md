# Architecture Overview

## System Architecture

The JDownloader WebSocket Relay is a cloud-based service that enables remote access to JDownloader instances through a simplified WebSocket architecture.

```
┌─────────────────┐
│   Web Browser   │
│   (Client UI)   │
└────────┬────────┘
         │ WebSocket
         │ ws://relay-server:8080/ws/client
         ▼
┌─────────────────────────────────────────┐
│     Cloud Relay Server (FastAPI)        │
│  ┌───────────────────────────────────┐  │
│  │  WebSocket Manager                │  │
│  │  • Manages client connections     │  │
│  │  • Handles authentication         │  │
│  │  • Tracks active sessions         │  │
│  └───────────────────────────────────┘  │
│  ┌───────────────────────────────────┐  │
│  │  JDownloader Controller           │  │
│  │  • Connects via myjdapi           │  │
│  │  • Processes download commands    │  │
│  │  • Returns status & results       │  │
│  └───────────────────────────────────┘  │
└────────┬────────────────────────────────┘
         │ myjdapi (HTTP/S)
         │ MyJDownloader account authentication
         ▼
┌─────────────────────────────────────────┐
│      MyJDownloader Cloud Service        │
└────────┬────────────────────────────────┘
         │ Maintains connection to
         ▼
┌─────────────────┐
│  JDownloader    │
│  Instance       │
│  (Local/NAS)    │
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
- **Technology**: Python + FastAPI + uvicorn + myjdapi
- **Location**: Cloud server (DigitalOcean, AWS, etc.)
- **Purpose**: Manages client connections and communicates with JDownloader via MyJDownloader Cloud Service
- **Ports**: 8080 (default, configurable)
- **Authentication**: Uses JDownloader account credentials (email/password)

**Key Features:**
- Multi-client support
- Direct JDownloader integration via myjdapi
- API key authentication (optional)
- Session management
- Health monitoring
- RESTful API endpoints
- Real-time command processing

**Endpoints:**
- `GET /` - Landing page with service info
- `GET /demo` - Web client demo
- `GET /docs` - Auto-generated API documentation
- `GET /health` - Health check with metrics
- `GET /sessions` - Session information (requires auth)
- `WS /ws/client` - Client WebSocket connection

### 3. MyJDownloader Cloud Service
- **Technology**: HTTP/S API provided by JDownloader team
- **Location**: JDownloader's cloud infrastructure
- **Purpose**: Maintains persistent connection to JDownloader instances
- **Access**: Via myjdapi Python library from relay server

**Authentication:**
- Requires JDownloader account (email/password)
- No separate API tokens needed
- Same account used by JDownloader client

### 4. JDownloader Instance
- **Technology**: Java application
- **Location**: Local machine/NAS (anywhere with internet)
- **Connection**: Connects to MyJDownloader Cloud Service automatically
- **Requirements**: JDownloader 2 with MyJDownloader enabled

## Message Flow

### 1. Client Connects to Relay

```
Client                  Relay Server            MyJDownloader
  │                          │                        │
  ├─ WS Connect ────────────>│                        │
  │                          │                        │
  │<──── Welcome ────────────┤                        │
  │  {type: "welcome",       │                        │
  │   client_id: "xyz"}      │                        │
  │                          │                        │
  │                          ├─ Authenticate ───────>│
  │                          │  (email/password)      │
  │                          │                        │
  │                          │<─── Session Token ─────┤
```

### 2. Client Sends Download Command

```
Client                  Relay Server            MyJDownloader        JDownloader
  │                          │                        │                   │
  ├─ {action:"add_link"}────>│                        │                   │
  │  url: "https://..."      │                        │                   │
  │                          │                        │                   │
  │                          ├─ API Call ───────────>│                   │
  │                          │  /linkgrabber/add      │                   │
  │                          │                        │                   │
  │                          │                        ├─ Push Command ───>│
  │                          │                        │                   │
  │                          │                        │<─── Confirm ──────┤
  │                          │                        │                   │
  │                          │<─── Response ──────────┤                   │
  │                          │  {success: true}       │                   │
  │                          │                        │                   │
  │<──── Response ────────────┤                        │                   │
  │  {type:"response",       │                        │                   │
  │   success:true,          │                        │                   │
  │   data: {...}}           │                        │                   │
```

### 3. Client Requests Status

```
Client                  Relay Server            MyJDownloader        JDownloader
  │                          │                        │                   │
  ├─ {action:"status"}──────>│                        │                   │
  │                          │                        │                   │
  │                          ├─ API Call ───────────>│                   │
  │                          │  /downloads/query      │                   │
  │                          │                        │                   │
  │                          │                        ├─ Query Status ───>│
  │                          │                        │                   │
  │                          │                        │<─── Status ───────┤
  │                          │                        │                   │
  │                          │<─── Response ──────────┤                   │
  │                          │  {downloads: [...]}    │                   │
  │                          │                        │                   │
  │<──── Response ────────────┤                        │                   │
  │  {type:"response",       │                        │                   │
  │   downloads: [...]}      │                        │                   │
```

## Security Model

### Authentication Layers

1. **Client to Relay Authentication** (optional)
   - API key authentication for relay access
   - Configured via `API_KEY` environment variable
   - Suitable for private/public deployments

2. **Relay to MyJDownloader Authentication** (required)
   - JDownloader account credentials (email/password)
   - Configured via `JDOWNLOADER_EMAIL` and `JDOWNLOADER_PASSWORD`
   - Uses same account as your JDownloader client
   - No separate API token needed

### Session Management

- Each WebSocket connection gets a unique session ID
- Session tracking includes:
  - Connection timestamp
  - Last activity time
  - Message count
  - Error count
  - Client metadata

### Network Security

- **TLS/SSL**: Recommended for production (wss://)
- **CORS**: Configurable origins
- **Rate Limiting**: Configurable per-minute limits
- **Firewall**: Only expose necessary ports
- **Credentials**: Store securely in environment variables

### JDownloader Account Security

**Important Notes:**
- The relay server uses YOUR JDownloader account
- Anyone with relay access can control your JDownloader
- Use API key authentication to restrict access
- Consider using a dedicated JDownloader account for the relay
- Never commit credentials to version control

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
- Connection failures → Auto-reconnect with backoff
- Network timeout → Reconnect
- Invalid command → Error response

### Server-Side Errors
- Invalid API key → Reject WebSocket connection
- Rate limit exceeded → Temporary block
- MyJDownloader authentication failed → Log and alert
- Internal error → Log and return error response

### MyJDownloader API Errors
- Account authentication failure → Cannot start relay
- JDownloader offline → Return "device not connected" error
- API timeout → Retry with backoff
- Command error → Return error details to client

## Performance Characteristics

### Latency
- **Client → Relay**: Network latency (typically 10-100ms)
- **Relay processing**: < 5ms (WebSocket handling)
- **Relay → MyJDownloader API**: ~100-500ms (cloud API)
- **MyJDownloader → JDownloader**: ~50-200ms (push notification)
- **Total round-trip**: Typically 200-1000ms

### Throughput
- **Message rate**: Up to 100 commands/sec per client
- **Concurrent connections**: Limited by server resources
- **Bandwidth**: Minimal (JSON messages, typically < 1KB)

### Resource Usage
- **Memory**: ~50MB base + ~1MB per active connection
- **CPU**: Minimal (event-driven I/O)
- **Network**: ~1-10 KB/s per connection (idle to active)

## Deployment Patterns

### Pattern 1: Public Cloud Relay (Recommended)
- Relay server on public cloud (DigitalOcean, AWS, Heroku, etc.)
- JDownloader on local machine/NAS (anywhere with internet)
- Most flexible - access from anywhere
- Requires securing relay with API key

### Pattern 2: Private Network Only
- All components on same local network
- No public exposure
- For testing or local-only use
- No external dependencies except MyJDownloader

### Pattern 3: VPS with VPN
- Relay on VPS with VPN access
- Additional security layer
- For sensitive environments

## Technology Stack

### Backend (Relay Server)
- **Python 3.8+**
- **FastAPI** - Modern async web framework
- **uvicorn** - ASGI server
- **websockets** - WebSocket support
- **myjdapi** - JDownloader API client library
- **python-dotenv** - Configuration management

### Frontend (Web Client)
- **HTML5** - Structure
- **CSS3** - Styling with gradients and animations
- **Vanilla JavaScript** - WebSocket handling
- **LocalStorage API** - Persistent settings

### MyJDownloader Integration
- **myjdapi** - Python library for MyJDownloader API
- **HTTP/S** - Communication protocol
- **Account-based auth** - Email/password authentication
- **Push notifications** - Real-time command delivery to JDownloader

## Configuration Management

### Environment Variables
All configuration via environment variables:

**Server Settings:**
- `HOST` - Server bind address (default: 0.0.0.0)
- `PORT` - Server port (default: 8080)

**JDownloader Authentication (Required):**
- `JDOWNLOADER_EMAIL` - Your MyJDownloader account email
- `JDOWNLOADER_PASSWORD` - Your MyJDownloader account password

**Security (Optional):**
- `API_KEY_ENABLED` - Enable API key auth (default: false)
- `API_KEY` - API key for client authentication
- `CORS_ORIGINS` - Allowed CORS origins (default: *)
- `RATE_LIMIT_ENABLED` - Enable rate limiting (default: true)
- `RATE_LIMIT_PER_MINUTE` - Max requests per minute (default: 60)

**Logging:**
- `LOG_LEVEL` - Logging level (default: info)

### Configuration Files
- `.env` - Runtime configuration (keep secure!)
- `.env.example` - Template with defaults

### Systemd Services
- `jd2-relay.service` - Relay server service
- Auto-start on boot
- Auto-restart on failure
