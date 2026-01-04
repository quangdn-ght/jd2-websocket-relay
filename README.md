# JDownloader WebSocket Relay Service

Cloud-based relay service for accessing JDownloader instances through the web. Enable remote control of your local JDownloader from anywhere via a secure relay server.

## Architecture

```
Web Client (Browser)
       ↓ WebSocket
   Cloud Relay Server (this project)
       ↓ myjdapi (HTTP/S)
   MyJDownloader Cloud Service
       ↓ Push notifications
   JDownloader Instance (anywhere)
```

**Key Point:** The relay server connects directly to MyJDownloader Cloud Service using your JDownloader account credentials. No separate local controller needed!

## Features

- 🌐 **Cloud-hosted relay service** - Access JDownloader from anywhere
- 🔐 **Multi-user authentication** - API key and controller allowlist support
- 🔌 **WebSocket-based communication** - Real-time bidirectional messaging
- 🎨 **Beautiful web interface** - Modern, responsive UI
- 📡 **Real-time monitoring** - Connection statistics and metrics
- 🚀 **Easy deployment** - Docker, systemd, or direct Python
- 🔄 **Auto-reconnection** - Automatic recovery from network issues
- 📊 **Session management** - Track all active connections
- ⚡ **High performance** - Async I/O for maximum throughput

## Quick Start

### 1. Install Dependencies
```bash
git clone https://github.com/YOUR_USERNAME/jd2-websocket-relay.git
cd jd2-websocket-relay
python3 -m venv venv
source venv/bin/activate  # On Windows: .\venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure (Optional)
```bash
cp .env.example .env
# Edit .env as needed (default settings work for local testing)
```

### 3. Start Relay Server
```bash
python src/relay/relay_server.py
# Or use the startup script
./scripts/start_relay.sh
```

### 4. Start Controller Client
```bash
python src/client/controller_client.py \
  --relay ws://localhost:8080 \
  --controller-id my-controller \
  --name "My Controller"
```

### 5. Access Web Interface
Open your browser to: **http://localhost:8080**

## Documentation

Comprehensive documentation is available in the [docs/](docs/) directory:

- **[Architecture](docs/ARCHITECTURE.md)** - System design and components
- **[Deployment](docs/DEPLOYMENT.md)** - Production deployment guides
- **[Local Setup](docs/LOCAL_SETUP.md)** - Development environment setup
- **[API Reference](docs/API_REFERENCE.md)** - Complete API documentation
- **[Troubleshooting](docs/TROUBLESHOOTING.md)** - Common issues and solutions

## Project Structure

```
jd2-websocket-relay/
├── docs/                          # Documentation
│   ├── ARCHITECTURE.md            # System architecture
│   ├── DEPLOYMENT.md              # Deployment guides
│   ├── LOCAL_SETUP.md             # Local development setup
│   ├── API_REFERENCE.md           # API documentation
│   └── TROUBLESHOOTING.md         # Troubleshooting guide
├── scripts/                       # Utility scripts
│   ├── start_relay.sh             # Start relay server
│   ├── start_controller_client.sh # Start controller client
│   ├── test_connection.py         # Connection testing tool
│   ├── jd2-relay.service          # Systemd service for relay
│   └── jd2-controller-client.service  # Systemd service for controller
├── src/                           # Source code
│   ├── relay/                     # Relay server
│   │   ├── relay_server.py        # Main relay server
│   │   ├── config.py              # Configuration management
│   │   ├── auth.py                # Authentication & authorization
│   │   ├── session_manager.py    # Session tracking
│   │   └── metrics.py             # Metrics & monitoring
│   └── client/                    # Controller client
│       └── controller_client.py   # Local controller client
├── static/                        # Web interface
│   └── websocket_client.html      # Web client UI
├── tests/                         # Test suite
│   └── test_relay.py              # Unit tests
├── .env.example                   # Example relay configuration
├── .env.controller.example        # Example controller configuration
├── requirements.txt               # Python dependencies
└── README.md                      # This file
```

## Configuration

### Relay Server Configuration (.env)

```bash
# Server Settings
HOST=0.0.0.0
PORT=8080

# Relay Settings
RELAY_NAME=JD2-Relay-Server
RELAY_ENVIRONMENT=production

# Authentication (optional)
API_KEY_ENABLED=false
API_KEY=your-secret-api-key

# Controller Allowlist (comma-separated, empty = allow all)
CONTROLLER_ALLOWLIST=

# Rate Limiting
RATE_LIMIT_ENABLED=true
RATE_LIMIT_PER_MINUTE=60

# CORS Settings
CORS_ORIGINS=*

# Logging
LOG_LEVEL=info
```

### Controller Client Configuration

```bash
RELAY_URL=ws://relay-server:8080
CONTROLLER_ID=my-controller
CONTROLLER_NAME=My Controller Name
```

## API Endpoints

### REST API

- `GET /` - Landing page
- `GET /demo` - Web client demo
- `GET /docs` - Interactive API documentation
- `GET /health` - Health check with metrics
- `GET /controllers` - List connected controllers
- `GET /sessions` - Session information (requires auth)
- `GET /metrics` - Server metrics (requires auth)

### WebSocket API

- `WS /ws/client?controller_id=X` - Web client connection
- `WS /ws/controller?controller_id=X` - Controller connection

See [API Reference](docs/API_REFERENCE.md) for detailed documentation.

## Development

### Running Tests

```bash
# Install test dependencies
pip install -r requirements-test.txt

# Run tests
pytest tests/

# Run with coverage
pytest tests/ --cov=src --cov-report=html
```

### Testing Connection

```bash
# Test complete chain: client → relay → controller → JD
python scripts/test_connection.py \
  --relay ws://localhost:8080 \
  --controller-id your-controller-id
```

### Development Mode

```bash
# Start relay with auto-reload
uvicorn src.relay.relay_server:app --reload --host 0.0.0.0 --port 8080
```

## Deployment

### Docker

```bash
# Build image
docker build -t jd2-relay .

# Run container
docker run -d \
  --name jd2-relay \
  --restart unless-stopped \
  -p 8080:8080 \
  --env-file .env \
  jd2-relay
```

### Systemd Service

```bash
# Copy service file
sudo cp scripts/jd2-relay.service /etc/systemd/system/

# Enable and start
sudo systemctl enable jd2-relay
sudo systemctl start jd2-relay

# Check status
sudo systemctl status jd2-relay
```

See [Deployment Guide](docs/DEPLOYMENT.md) for complete instructions.

## Security

- **API Key Authentication**: Optional API key for controller connections
- **Controller Allowlist**: Restrict which controllers can connect
- **TLS/SSL Support**: Use wss:// for encrypted connections
- **Rate Limiting**: Configurable rate limits for REST endpoints
- **CORS Configuration**: Control which origins can access the API

See [Deployment Guide](docs/DEPLOYMENT.md) for security best practices.

## Monitoring

### Health Check

```bash
curl http://localhost:8080/health
```

### Metrics

```bash
curl http://localhost:8080/metrics
```

Metrics include:
- Uptime and connection statistics
- Message throughput (messages/second)
- Error rates
- Per-controller metrics
- Time-series data (last hour)

## Troubleshooting

Common issues:

1. **Port already in use**: Change `PORT` in `.env` or kill the conflicting process
2. **Controller not found**: Ensure controller client is running and connected
3. **Connection refused**: Check firewall settings and verify relay server is running
4. **Authentication failed**: Verify API key matches in relay and controller configs

See [Troubleshooting Guide](docs/TROUBLESHOOTING.md) for detailed solutions.

## Requirements

- **Python**: 3.8 or higher
- **Operating System**: Linux, macOS, or Windows
- **Network**: Internet connection for cloud deployment
- **JDownloader**: Installed with MyJDownloader configured

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

- **Documentation**: [docs/](docs/)
- **Issues**: GitHub Issues
- **Discussions**: GitHub Discussions

## Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/)
- WebSocket support via [websockets](https://websockets.readthedocs.io/)
- JDownloader integration via [myjdapi](https://github.com/mmarquezs/My.Jdownloader-API-Python-Library)

## Related Projects

- **[jd2-controller](https://github.com/YOUR_USERNAME/jd2-controller)** - Local JDownloader controller library
- **JDownloader** - Download management software

---

**Made with ❤️ for the JDownloader community**
