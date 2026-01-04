# Local Setup Guide

This guide walks you through setting up the JDownloader WebSocket Relay for local development and testing.

## Prerequisites

### System Requirements
- **Operating System**: Linux, macOS, or Windows
- **Python**: 3.8 or higher
- **Git**: For cloning the repository
- **JDownloader**: Installed with MyJDownloader configured

### Python Dependencies
All dependencies are listed in `requirements.txt`:
- fastapi>=0.109.0
- uvicorn[standard]>=0.27.0
- websockets>=12.0
- python-dotenv>=1.0.0

## Quick Start (5 Minutes)

### 1. Clone the Repository
```bash
git clone https://github.com/YOUR_USERNAME/jd2-websocket-relay.git
cd jd2-websocket-relay
```

### 2. Create Virtual Environment
```bash
# Linux/macOS
python3 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
.\venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Create Configuration
```bash
# Copy example configuration
cp .env.example .env

# Edit if needed (defaults work for local testing)
nano .env
```

### 5. Start Relay Server
```bash
python src/relay/relay_server.py
```

You should see:
```
🔧 Relay Server Configuration
============================================================
Server: 0.0.0.0:8080
Relay Name: JD2-Relay-Server
Environment: development
API Key Auth: Disabled
...

🌐 Starting JDownloader WebSocket Relay Server...
============================================================
📡 Web Client endpoint: ws://0.0.0.0:8080/ws/client?controller_id=YOUR_ID
🖥️  Controller endpoint: ws://0.0.0.0:8080/ws/controller?controller_id=YOUR_ID
...
```

### 6. Test Web Interface
Open browser to: http://localhost:8080/

## Detailed Setup

### Setup Relay Server

#### Configuration Options

Edit `.env` file:

```bash
# Server Settings
HOST=0.0.0.0          # Listen on all interfaces
PORT=8080             # HTTP/WebSocket port

# Relay Settings
RELAY_NAME=Dev-Relay
RELAY_ENVIRONMENT=development

# Authentication (disable for local testing)
API_KEY_ENABLED=false
API_KEY=

# Controller Allowlist (empty = allow all)
CONTROLLER_ALLOWLIST=

# Rate Limiting
RATE_LIMIT_ENABLED=false  # Disable for testing
RATE_LIMIT_PER_MINUTE=60

# CORS (allow all for development)
CORS_ORIGINS=*

# Logging
LOG_LEVEL=debug
```

#### Start Options

**Option 1: Direct Python**
```bash
python src/relay/relay_server.py
```

**Option 2: Using Script**
```bash
./scripts/start_relay.sh
```

**Option 3: With Uvicorn Options**
```bash
uvicorn src.relay.relay_server:app --host 0.0.0.0 --port 8080 --reload
```

The `--reload` flag enables auto-reload on code changes (useful for development).

### Setup Local Controller

You need the `jd2-controller` project set up first.

#### 1. Install jd2-controller

```bash
# Clone jd2-controller (sibling directory)
cd ..
git clone https://github.com/YOUR_USERNAME/jd2-controller.git
cd jd2-controller

# Setup jd2-controller
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure MyJDownloader credentials
cp .env.example .env
nano .env
```

Edit `jd2-controller/.env`:
```bash
MJD_EMAIL=your-email@example.com
MJD_PASSWORD=your-jdownloader-password
MJD_DEVICE_NAME=your-device-name
```

#### 2. Configure Controller Client

```bash
cd ../jd2-websocket-relay

# Create controller configuration
cp .env.controller.example .env
nano .env
```

Edit `.env`:
```bash
RELAY_URL=ws://localhost:8080
CONTROLLER_ID=dev-controller
CONTROLLER_NAME=Development Controller
```

#### 3. Start Controller Client

**Option 1: Direct Python**
```bash
python src/client/controller_client.py \
  --relay ws://localhost:8080 \
  --controller-id dev-controller \
  --name "Dev Controller"
```

**Option 2: Using Script**
```bash
export RELAY_URL=ws://localhost:8080
export CONTROLLER_ID=dev-controller
export CONTROLLER_NAME="Dev Controller"

./scripts/start_controller_client.sh
```

You should see:
```
🔌 Connecting to relay: ws://localhost:8080/ws/controller?controller_id=dev-controller&name=Dev Controller
✅ Connected to relay server
📨 {"type": "welcome", ...}
🔌 Connecting to local JDownloader...
✅ Connected to JDownloader: MyDevice

👂 Listening for commands from relay...
Press Ctrl+C to stop
```

### Test the Connection

#### 1. Open Web Client
Open browser to: http://localhost:8080/demo

#### 2. Connect to Relay
- **Relay Server**: `ws://localhost:8080`
- **Controller ID**: `dev-controller`
- Click **Connect to Relay**

You should see:
```
[timestamp] Connecting to relay: ws://localhost:8080/ws/client?controller_id=dev-controller...
[timestamp] ✅ Connected to relay server
[timestamp] Connected to controller: dev-controller
```

#### 3. Connect to JDownloader
Click **Connect to JDownloader** button.

You should see:
```
[timestamp] Sending command: connect
[timestamp] ✅ connect: Success
[timestamp] Connected to device: MyDevice
```

#### 4. Test Commands

Try these actions:
- **Add Links**: Paste some download URLs
- **Get Status**: Check download status
- **Get Downloads**: View current downloads
- **Start Monitoring**: Enable real-time updates

## Development Workflow

### Running in Development Mode

#### Terminal 1: Relay Server
```bash
cd jd2-websocket-relay
source venv/bin/activate
python src/relay/relay_server.py
```

#### Terminal 2: Controller Client
```bash
cd jd2-websocket-relay
source venv/bin/activate
python src/client/controller_client.py \
  --relay ws://localhost:8080 \
  --controller-id dev-controller
```

#### Terminal 3: Testing
```bash
# View relay logs
curl http://localhost:8080/health

# List controllers
curl http://localhost:8080/controllers

# View sessions
curl http://localhost:8080/sessions
```

### Hot Reload Development

Use uvicorn's reload feature for the relay server:

```bash
uvicorn src.relay.relay_server:app --reload --host 0.0.0.0 --port 8080
```

Changes to Python files will automatically reload the server.

### Testing Changes

After making changes:

1. **Relay Server Changes**
   - Stop server (Ctrl+C)
   - Restart: `python src/relay/relay_server.py`
   - Or use `--reload` with uvicorn

2. **Controller Client Changes**
   - Stop client (Ctrl+C)
   - Restart with same parameters

3. **Web Client Changes**
   - Just refresh browser (Ctrl+F5 for hard refresh)
   - Changes to HTML/JS/CSS are immediate

### Debugging

#### Enable Debug Logging

Edit `.env`:
```bash
LOG_LEVEL=debug
```

#### View Detailed Logs

**Relay Server:**
```python
# In relay_server.py, add logging
import logging
logging.basicConfig(level=logging.DEBUG)
```

**Controller Client:**
```bash
# Add debug prints
python src/client/controller_client.py --relay ws://localhost:8080 --controller-id dev --name Dev
```

#### Test WebSocket Connection

Use `websocat` tool:
```bash
# Install websocat
cargo install websocat

# Test controller endpoint
websocat ws://localhost:8080/ws/controller?controller_id=test-controller

# Test client endpoint
websocat ws://localhost:8080/ws/client?controller_id=test-controller
```

Or use Python:
```python
import asyncio
import websockets

async def test():
    uri = "ws://localhost:8080/ws/client?controller_id=dev-controller"
    async with websockets.connect(uri) as ws:
        # Wait for welcome
        msg = await ws.recv()
        print(f"Received: {msg}")
        
        # Send command
        await ws.send('{"action": "status"}')
        
        # Get response
        response = await ws.recv()
        print(f"Response: {response}")

asyncio.run(test())
```

## Multiple Controllers

You can run multiple controller clients for testing:

**Terminal 1: Controller 1**
```bash
python src/client/controller_client.py \
  --relay ws://localhost:8080 \
  --controller-id controller-1 \
  --name "Controller 1"
```

**Terminal 2: Controller 2**
```bash
python src/client/controller_client.py \
  --relay ws://localhost:8080 \
  --controller-id controller-2 \
  --name "Controller 2"
```

Then connect different web clients to different controllers.

## Using with JDownloader Mock

For testing without actual JDownloader:

Create `mock_jd_controller.py`:
```python
class MockJDownloaderController:
    async def connect(self):
        return {"success": True, "device_name": "Mock Device"}
    
    async def get_download_status(self):
        return {
            "success": True,
            "active_downloads": 2,
            "total_downloads": 5,
            "progress": 45.5
        }
    
    async def add_links(self, links, package_name=None):
        return {
            "success": True,
            "message": f"Added {len(links)} links"
        }
    
    # Add other methods as needed...
```

Then modify `controller_client.py` to use the mock.

## Common Development Tasks

### Add New Command

1. **Define command in controller_client.py**:
```python
elif action == "my_new_action":
    param = command.get("param")
    result = await self.jd_controller.my_new_method(param)
```

2. **Add UI button in websocket_client.html**:
```html
<button class="btn-primary" onclick="myNewAction()">New Action</button>

<script>
function myNewAction() {
    sendCommand({ action: 'my_new_action', param: 'value' });
}
</script>
```

3. **Test**:
   - Restart controller client
   - Refresh web page
   - Click button and check logs

### Change Port

Edit `.env`:
```bash
PORT=9090
```

Restart relay server and update client URLs.

### Enable Authentication

Edit `.env`:
```bash
API_KEY_ENABLED=true
API_KEY=my-secret-key-123
```

Update controller client URL:
```bash
python src/client/controller_client.py \
  --relay ws://localhost:8080?api_key=my-secret-key-123 \
  --controller-id dev
```

## Troubleshooting

### Relay Server Won't Start

**Error**: `Address already in use`
```bash
# Find process using port 8080
lsof -i :8080

# Kill it
kill -9 <PID>
```

**Error**: `Module not found`
```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Controller Can't Connect

**Error**: `Connection refused`
- Check relay server is running: `curl http://localhost:8080/health`
- Check firewall settings
- Verify URL is correct

**Error**: `Controller not found`
- Make sure controller client is running and connected
- Check controller ID matches

### Web Client Can't Connect

- Check browser console (F12) for errors
- Verify WebSocket URL format: `ws://localhost:8080`
- Check if controller ID exists: `curl http://localhost:8080/controllers`

### JDownloader Connection Fails

- Verify MyJDownloader credentials in `jd2-controller/.env`
- Check if JDownloader is running
- Try connecting directly with jd2-controller first

## Next Steps

- Read [ARCHITECTURE.md](ARCHITECTURE.md) to understand the system
- See [DEPLOYMENT.md](DEPLOYMENT.md) for production deployment
- Check [API_REFERENCE.md](API_REFERENCE.md) for API documentation
- Review [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for common issues
