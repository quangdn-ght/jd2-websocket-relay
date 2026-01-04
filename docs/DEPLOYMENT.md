# Deployment Guide

## Prerequisites

### Relay Server (Cloud)
- Ubuntu 20.04+ or Debian 11+ server
- Python 3.8 or higher
- 1GB RAM minimum (2GB recommended)
- 10GB disk space
- Public IP address or domain name
- Open port 8080 (or custom port)

### Local Controller (NAS/Home Server)
- Python 3.8 or higher
- Network connectivity to relay server
- Access to JDownloader instance via MyJDownloader
- jd2-controller library installed

## Cloud Relay Server Deployment

### Option 1: DigitalOcean Droplet

#### 1. Create Droplet
```bash
# Use DigitalOcean control panel or doctl CLI
doctl compute droplet create jd2-relay \
  --image ubuntu-22-04-x64 \
  --size s-1vcpu-1gb \
  --region nyc1 \
  --ssh-keys YOUR_SSH_KEY_ID
```

#### 2. Connect to Server
```bash
ssh root@YOUR_DROPLET_IP
```

#### 3. Install Dependencies
```bash
# Update system
apt update && apt upgrade -y

# Install Python and pip
apt install -y python3 python3-pip python3-venv git

# Install nginx (optional, for reverse proxy)
apt install -y nginx certbot python3-certbot-nginx
```

#### 4. Create Service User
```bash
useradd -r -s /bin/bash -d /opt/jd2-relay jd2-relay
mkdir -p /opt/jd2-relay
chown jd2-relay:jd2-relay /opt/jd2-relay
```

#### 5. Deploy Application
```bash
# Switch to service user
su - jd2-relay

# Clone repository
git clone https://github.com/YOUR_USERNAME/jd2-websocket-relay.git /opt/jd2-relay
cd /opt/jd2-relay

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

#### 6. Configure Environment
```bash
# Create .env file
cp .env.example .env
nano .env
```

Edit `.env`:
```bash
HOST=0.0.0.0
PORT=8080

RELAY_NAME=My-JD-Relay
RELAY_ENVIRONMENT=production

# Enable authentication for production
API_KEY_ENABLED=true
API_KEY=your-secure-random-key-here

# Optional: Restrict controllers
CONTROLLER_ALLOWLIST=home-nas,work-server

RATE_LIMIT_ENABLED=true
RATE_LIMIT_PER_MINUTE=60

LOG_LEVEL=info
```

#### 7. Install Systemd Service
```bash
# Exit from jd2-relay user
exit

# Copy service file
cp /opt/jd2-relay/scripts/jd2-relay.service /etc/systemd/system/

# Edit service file to match your setup
nano /etc/systemd/system/jd2-relay.service

# Reload systemd
systemctl daemon-reload

# Enable and start service
systemctl enable jd2-relay
systemctl start jd2-relay

# Check status
systemctl status jd2-relay
```

#### 8. Configure Firewall
```bash
# Allow SSH
ufw allow OpenSSH

# Allow relay port
ufw allow 8080/tcp

# Enable firewall
ufw enable
```

#### 9. (Optional) Setup Nginx Reverse Proxy
```bash
# Create nginx config
cat > /etc/nginx/sites-available/jd2-relay << 'EOF'
server {
    listen 80;
    server_name jd2-relay.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 86400;
    }
}
EOF

# Enable site
ln -s /etc/nginx/sites-available/jd2-relay /etc/nginx/sites-enabled/
nginx -t
systemctl restart nginx

# Setup SSL with Let's Encrypt
certbot --nginx -d jd2-relay.yourdomain.com
```

### Option 2: AWS EC2

#### 1. Launch EC2 Instance
- AMI: Ubuntu Server 22.04 LTS
- Instance type: t3.micro (or t3.small)
- Security group: Allow ports 22 (SSH) and 8080
- Allocate Elastic IP for static IP

#### 2. Follow Same Steps as DigitalOcean
Follow steps 2-9 from DigitalOcean section above.

### Option 3: Google Cloud Platform

#### 1. Create VM Instance
```bash
gcloud compute instances create jd2-relay \
  --image-family=ubuntu-2204-lts \
  --image-project=ubuntu-os-cloud \
  --machine-type=e2-micro \
  --zone=us-central1-a
```

#### 2. Configure Firewall
```bash
gcloud compute firewall-rules create allow-jd2-relay \
  --allow=tcp:8080 \
  --source-ranges=0.0.0.0/0
```

#### 3. Follow Same Deployment Steps
Follow steps from DigitalOcean section.

### Option 4: Docker Deployment

#### 1. Create Dockerfile
```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8080

CMD ["python", "src/relay/relay_server.py"]
```

#### 2. Build and Run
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

#### 3. Docker Compose
```yaml
version: '3.8'

services:
  relay:
    build: .
    ports:
      - "8080:8080"
    env_file:
      - .env
    restart: unless-stopped
    volumes:
      - ./logs:/app/logs
```

Run with:
```bash
docker-compose up -d
```

## Local Controller Deployment

### Prerequisites
1. JDownloader installed and running
2. MyJDownloader account configured
3. jd2-controller library installed

### Option 1: Synology NAS

#### 1. Install Python
- Open Package Center
- Install Python 3.9 or higher

#### 2. SSH to NAS
```bash
ssh admin@nas-ip
```

#### 3. Setup Application
```bash
# Create directory
mkdir -p /volume1/docker/jd2-controller
cd /volume1/docker/jd2-controller

# Clone repository
git clone https://github.com/YOUR_USERNAME/jd2-websocket-relay.git .

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

#### 4. Configure Environment
```bash
cp .env.controller.example .env
nano .env
```

Edit `.env`:
```bash
RELAY_URL=wss://jd2-relay.yourdomain.com
CONTROLLER_ID=home-nas
CONTROLLER_NAME=Home Synology NAS

# JDownloader credentials (in jd2-controller/.env)
# MJD_EMAIL=your-email@example.com
# MJD_PASSWORD=your-password
# MJD_DEVICE_NAME=your-device
```

#### 5. Create Startup Script
```bash
# Copy service script
cp scripts/start_controller_client.sh /usr/local/bin/

# Make executable
chmod +x /usr/local/bin/start_controller_client.sh

# Test run
/usr/local/bin/start_controller_client.sh
```

#### 6. Setup Auto-Start
Create Task Scheduler entry:
- Trigger: Boot-up
- User: Your user
- Command: `/usr/local/bin/start_controller_client.sh`

### Option 2: Linux Server with Systemd

#### 1. Install Application
```bash
# Create user
sudo useradd -r -s /bin/bash -d /home/jdownloader jdownloader
sudo mkdir -p /home/jdownloader
sudo chown jdownloader:jdownloader /home/jdownloader

# Clone repository
sudo -u jdownloader git clone https://github.com/YOUR_USERNAME/jd2-websocket-relay.git /home/jdownloader/jd2-websocket-relay

cd /home/jdownloader/jd2-websocket-relay

# Setup virtualenv
sudo -u jdownloader python3 -m venv venv
sudo -u jdownloader venv/bin/pip install -r requirements.txt
```

#### 2. Configure
```bash
sudo -u jdownloader cp .env.controller.example .env
sudo -u jdownloader nano .env
```

#### 3. Install Systemd Service
```bash
# Copy service file
sudo cp scripts/jd2-controller-client.service /etc/systemd/system/

# Edit paths if needed
sudo nano /etc/systemd/system/jd2-controller-client.service

# Reload and start
sudo systemctl daemon-reload
sudo systemctl enable jd2-controller-client
sudo systemctl start jd2-controller-client

# Check status
sudo systemctl status jd2-controller-client
```

### Option 3: Windows

#### 1. Install Python
Download and install Python 3.8+ from python.org

#### 2. Setup Application
```powershell
# Clone repository
git clone https://github.com/YOUR_USERNAME/jd2-websocket-relay.git C:\jd2-relay
cd C:\jd2-relay

# Create virtual environment
python -m venv venv
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

#### 3. Configure
```powershell
copy .env.controller.example .env
notepad .env
```

#### 4. Create Windows Service
Use NSSM (Non-Sucking Service Manager):
```powershell
# Download NSSM from nssm.cc

# Install service
nssm install JD2Controller C:\jd2-relay\venv\Scripts\python.exe
nssm set JD2Controller AppParameters "C:\jd2-relay\src\client\controller_client.py --relay wss://your-relay.com --controller-id windows-pc"
nssm set JD2Controller AppDirectory C:\jd2-relay
nssm set JD2Controller DisplayName "JD2 Controller Client"
nssm set JD2Controller Description "JDownloader WebSocket Controller Client"
nssm set JD2Controller Start SERVICE_AUTO_START

# Start service
nssm start JD2Controller
```

### Option 4: Docker

```bash
# Run controller as Docker container
docker run -d \
  --name jd2-controller \
  --restart unless-stopped \
  -e RELAY_URL=wss://your-relay.com \
  -e CONTROLLER_ID=docker-controller \
  -e CONTROLLER_NAME="Docker Controller" \
  -v /path/to/jd2-controller/.env:/app/jd2-controller/.env \
  jd2-controller
```

## Post-Deployment

### 1. Verify Relay Server
```bash
# Check health endpoint
curl http://your-relay-server:8080/health

# View logs
journalctl -u jd2-relay -f
```

### 2. Verify Controller Connection
```bash
# Check controller logs
journalctl -u jd2-controller-client -f

# Or on NAS
cat /var/log/jd2-controller.log
```

### 3. Test Web Client
1. Open browser to `http://your-relay-server:8080/demo`
2. Enter relay URL: `ws://your-relay-server:8080`
3. Enter controller ID: `your-controller-id`
4. Click "Connect to Relay"
5. Try "Connect to JDownloader" button

### 4. Monitor System
```bash
# Check running processes
ps aux | grep python

# Check listening ports
netstat -tlnp | grep 8080

# View system resources
htop
```

## Security Hardening

### 1. Enable HTTPS/WSS
Always use TLS in production:
- Use Let's Encrypt for free SSL certificates
- Configure nginx/Apache as reverse proxy
- Update client URLs to use `wss://` instead of `ws://`

### 2. Enable Authentication
```bash
# Generate secure API key
openssl rand -hex 32

# Add to .env
API_KEY_ENABLED=true
API_KEY=your-generated-key
```

### 3. Configure Firewall
```bash
# Restrict SSH to specific IPs
ufw allow from YOUR_IP to any port 22

# Rate limit connections
ufw limit 8080/tcp
```

### 4. Regular Updates
```bash
# Update system packages
apt update && apt upgrade -y

# Update Python dependencies
pip install --upgrade -r requirements.txt
```

### 5. Monitoring
- Setup log rotation
- Configure alerts for service failures
- Monitor resource usage
- Track connection metrics

## Troubleshooting

See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for common issues and solutions.

## Backup and Recovery

### Backup Configuration
```bash
# Backup .env files
tar -czf jd2-relay-config-$(date +%Y%m%d).tar.gz .env .env.*

# Backup logs (optional)
tar -czf jd2-relay-logs-$(date +%Y%m%d).tar.gz /var/log/jd2-*
```

### Restore
```bash
# Restore configuration
tar -xzf jd2-relay-config-20260104.tar.gz

# Restart services
systemctl restart jd2-relay
systemctl restart jd2-controller-client
```
