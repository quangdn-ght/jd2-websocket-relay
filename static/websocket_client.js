// WebSocket and connection state
let ws = null;
let relayConnected = false;
let controllerConnected = false;
let reconnectAttempts = 0;
let reconnectTimer = null;
const maxReconnectDelay = 30000; // 30 seconds
let monitoringInterval = null;

// Store credentials for reconnection
let jdEmail = '';
let jdPassword = '';
let jdDeviceId = '';

// Tab management
function switchTab(tabName) {
    // Remove active class from all tabs and contents
    document.querySelectorAll('.tab-button').forEach(btn => {
        btn.classList.remove('active');
    });
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    
    // Add active class to selected tab and content
    event.target.classList.add('active');
    document.getElementById(tabName).classList.add('active');
    
    // Fetch data for the active tab
    if (tabName === 'link-collector') {
        getLinkgrabber();
    } else if (tabName === 'current-downloads') {
        getDownloads();
    }
}

// Cookie management functions
const CookieManager = {
    // Set a cookie with long expiration (10 years)
    setCookie(name, value) {
        const expirationDate = new Date();
        expirationDate.setFullYear(expirationDate.getFullYear() + 10);
        document.cookie = `${name}=${encodeURIComponent(value)}; expires=${expirationDate.toUTCString()}; path=/; SameSite=Strict`;
    },
    
    // Get a cookie by name
    getCookie(name) {
        const nameEQ = name + "=";
        const ca = document.cookie.split(';');
        for(let i = 0; i < ca.length; i++) {
            let c = ca[i];
            while (c.charAt(0) === ' ') c = c.substring(1, c.length);
            if (c.indexOf(nameEQ) === 0) return decodeURIComponent(c.substring(nameEQ.length, c.length));
        }
        return null;
    },
    
    // Delete a cookie
    deleteCookie(name) {
        document.cookie = `${name}=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/;`;
    },
    
    // Save session data
    saveSession(email, password, devices) {
        this.setCookie('jd_email', email);
        this.setCookie('jd_password', password);
        this.setCookie('jd_devices', JSON.stringify(devices));
        this.setCookie('jd_logged_in', 'true');
    },
    
    // Load session data
    loadSession() {
        const email = this.getCookie('jd_email');
        const password = this.getCookie('jd_password');
        const devicesStr = this.getCookie('jd_devices');
        const loggedIn = this.getCookie('jd_logged_in');
        
        if (loggedIn === 'true' && email && password) {
            return {
                email,
                password,
                devices: devicesStr ? JSON.parse(devicesStr) : []
            };
        }
        return null;
    },
    
    // Clear session data
    clearSession() {
        this.deleteCookie('jd_email');
        this.deleteCookie('jd_password');
        this.deleteCookie('jd_devices');
        this.deleteCookie('jd_logged_in');
    }
};

// Connect to relay server (modified to connect directly to JDownloader)
function connectToRelay() {
    const relayUrl = document.getElementById('relayUrl').value.trim();
    let deviceId = document.getElementById('controllerId').value.trim();
    
    // If dropdown is empty, try manual input
    if (!deviceId) {
        deviceId = document.getElementById('controllerIdManual').value.trim();
    }
    
    if (!relayUrl) {
        log('Please login first to get devices', 'error');
        return;
    }
    
    if (!deviceId) {
        log('Please select or enter a device ID', 'error');
        return;
    }
    
    if (!jdEmail || !jdPassword) {
        log('Please login first', 'error');
        return;
    }
    
    // Store device ID for reconnection
    jdDeviceId = deviceId;
    
    // Normalize URL
    let normalizedUrl = relayUrl;
    if (!normalizedUrl.startsWith('ws://') && !normalizedUrl.startsWith('wss://')) {
        normalizedUrl = 'ws://' + normalizedUrl;
    }
    
    const wsUrl = `${normalizedUrl}/ws/jdownloader?device_id=${encodeURIComponent(deviceId)}&email=${encodeURIComponent(jdEmail)}&password=${encodeURIComponent(jdPassword)}`;
    log(`Connecting to JDownloader via relay...`, 'info');
    
    try {
        ws = new WebSocket(wsUrl);
        
        ws.onopen = () => {
            log('✅ WebSocket connection established', 'success');
            relayConnected = true;
            reconnectAttempts = 0;
            updateRelayStatus();
        };
        
        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                handleMessage(data);
            } catch (error) {
                log(`Error parsing message: ${error}`, 'error');
            }
        };
        
        ws.onerror = (error) => {
            log(`❌ WebSocket error`, 'error');
            relayConnected = false;
            updateRelayStatus();
        };
        
        ws.onclose = () => {
            log('⚠️ Connection to relay closed', 'warning');
            relayConnected = false;
            controllerConnected = false;
            updateRelayStatus();
            updateStatus(false);
            
            // Auto-reconnect with exponential backoff
            scheduleReconnect();
        };
        
    } catch (error) {
        log(`Failed to connect: ${error}`, 'error');
    }
}

// Disconnect from relay
function disconnectFromRelay() {
    if (reconnectTimer) {
        clearTimeout(reconnectTimer);
        reconnectTimer = null;
    }
    
    if (ws) {
        ws.close();
        ws = null;
    }
    
    relayConnected = false;
    controllerConnected = false;
    updateRelayStatus();
    updateStatus(false);
    log('Disconnected from relay', 'info');
}

// Schedule reconnection with exponential backoff
function scheduleReconnect() {
    if (reconnectTimer) {
        return; // Already scheduled
    }
    
    const delay = Math.min(1000 * Math.pow(2, reconnectAttempts), maxReconnectDelay);
    reconnectAttempts++;
    
    log(`Reconnecting in ${(delay / 1000).toFixed(1)} seconds... (attempt ${reconnectAttempts})`, 'info');
    
    reconnectTimer = setTimeout(() => {
        reconnectTimer = null;
        connectToRelay();
    }, delay);
}

// Update relay connection status
function updateRelayStatus() {
    const statusDot = document.getElementById('statusDot');
    const statusText = document.getElementById('statusText');
    
    if (relayConnected) {
        statusDot.classList.add('connected');
        if (controllerConnected) {
            statusText.textContent = 'Connected to Controller';
        } else {
            statusText.textContent = 'Connected to Relay (waiting for controller)';
        }
    } else {
        statusDot.classList.remove('connected');
        statusText.textContent = 'Disconnected';
    }
}

// Login to My.JDownloader and get device list
async function loginToJDownloader() {
    const username = document.getElementById('jdUsername').value.trim();
    const password = document.getElementById('jdPassword').value.trim();
    
    if (!username || !password) {
        log('Please enter My.JDownloader credentials', 'error');
        return;
    }
    
    log('Logging in to My.JDownloader...', 'info');
    
    try {
        const response = await fetch('/api/jdownloader/devices', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                email: username,
                password: password
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            log(`Login failed: ${error.detail || 'Unknown error'}`, 'error');
            return;
        }
        
        const data = await response.json();
        
        if (data.devices && data.devices.length > 0) {
            // Store credentials for WebSocket connection
            jdEmail = username;
            jdPassword = password;
            
            // Save to cookies
            CookieManager.saveSession(username, password, data.devices);
            
            log(`✅ Found ${data.devices.length} device(s) - Session saved`, 'success');
            
            // Populate device dropdown
            populateDeviceDropdown(data.devices);
            
            log('Select a device from the dropdown and click "Connect to Relay"', 'info');
        } else {
            log('No devices found. Make sure JDownloader is running and connected to My.JDownloader', 'warning');
        }
        
    } catch (error) {
        log(`Login error: ${error.message}`, 'error');
    }
}

// Populate device dropdown
function populateDeviceDropdown(devices) {
    const select = document.getElementById('controllerId');
    select.innerHTML = '<option value="">-- Select a device --</option>';
    
    devices.forEach(device => {
        const option = document.createElement('option');
        option.value = device.id;
        option.textContent = `${device.name} (${device.type}) - ${device.id}`;
        select.appendChild(option);
    });
}

// Logout function
function logout() {
    // Clear cookies
    CookieManager.clearSession();
    
    // Disconnect from relay
    disconnectFromRelay();
    
    // Clear credentials
    jdEmail = '';
    jdPassword = '';
    jdDeviceId = '';
    
    // Clear form fields
    document.getElementById('jdUsername').value = '';
    document.getElementById('jdPassword').value = '';
    document.getElementById('controllerId').innerHTML = '<option value="">-- Select a device or enter manually --</option>';
    
    log('✅ Logged out successfully', 'success');
}

// Legacy function for backward compatibility (kept for old code)
function connectToWebSocket() {
    connectToRelay();
}

// Handle incoming messages
function handleMessage(data) {
    const type = data.type;

    if (type === 'welcome') {
        log(data.message, 'success');
        if (data.controller_id) {
            log(`Connected to controller: ${data.controller_id}`, 'success');
            controllerConnected = true;
            updateRelayStatus();
        }
    } else if (type === 'response') {
        handleResponse(data);
    } else if (type === 'monitoring_update') {
        handleMonitoringUpdate(data);
    } else if (type === 'error') {
        log(`Error: ${data.error}`, 'error');
        
        // If controller not found, mark as disconnected
        if (data.error && data.error.includes('Controller')) {
            controllerConnected = false;
            updateRelayStatus();
        }
    }
}

// Send command through WebSocket
function sendCommand(command) {
    if (!ws || ws.readyState !== WebSocket.OPEN) {
        log('Not connected to relay server', 'error');
        return;
    }

    log(`Sending command: ${command.action}`, 'info');
    ws.send(JSON.stringify(command));
}

// Handle command responses
function handleResponse(data) {
    const action = data.action;
    
    if (data.success) {
        log(`✅ ${action}: ${data.message || 'Success'}`, 'success');
        
        if (action === 'connect' && data.device_name) {
            log(`Connected to device: ${data.device_name}`, 'success');
        }
        
        if (action === 'get_downloads' && data.downloads) {
            displayDownloads(data.downloads);
        }
        
        if (action === 'get_linkgrabber' && data.links) {
            displayLinkgrabber(data.links);
        }
        
        if (action === 'get_linkgrabber_links' && data.links) {
            displayPackageChildren(data.package_uuid, data.links);
        }
        
        if (action === 'move_to_downloads') {
            // Refresh both lists after moving
            setTimeout(() => {
                getLinkgrabber();
                getDownloads();
            }, 500);
        }
        
        if (action === 'status') {
            updateStats(data);
        }
    } else {
        log(`❌ ${action}: ${data.error}`, 'error');
    }
}

// Handle monitoring updates
function handleMonitoringUpdate(data) {
    const status = data.status;
    
    if (status && status.success) {
        updateStats(status);
        
        if (data.downloads) {
            displayDownloads(data.downloads);
        }
    }
}

// Update connection status
function updateStatus(connected) {
    const statusDot = document.getElementById('statusDot');
    const statusText = document.getElementById('statusText');
    
    if (connected) {
        statusDot.classList.add('connected');
        statusText.textContent = 'Connected';
    } else {
        statusDot.classList.remove('connected');
        statusText.textContent = 'Disconnected';
    }
}

// Update statistics
function updateStats(data) {
    document.getElementById('activeDownloads').textContent = data.active_downloads || 0;
    document.getElementById('totalDownloads').textContent = data.total_downloads || 0;
    document.getElementById('progress').textContent = (data.progress || 0).toFixed(1) + '%';
}

// Display downloads
function displayDownloads(downloads) {
    const container = document.getElementById('downloadsList');
    
    if (!downloads || downloads.length === 0) {
        container.innerHTML = '<p style="text-align: center; color: #999;">No downloads to display</p>';
        return;
    }
    
    container.innerHTML = downloads.map(pkg => {
        // Handle package data from JDownloader API
        const name = pkg.name || 'Unknown Package';
        const bytesLoaded = pkg.bytesLoaded || 0;
        const bytesTotal = pkg.bytesTotal || 0;
        const progress = bytesTotal > 0 
            ? (bytesLoaded / bytesTotal * 100).toFixed(1) 
            : 0;
        
        // Determine status
        let status = 'Idle';
        if (pkg.finished) {
            status = 'Finished';
        } else if (pkg.running) {
            status = 'Downloading';
        } else if (pkg.enabled === false) {
            status = 'Disabled';
        }
        
        const eta = pkg.eta || 0;
        const etaText = eta > 0 ? ` - ETA: ${formatETA(eta)}` : '';
        const speed = pkg.speed || 0;
        const speedText = speed > 0 ? ` (${formatBytes(speed)}/s)` : '';
        const childCount = pkg.childCount || 0;
        
        return `
            <div class="download-item">
                <div class="download-name">📦 ${name} ${childCount > 0 ? `(${childCount} files)` : ''}</div>
                <div class="download-progress">
                    <span>Status: ${status}${speedText}${etaText}</span>
                    <span>${formatBytes(bytesLoaded)} / ${formatBytes(bytesTotal)}</span>
                </div>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: ${progress}%"></div>
                </div>
            </div>
        `;
    }).join('');
}

// Display linkgrabber items
function displayLinkgrabber(links) {
    const container = document.getElementById('linkgrabberList');
    
    if (!links || links.length === 0) {
        container.innerHTML = '<p style="text-align: center; color: #999;">No links in collector</p>';
        return;
    }
    
    container.innerHTML = links.map((pkg, index) => {
        // Handle linkgrabber data from JDownloader LinkGrabber API
        const name = pkg.name || 'Unknown Package';
        const bytesTotal = pkg.bytesTotal || 0;
        const childCount = pkg.childCount || 0;
        const enabled = pkg.enabled !== false;
        const onlineCount = pkg.onlineCount || 0;
        const offlineCount = pkg.offlineCount || 0;
        const unknownCount = pkg.unknownCount || 0;
        const saveTo = pkg.saveTo || '';
        const uuid = pkg.uuid || index;
        
        // Status indicator based on online/offline counts
        let statusIcon = '🟡'; // pending/unknown
        let statusText = 'Checking';
        
        if (onlineCount > 0 && offlineCount === 0) {
            statusIcon = '🟢';
            statusText = `Online (${onlineCount} links)`;
        } else if (offlineCount > 0 && onlineCount === 0) {
            statusIcon = '🔴';
            statusText = `Offline (${offlineCount} links)`;
        } else if (onlineCount > 0 && offlineCount > 0) {
            statusIcon = '🟠';
            statusText = `Mixed (${onlineCount} online, ${offlineCount} offline)`;
        } else if (unknownCount > 0) {
            statusIcon = '🟡';
            statusText = `Checking (${unknownCount} unknown)`;
        }
        
        if (!enabled) {
            statusIcon = '⚫';
            statusText = 'Disabled';
        }
        
        const saveToText = saveTo ? `<br><small>📁 ${saveTo}</small>` : '';
        const expandable = childCount > 0 ? 'expandable' : '';
        const expandIndicator = childCount > 0 ? '<span class="expand-indicator">▼</span>' : '';
        
        return `
            <div class="download-item ${expandable}" data-uuid="${uuid}" style="border-left-color: ${enabled ? '#667eea' : '#999'};">
                <div onclick="${childCount > 0 ? `toggleLinkgrabberPackage(${uuid})` : ''}" style="${childCount > 0 ? 'cursor: pointer;' : ''}">
                    <div class="download-name">${statusIcon} ${name} ${childCount > 0 ? `(${childCount} links)` : ''}${expandIndicator}${saveToText}</div>
                    <div class="download-progress">
                        <span>Status: ${statusText}</span>
                        <span>Size: ${formatBytes(bytesTotal)}</span>
                    </div>
                </div>
                <div class="item-actions">
                    <button class="btn-small btn-add" onclick="event.stopPropagation(); moveToDownloads(${uuid})">
                        ⬇️ Add to Downloads
                    </button>
                </div>
                <div id="children-${uuid}" class="child-items" style="display: none;"></div>
            </div>
        `;
    }).join('');
}

// Toggle linkgrabber package expansion
async function toggleLinkgrabberPackage(uuid) {
    const packageElement = document.querySelector(`[data-uuid="${uuid}"]`);
    const childrenContainer = document.getElementById(`children-${uuid}`);
    
    if (!packageElement || !childrenContainer) return;
    
    // Toggle expanded state
    const isExpanded = packageElement.classList.contains('expanded');
    
    if (isExpanded) {
        // Collapse
        packageElement.classList.remove('expanded');
        childrenContainer.style.display = 'none';
        childrenContainer.innerHTML = '';
    } else {
        // Expand - fetch children
        packageElement.classList.add('expanded');
        childrenContainer.style.display = 'block';
        childrenContainer.innerHTML = '<p style="text-align: center; color: #999; padding: 10px;">Loading...</p>';
        
        // Send command to get package details
        sendCommand({
            action: 'get_linkgrabber_links',
            package_uuid: uuid
        });
    }
}

// Move linkgrabber package to downloads
function moveToDownloads(packageUuid) {
    if (!ws || ws.readyState !== WebSocket.OPEN) {
        log('Not connected to relay server', 'error');
        return;
    }
    
    sendCommand({
        action: 'move_to_downloads',
        package_ids: [packageUuid],
        link_ids: []
    });
    
    log(`Moving package to downloads...`, 'info');
}

// Display child links for a package
function displayPackageChildren(uuid, children) {
    const childrenContainer = document.getElementById(`children-${uuid}`);
    
    if (!childrenContainer) return;
    
    if (!children || children.length === 0) {
        childrenContainer.innerHTML = '<p style="text-align: center; color: #999; padding: 10px;">No links found</p>';
        return;
    }
    
    childrenContainer.innerHTML = children.map(link => {
        const name = link.name || 'Unknown';
        const url = link.url || '';
        const bytesTotal = link.bytesTotal || 0;
        const availability = link.availability || 'UNKNOWN';
        const enabled = link.enabled !== false;
        
        // Status indicator
        let statusIcon = '🟡';
        let statusColor = '#6c757d';
        
        if (availability === 'ONLINE') {
            statusIcon = '🟢';
            statusColor = '#28a745';
        } else if (availability === 'OFFLINE') {
            statusIcon = '🔴';
            statusColor = '#dc3545';
        }
        
        if (!enabled) {
            statusIcon = '⚫';
            statusColor = '#999';
        }
        
        return `
            <div class="child-item" style="border-left-color: ${statusColor};">
                <div class="child-item-name">${statusIcon} ${name}</div>
                <div class="child-item-details">
                    <span>${availability}</span>
                    <span>${formatBytes(bytesTotal)}</span>
                </div>
                ${url ? `<div style="font-size: 10px; color: #adb5bd; margin-top: 4px; word-break: break-all;">${url}</div>` : ''}
            </div>
        `;
    }).join('');
}

// Format bytes
function formatBytes(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// Format ETA (milliseconds to readable time)
function formatETA(ms) {
    const seconds = Math.floor(ms / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    
    if (hours > 0) {
        return `${hours}h ${minutes % 60}m`;
    } else if (minutes > 0) {
        return `${minutes}m ${seconds % 60}s`;
    } else {
        return `${seconds}s`;
    }
}

// Log message
function log(message, type = 'info') {
    const logOutput = document.getElementById('logOutput');
    const entry = document.createElement('div');
    entry.className = `log-entry log-${type}`;
    entry.textContent = `[${new Date().toLocaleTimeString()}] ${message}`;
    logOutput.appendChild(entry);
    logOutput.scrollTop = logOutput.scrollHeight;
}

// Command functions
function connectToJD() {
    if (!ws || ws.readyState !== WebSocket.OPEN) {
        log('Not connected to relay server', 'error');
        return;
    }
    sendCommand({ action: 'connect' });
}

function disconnectFromJD() {
    sendCommand({ action: 'disconnect' });
}

function addLinks() {
    const linksText = document.getElementById('linksInput').value.trim();
    const packageName = document.getElementById('packageName').value.trim();
    const autoStart = document.getElementById('autoStart').checked;
    
    if (!linksText) {
        log('Please enter at least one link', 'warning');
        return;
    }
    
    const links = linksText.split('\n').filter(l => l.trim());
    
    sendCommand({
        action: 'add_links',
        links: links,
        package_name: packageName || undefined,
        auto_start: autoStart
    });
    
    // Clear input
    document.getElementById('linksInput').value = '';
}

function startDownloads() {
    sendCommand({ action: 'start' });
}

function pauseDownloads() {
    sendCommand({ action: 'pause' });
}

function stopDownloads() {
    sendCommand({ action: 'stop' });
}

function getStatus() {
    sendCommand({ action: 'status' });
}

function getDownloads() {
    sendCommand({ action: 'get_downloads' });
}

function getLinkgrabber() {
    sendCommand({ action: 'get_linkgrabber' });
}

function startMonitoring() {
    // Stop existing monitoring if any
    if (monitoringInterval) {
        clearInterval(monitoringInterval);
    }
    
    // Send start monitoring command
    sendCommand({ 
        action: 'start_monitoring',
        interval: 2 
    });
    
    // Start client-side polling every 2 seconds
    monitoringInterval = setInterval(() => {
        if (ws && ws.readyState === WebSocket.OPEN) {
            sendCommand({ action: 'get_downloads' });
            sendCommand({ action: 'get_linkgrabber' });
            sendCommand({ action: 'status' });
        }
    }, 2000);
    
    log('✅ Monitoring started - refreshing every 2 seconds', 'success');
}

function stopMonitoring() {
    if (monitoringInterval) {
        clearInterval(monitoringInterval);
        monitoringInterval = null;
    }
    
    sendCommand({ action: 'stop_monitoring' });
    log('⏹️ Monitoring stopped', 'warning');
}

// Initialize on page load
window.addEventListener('load', () => {
    // Try to load saved session from cookies
    const session = CookieManager.loadSession();
    
    if (session && session.email && session.password) {
        // Auto-fill credentials
        document.getElementById('jdUsername').value = session.email;
        document.getElementById('jdPassword').value = session.password;
        
        // Store in memory
        jdEmail = session.email;
        jdPassword = session.password;
        
        // Populate device dropdown if devices are available
        if (session.devices && session.devices.length > 0) {
            populateDeviceDropdown(session.devices);
            log(`✅ Session restored - ${session.devices.length} device(s) loaded from cookies`, 'success');
        }
        
        log('💡 Select a device and click "Connect to Relay" to start', 'info');
    } else {
        log('💡 Enter My.JDownloader credentials and click "Login & Get Devices"', 'info');
    }
    
    // Try to load saved relay URL from localStorage
    const savedRelayUrl = localStorage.getItem('relayUrl');
    if (savedRelayUrl) {
        document.getElementById('relayUrl').value = savedRelayUrl;
    }
    
    // Save relay URL when changed
    document.getElementById('relayUrl').addEventListener('change', (e) => {
        localStorage.setItem('relayUrl', e.target.value);
    });
});
