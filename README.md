# JDownloader WebSocket Relay Service

Cloud-based relay service for accessing JDownloader instances through the web.

## Architecture

```
Web Client (Browser)
       ↓ WebSocket
   Cloud Relay Server (this project)
       ↓ WebSocket
Local JDownloader Controller (jd2-controller)
       ↓ myjdapi
   MyJDownloader Cloud
       ↓
   JDownloader Instance
```

## Features

- 🌐 Cloud-hosted relay service
- 🔐 Multi-user authentication
- 🔌 WebSocket-based communication
- 🎨 Beautiful web interface
- 📡 Real-time monitoring
- 🚀 Easy deployment

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Start relay server
python relay_server.py
```

Access at: http://your-server:8080/

## Documentation

See [docs/](docs/) for complete documentation.
