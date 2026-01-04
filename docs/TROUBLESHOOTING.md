# Troubleshooting Guide

Common issues and solutions for JDownloader WebSocket Relay.

## Connection Issues

### Relay Server Won't Start

#### Problem: Port Already in Use
```
Error: [Errno 98] Address already in use
```

**Solution 1: Find and Kill Process**
```bash
# Linux/macOS
lsof -i :8080
kill -9 <PID>

# Or use fuser
fuser -k 8080/tcp

# Windows
netstat -ano | findstr :8080
taskkill /PID <PID> /F
```

**Solution 2: Change Port**
Edit `.env`:
```bash
PORT=9090
```

#### Problem: Permission Denied
```
Error: [Errno 13] Permission denied
```

**Solution**: Use port > 1024 or run with sudo (not recommended)
```bash
# Change to non-privileged port
PORT=8080  # or higher
```

#### Problem: Module Not Found
```
ModuleNotFoundError: No module named 'fastapi'
```

**Solution**:
```bash
# Activate virtual environment
source venv/bin/activate  # Linux/macOS
.\venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Verify installation
pip list | grep fastapi
```

### Controller Client Can't Connect

#### Problem: Connection Refused
```
❌ Failed to connect to relay: [Errno 111] Connection refused
```

**Causes & Solutions**:

1. **Relay server not running**
   ```bash
   # Check if server is running
   curl http://YOUR_RELAY:8080/health
   
   # Start relay server
   python src/relay/relay_server.py
   ```

2. **Wrong URL**
   ```bash
   # Check URL format
   RELAY_URL=ws://relay-server:8080  # Correct
   # NOT: http:// or https://
   ```

3. **Firewall blocking**
   ```bash
   # Check firewall
   sudo ufw status
   sudo ufw allow 8080/tcp
   
   # Test connectivity
   telnet relay-server 8080
   nc -zv relay-server 8080
   ```

4. **DNS resolution**
   ```bash
   # Test DNS
   ping relay-server
   
   # Try IP address instead
   RELAY_URL=ws://192.168.1.100:8080
   ```

#### Problem: Connection Timeout
```
❌ Failed to connect to relay: asyncio.TimeoutError
```

**Solutions**:
1. Check network connectivity
2. Verify relay server is accessible from controller's network
3. Check if VPN/proxy is interfering
4. Increase timeout in code if needed

#### Problem: SSL/TLS Errors
```
ssl.SSLError: [SSL: CERTIFICATE_VERIFY_FAILED]
```

**Solutions**:
```python
# For self-signed certificates (development only!)
import ssl
ssl_context = ssl.SSLContext()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

# Use with websockets.connect
await websockets.connect(uri, ssl=ssl_context)
```

For production, use proper SSL certificates (Let's Encrypt).

### Web Client Can't Connect

#### Problem: WebSocket Connection Failed
Browser console shows:
```
WebSocket connection to 'ws://...' failed
```

**Solutions**:

1. **Check URL format**
   - Must be `ws://` or `wss://` (not `http://` or `https://`)
   - Include controller_id parameter
   - Example: `ws://relay:8080/ws/client?controller_id=my-controller`

2. **CORS issues**
   ```bash
   # In .env, allow your domain
   CORS_ORIGINS=http://localhost:3000,https://yourdomain.com
   ```

3. **Mixed content (HTTPS page loading WS)**
   - If page is HTTPS, must use WSS
   - Setup SSL on relay server
   - Or access page via HTTP for testing

4. **Browser blocking**
   - Check browser console for errors
   - Try different browser
   - Disable extensions that might block WebSocket

#### Problem: Controller Not Found
```
[Error] Error: Controller not found
```

**Solutions**:
1. **Verify controller is connected**
   ```bash
   curl http://relay-server:8080/controllers
   ```

2. **Check controller ID**
   - Must match exactly (case-sensitive)
   - No spaces or special characters (except -, _, .)

3. **Controller disconnected**
   - Restart controller client
   - Check controller logs for errors

## Authentication Issues

### Problem: Invalid API Key
```
403 Forbidden: Invalid API key
```

**Solutions**:
1. **Check API key**
   ```bash
   # In relay .env
   API_KEY=your-key-here
   
   # In controller command
   --relay ws://relay:8080?api_key=your-key-here
   ```

2. **Disable auth for testing**
   ```bash
   API_KEY_ENABLED=false
   ```

### Problem: Controller Not Authorized
```
403 Forbidden: Controller 'xyz' is not authorized
```

**Solutions**:
1. **Add to allowlist**
   ```bash
   # In .env
   CONTROLLER_ALLOWLIST=controller1,controller2,xyz
   ```

2. **Allow all controllers**
   ```bash
   CONTROLLER_ALLOWLIST=
   ```

## JDownloader Issues

### Problem: Can't Connect to JDownloader
```
❌ Failed to connect to JDownloader: Login failed
```

**Solutions**:

1. **Verify credentials**
   ```bash
   # In jd2-controller/.env
   MJD_EMAIL=correct-email@example.com
   MJD_PASSWORD=correct-password
   MJD_DEVICE_NAME=exact-device-name
   ```

2. **Check device name**
   - Must match exactly what's shown in MyJDownloader web interface
   - Case-sensitive
   - No typos

3. **Check JDownloader status**
   - Is JDownloader running?
   - Is it connected to MyJDownloader cloud?
   - Check "My.JDownloader" icon in JD interface

4. **Test directly with jd2-controller**
   ```bash
   cd jd2-controller
   python src/test_connection.py
   ```

### Problem: Commands Timing Out
```
❌ timeout: Command took too long
```

**Solutions**:
1. MyJDownloader API can be slow (100-500ms typical)
2. Check network connectivity
3. Increase timeout in controller code if needed
4. Verify JDownloader is responsive

### Problem: Device Offline
```
❌ Error: Device is offline
```

**Solutions**:
1. Restart JDownloader
2. Check internet connection
3. Log out and back into MyJDownloader
4. Wait a few minutes for reconnection

## Performance Issues

### Problem: High Latency
Commands take several seconds to respond.

**Causes & Solutions**:

1. **Network latency**
   - Check ping times between components
   - Consider deploying relay closer to controller

2. **MyJDownloader API**
   - API itself can be slow
   - Normal latency: 200-1000ms
   - Can't be improved (third-party service)

3. **Server overload**
   - Check CPU/memory usage
   - Scale server resources
   - Optimize code

### Problem: Connection Drops
Connections frequently disconnect/reconnect.

**Solutions**:

1. **Network instability**
   - Check internet connection stability
   - Use wired connection instead of WiFi
   - Check for packet loss: `ping -c 100 relay-server`

2. **Timeout too aggressive**
   - Increase WebSocket timeout
   - Implement keepalive/ping messages

3. **Server restarts**
   - Check relay server logs
   - Setup monitoring/alerting
   - Use process manager (systemd)

### Problem: Memory Leak
Server memory usage grows over time.

**Solutions**:
1. Restart service regularly (systemd restart policy)
2. Report issue on GitHub with logs
3. Monitor with tools like `htop` or `prometheus`

## Systemd Service Issues

### Problem: Service Won't Start
```
systemctl status jd2-relay
● jd2-relay.service - JDownloader WebSocket Relay Server
   Loaded: loaded
   Active: failed
```

**Solutions**:

1. **Check service file**
   ```bash
   # Verify paths are correct
   sudo nano /etc/systemd/system/jd2-relay.service
   
   # Check User/Group exists
   id jd2-relay
   
   # Check WorkingDirectory exists
   ls -la /opt/jd2-relay
   ```

2. **Check logs**
   ```bash
   sudo journalctl -u jd2-relay -n 50
   sudo journalctl -u jd2-relay -f
   ```

3. **Test manually**
   ```bash
   sudo -u jd2-relay /opt/jd2-relay/venv/bin/python /opt/jd2-relay/src/relay/relay_server.py
   ```

4. **Reload systemd**
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl restart jd2-relay
   ```

### Problem: Service Starts But Crashes
```
Active: activating (auto-restart)
```

**Solutions**:
1. **Check environment**
   ```bash
   # Add EnvironmentFile to service
   EnvironmentFile=/opt/jd2-relay/.env
   ```

2. **Check permissions**
   ```bash
   # Files owned by correct user
   sudo chown -R jd2-relay:jd2-relay /opt/jd2-relay
   ```

3. **View crash logs**
   ```bash
   sudo journalctl -u jd2-relay --since "5 minutes ago"
   ```

## Docker Issues

### Problem: Container Won't Start
```
docker: Error response from daemon: ...
```

**Solutions**:

1. **Check logs**
   ```bash
   docker logs jd2-relay
   docker logs --tail 50 jd2-relay
   ```

2. **Port conflict**
   ```bash
   # Use different port
   docker run -p 9090:8080 ...
   ```

3. **Environment variables**
   ```bash
   # Check env file
   cat .env
   
   # Pass explicitly
   docker run -e PORT=8080 -e HOST=0.0.0.0 ...
   ```

4. **Rebuild image**
   ```bash
   docker build --no-cache -t jd2-relay .
   ```

### Problem: Can't Connect to Container
```
curl: (7) Failed to connect to localhost port 8080
```

**Solutions**:
1. **Check port mapping**
   ```bash
   docker ps
   # Look for PORT column: 0.0.0.0:8080->8080/tcp
   ```

2. **Check container is running**
   ```bash
   docker ps -a
   # STATUS should be "Up"
   ```

3. **Check container network**
   ```bash
   docker network inspect bridge
   ```

## Debugging Tips

### Enable Verbose Logging

**Relay Server:**
```bash
# In .env
LOG_LEVEL=debug
```

**Controller Client:**
Add debug prints:
```python
print(f"DEBUG: Received message: {message}")
```

### Test Individual Components

**1. Test Relay Server**
```bash
# Health check
curl http://localhost:8080/health

# List controllers
curl http://localhost:8080/controllers

# Interactive docs
open http://localhost:8080/docs
```

**2. Test WebSocket with curl**
```bash
# Install websocat
curl -o websocat https://github.com/vi/websocat/releases/download/v1.11.0/websocat_linux64
chmod +x websocat

# Test controller endpoint
./websocat ws://localhost:8080/ws/controller?controller_id=test

# In another terminal, test client endpoint
./websocat ws://localhost:8080/ws/client?controller_id=test
```

**3. Test Python WebSocket**
```python
import asyncio
import websockets
import json

async def test_connection():
    uri = "ws://localhost:8080/ws/controller?controller_id=test"
    
    async with websockets.connect(uri) as ws:
        # Receive welcome
        welcome = await ws.recv()
        print(f"Welcome: {welcome}")
        
        # Wait for messages
        async for message in ws:
            print(f"Received: {message}")

asyncio.run(test_connection())
```

### Check Logs

**Relay Server (systemd):**
```bash
sudo journalctl -u jd2-relay -f
sudo journalctl -u jd2-relay --since "1 hour ago"
```

**Controller Client (systemd):**
```bash
sudo journalctl -u jd2-controller-client -f
```

**Docker:**
```bash
docker logs -f jd2-relay
docker logs --tail 100 jd2-relay
```

### Network Diagnostics

```bash
# Test connectivity
ping relay-server

# Test port
nc -zv relay-server 8080
telnet relay-server 8080

# Trace route
traceroute relay-server

# Check listening ports
netstat -tlnp | grep 8080
ss -tlnp | grep 8080
```

## Getting Help

If you're still stuck:

1. **Check logs** - Most issues are logged
2. **Search GitHub issues** - Someone might have had the same problem
3. **Create issue** with:
   - Exact error message
   - Logs from all components
   - Steps to reproduce
   - System information (OS, Python version, etc.)

## Common Error Messages

| Error | Cause | Solution |
|-------|-------|----------|
| `Connection refused` | Server not running | Start relay server |
| `Controller not found` | Controller not connected | Start controller client |
| `Invalid API key` | Wrong auth credentials | Check API_KEY in .env |
| `Address already in use` | Port conflict | Kill process or change port |
| `Module not found` | Missing dependency | pip install -r requirements.txt |
| `Permission denied` | Insufficient permissions | Check file ownership/ports |
| `Certificate verify failed` | SSL issue | Use proper certificates or disable verification (dev only) |
| `Timeout` | Network/JD slow | Check connectivity, increase timeout |

## Performance Tuning

### Reduce Latency
1. Deploy relay server closer to controller
2. Use wired ethernet instead of WiFi
3. Optimize network route
4. Use CDN for static files

### Improve Reliability
1. Setup monitoring (Prometheus/Grafana)
2. Configure auto-restart (systemd)
3. Use reverse proxy (nginx)
4. Implement health checks
5. Setup alerting

### Scale for Multiple Users
1. Add more relay server instances
2. Use load balancer
3. Implement Redis for shared state
4. Add message queue for buffering
5. Monitor resource usage
