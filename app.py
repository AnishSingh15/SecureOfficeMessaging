"""
PrivateSMS - Simple All-in-One Server
Everything in one file: Admin panel + Mobile receiver + Message routing
"""

import os
import json
import uuid
import hashlib
from datetime import datetime
from flask import Flask, render_template_string, request, jsonify
from flask_socketio import SocketIO, emit, join_room
from crypto_utils import SecureMessaging, generate_device_token

# Configuration
PORT = 5050
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "secure123"
SECRET_KEY = 'PrivateSMS_Default_Key_Change_Me!'

app = Flask(__name__)
app.config['SECRET_KEY'] = SECRET_KEY
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

crypto = SecureMessaging(SECRET_KEY)

# Storage
devices = {}  # {device_id: {name, token_hash, sid, connected}}
messages = []  # [{id, text, priority, timestamp}]


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def get_local_ip():
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"


LOCAL_IP = get_local_ip()


# ==================== ADMIN PAGE ====================
ADMIN_HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🔒 PrivateSMS Admin</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            color: #fff;
            padding: 20px;
        }
        .container { max-width: 800px; margin: 0 auto; }
        h1 { text-align: center; margin-bottom: 10px; }
        .subtitle { text-align: center; color: #888; margin-bottom: 30px; }
        
        .card {
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 20px;
        }
        
        .stats {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 15px;
            margin-bottom: 20px;
        }
        
        .stat {
            background: rgba(255,255,255,0.05);
            border-radius: 10px;
            padding: 20px;
            text-align: center;
        }
        
        .stat h3 { font-size: 2em; color: #4CAF50; }
        .stat p { color: #888; margin-top: 5px; }
        
        textarea {
            width: 100%;
            height: 100px;
            background: rgba(0,0,0,0.3);
            border: 1px solid rgba(255,255,255,0.1);
            border-radius: 10px;
            padding: 15px;
            color: #fff;
            font-size: 16px;
            margin-bottom: 15px;
            resize: vertical;
        }
        
        textarea:focus { outline: none; border-color: #4CAF50; }
        
        .priority-btns {
            display: flex;
            gap: 10px;
            margin-bottom: 15px;
        }
        
        .priority-btn {
            flex: 1;
            padding: 10px;
            border: 2px solid rgba(255,255,255,0.2);
            background: transparent;
            color: #fff;
            border-radius: 8px;
            cursor: pointer;
        }
        
        .priority-btn.active { border-color: #4CAF50; background: rgba(76,175,80,0.2); }
        .priority-btn.urgent.active { border-color: #ff9800; background: rgba(255,152,0,0.2); }
        .priority-btn.emergency.active { border-color: #f44336; background: rgba(244,67,54,0.2); }
        
        .send-btn {
            width: 100%;
            padding: 15px;
            background: linear-gradient(135deg, #4CAF50, #45a049);
            border: none;
            border-radius: 10px;
            color: #fff;
            font-size: 18px;
            font-weight: bold;
            cursor: pointer;
        }
        
        .send-btn:hover { opacity: 0.9; }
        .send-btn:disabled { opacity: 0.5; cursor: not-allowed; }
        
        .device-list { margin-top: 15px; }
        
        .device {
            display: flex;
            align-items: center;
            padding: 12px;
            background: rgba(0,0,0,0.2);
            border-radius: 8px;
            margin-bottom: 8px;
        }
        
        .device-dot {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            margin-right: 12px;
        }
        
        .device-dot.online { background: #4CAF50; box-shadow: 0 0 8px #4CAF50; }
        .device-dot.offline { background: #666; }
        
        .alert {
            padding: 15px;
            border-radius: 10px;
            margin-bottom: 15px;
            text-align: center;
        }
        
        .alert.success { background: rgba(76,175,80,0.2); border: 1px solid #4CAF50; }
        .alert.error { background: rgba(244,67,54,0.2); border: 1px solid #f44336; }
        
        .url-box {
            background: rgba(0,0,0,0.3);
            padding: 15px;
            border-radius: 10px;
            text-align: center;
            margin-top: 15px;
        }
        
        .url-box a { color: #4CAF50; font-size: 1.1em; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🔒 PrivateSMS Admin</h1>
        <p class="subtitle">Secure Internal Messaging</p>
        
        <div class="stats">
            <div class="stat">
                <h3 id="totalDevices">0</h3>
                <p>Registered</p>
            </div>
            <div class="stat">
                <h3 id="onlineDevices">0</h3>
                <p>Online</p>
            </div>
            <div class="stat">
                <h3 id="messageCount">0</h3>
                <p>Messages Sent</p>
            </div>
        </div>
        
        <div class="card">
            <h2 style="margin-bottom: 15px;">📨 Send Message</h2>
            
            <div id="alert" class="alert" style="display: none;"></div>
            
            <textarea id="message" placeholder="Type your message here..."></textarea>
            
            <div class="priority-btns">
                <button class="priority-btn active" data-priority="normal" onclick="setPriority(this)">📋 Normal</button>
                <button class="priority-btn urgent" data-priority="urgent" onclick="setPriority(this)">⚠️ Urgent</button>
                <button class="priority-btn emergency" data-priority="emergency" onclick="setPriority(this)">🚨 Emergency</button>
            </div>
            
            <button class="send-btn" onclick="sendMessage()">🚀 Send to All Devices</button>
        </div>
        
        <div class="card">
            <h2>📱 Connected Devices</h2>
            <div id="deviceList" class="device-list">
                <p style="color: #666; text-align: center; padding: 20px;">No devices registered yet</p>
            </div>
            
            <div class="url-box">
                <p style="color: #888; margin-bottom: 10px;">📱 Share this URL with mobile devices:</p>
                <a href="http://""" + LOCAL_IP + """:""" + str(PORT) + """/mobile" target="_blank">
                    http://""" + LOCAL_IP + """:""" + str(PORT) + """/mobile
                </a>
            </div>
        </div>
    </div>
    
    <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.6.0/socket.io.min.js"></script>
    <script>
        let priority = 'normal';
        const socket = io();
        
        socket.on('connect', () => {
            socket.emit('admin_join');
        });
        
        socket.on('stats_update', (data) => {
            document.getElementById('totalDevices').textContent = data.total;
            document.getElementById('onlineDevices').textContent = data.online;
            document.getElementById('messageCount').textContent = data.messages;
            updateDeviceList(data.devices);
        });
        
        function updateDeviceList(deviceList) {
            const container = document.getElementById('deviceList');
            if (deviceList.length === 0) {
                container.innerHTML = '<p style="color: #666; text-align: center; padding: 20px;">No devices registered yet</p>';
                return;
            }
            
            container.innerHTML = deviceList.map(d => `
                <div class="device">
                    <div class="device-dot ${d.connected ? 'online' : 'offline'}"></div>
                    <div>
                        <strong>${d.name}</strong>
                        <span style="color: #888; font-size: 0.85em;"> (${d.id})</span>
                    </div>
                </div>
            `).join('');
        }
        
        function setPriority(btn) {
            document.querySelectorAll('.priority-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            priority = btn.dataset.priority;
        }
        
        function showAlert(type, message) {
            const alert = document.getElementById('alert');
            alert.className = 'alert ' + type;
            alert.textContent = message;
            alert.style.display = 'block';
            setTimeout(() => alert.style.display = 'none', 3000);
        }
        
        function sendMessage() {
            const text = document.getElementById('message').value.trim();
            if (!text) {
                showAlert('error', 'Please enter a message');
                return;
            }
            
            socket.emit('send_message', { text, priority });
            document.getElementById('message').value = '';
            showAlert('success', '✅ Message sent!');
        }
        
        // Request stats every 2 seconds
        setInterval(() => socket.emit('get_stats'), 2000);
    </script>
</body>
</html>
"""


# ==================== MOBILE PAGE ====================
MOBILE_HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>📱 PrivateSMS</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            color: #fff;
            padding: 20px;
        }
        .container { max-width: 500px; margin: 0 auto; }
        h1 { text-align: center; margin-bottom: 5px; font-size: 1.8em; }
        .subtitle { text-align: center; color: #888; margin-bottom: 20px; }
        
        .status {
            display: inline-block;
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 0.85em;
            margin: 10px auto;
            display: block;
            width: fit-content;
        }
        .status.connected { background: rgba(76,175,80,0.3); border: 1px solid #4CAF50; color: #4CAF50; }
        .status.disconnected { background: rgba(244,67,54,0.3); border: 1px solid #f44336; color: #f44336; }
        .status.connecting { background: rgba(255,152,0,0.3); border: 1px solid #ff9800; color: #ff9800; }
        
        .card {
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 20px;
        }
        
        input {
            width: 100%;
            padding: 15px;
            background: rgba(0,0,0,0.3);
            border: 1px solid rgba(255,255,255,0.1);
            border-radius: 10px;
            color: #fff;
            font-size: 16px;
            margin-bottom: 12px;
        }
        input:focus { outline: none; border-color: #4CAF50; }
        
        button {
            width: 100%;
            padding: 15px;
            background: linear-gradient(135deg, #4CAF50, #45a049);
            border: none;
            border-radius: 10px;
            color: #fff;
            font-size: 16px;
            font-weight: bold;
            cursor: pointer;
        }
        
        .secondary { background: rgba(255,255,255,0.1); margin-top: 10px; }
        
        .hidden { display: none !important; }
        
        .device-info {
            background: rgba(76,175,80,0.2);
            border: 1px solid #4CAF50;
            border-radius: 10px;
            padding: 15px;
            text-align: center;
            margin-bottom: 20px;
        }
        
        .message-card {
            background: rgba(255,255,255,0.08);
            border-radius: 12px;
            padding: 15px;
            margin-bottom: 12px;
            border-left: 4px solid #4CAF50;
            animation: slideIn 0.3s ease;
        }
        @keyframes slideIn {
            from { opacity: 0; transform: translateY(-10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .message-card.urgent { border-left-color: #ff9800; background: rgba(255,152,0,0.1); }
        .message-card.emergency { border-left-color: #f44336; background: rgba(244,67,54,0.15); }
        
        .message-priority { font-size: 0.8em; text-transform: uppercase; font-weight: bold; margin-bottom: 8px; }
        .message-priority.normal { color: #4CAF50; }
        .message-priority.urgent { color: #ff9800; }
        .message-priority.emergency { color: #f44336; }
        
        .message-text { font-size: 1.1em; line-height: 1.4; margin-bottom: 8px; }
        .message-time { color: #888; font-size: 0.8em; }
        
        .no-messages { text-align: center; padding: 40px; color: #666; }
        
        /* Notification popup */
        .popup {
            display: none;
            position: fixed;
            top: 0; left: 0; right: 0; bottom: 0;
            background: rgba(0,0,0,0.9);
            z-index: 1000;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }
        .popup.active { display: flex; }
        .popup-card {
            background: #1a1a2e;
            border-radius: 20px;
            padding: 30px;
            max-width: 350px;
            width: 100%;
            text-align: center;
            border: 2px solid #4CAF50;
        }
        .popup-card.urgent { border-color: #ff9800; }
        .popup-card.emergency { border-color: #f44336; animation: pulse 0.5s infinite; }
        @keyframes pulse {
            0%, 100% { box-shadow: 0 0 20px rgba(244,67,54,0.5); }
            50% { box-shadow: 0 0 40px rgba(244,67,54,0.8); }
        }
        .popup-icon { font-size: 3em; margin-bottom: 15px; }
        .popup-text { font-size: 1.3em; line-height: 1.4; margin-bottom: 20px; }
        .popup-dismiss {
            background: rgba(255,255,255,0.1);
            border: 1px solid rgba(255,255,255,0.2);
            width: auto;
            padding: 10px 30px;
        }
        
        .error { color: #f44336; text-align: center; margin-bottom: 10px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>📱 PrivateSMS</h1>
        <p class="subtitle">Secure Internal Messaging</p>
        <div id="status" class="status connecting">⏳ Connecting...</div>
        
        <!-- Register Section -->
        <div id="registerSection" class="card">
            <h2 style="margin-bottom: 15px;">📝 Register Device</h2>
            <p id="error" class="error hidden"></p>
            <input type="text" id="deviceName" placeholder="Enter device name (e.g., Anish Phone)">
            <button onclick="register()">✅ Register</button>
            
            <div style="margin-top: 20px; padding-top: 15px; border-top: 1px solid rgba(255,255,255,0.1);">
                <p style="color: #888; font-size: 0.9em; margin-bottom: 10px;">Already have credentials?</p>
                <input type="text" id="existingId" placeholder="Device ID">
                <input type="text" id="existingToken" placeholder="Token">
                <button class="secondary" onclick="connectExisting()">🔗 Connect</button>
            </div>
        </div>
        
        <!-- Messages Section -->
        <div id="messagesSection" class="hidden">
            <div class="device-info">
                <strong id="myName">-</strong>
                <div style="color: #4CAF50; font-size: 0.85em;">ID: <span id="myId">-</span></div>
            </div>
            
            <div class="card">
                <h2 style="margin-bottom: 15px;">📨 Messages</h2>
                <div id="messageList">
                    <div class="no-messages">📭 No messages yet</div>
                </div>
            </div>
        </div>
    </div>
    
    <!-- Popup -->
    <div id="popup" class="popup">
        <div id="popupCard" class="popup-card">
            <div id="popupIcon" class="popup-icon">📨</div>
            <div id="popupText" class="popup-text"></div>
            <button class="popup-dismiss" onclick="closePopup()">✓ OK</button>
        </div>
    </div>
    
    <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.6.0/socket.io.min.js"></script>
    <script>
        let socket = null;
        let creds = null;
        
        // Load saved creds
        const saved = localStorage.getItem('psms_creds');
        if (saved) {
            creds = JSON.parse(saved);
            document.getElementById('existingId').value = creds.id || '';
            document.getElementById('existingToken').value = creds.token || '';
        }
        
        function setStatus(type, text) {
            const el = document.getElementById('status');
            el.className = 'status ' + type;
            el.textContent = text;
        }
        
        function showError(msg) {
            const el = document.getElementById('error');
            el.textContent = msg;
            el.classList.remove('hidden');
            setTimeout(() => el.classList.add('hidden'), 3000);
        }
        
        function connect() {
            setStatus('connecting', '⏳ Connecting...');
            
            socket = io({
                transports: ['polling', 'websocket']
            });
            
            socket.on('connect', () => {
                console.log('Socket connected');
                if (creds && creds.id && creds.token) {
                    socket.emit('device_auth', creds);
                } else {
                    setStatus('disconnected', '🔴 Not registered');
                }
            });
            
            socket.on('auth_ok', (data) => {
                console.log('Auth OK:', data);
                setStatus('connected', '🟢 Connected');
                document.getElementById('registerSection').classList.add('hidden');
                document.getElementById('messagesSection').classList.remove('hidden');
                document.getElementById('myName').textContent = data.name;
                document.getElementById('myId').textContent = creds.id;
            });
            
            socket.on('auth_fail', (data) => {
                console.log('Auth fail:', data);
                setStatus('disconnected', '🔴 Auth failed');
                showError(data.error || 'Authentication failed');
            });
            
            socket.on('message', (data) => {
                console.log('Message:', data);
                addMessage(data);
                showPopup(data);
            });
            
            socket.on('disconnect', () => {
                setStatus('disconnected', '🔴 Disconnected');
            });
        }
        
        async function register() {
            const name = document.getElementById('deviceName').value.trim();
            if (!name) {
                showError('Please enter a name');
                return;
            }
            
            try {
                const res = await fetch('/api/register', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name })
                });
                const data = await res.json();
                
                if (data.success) {
                    creds = { id: data.device_id, token: data.token, name };
                    localStorage.setItem('psms_creds', JSON.stringify(creds));
                    alert('Registered!\\n\\nID: ' + data.device_id + '\\nToken: ' + data.token + '\\n\\nSave these!');
                    socket.emit('device_auth', creds);
                } else {
                    showError(data.error);
                }
            } catch(e) {
                showError('Connection error');
            }
        }
        
        function connectExisting() {
            const id = document.getElementById('existingId').value.trim();
            const token = document.getElementById('existingToken').value.trim();
            if (!id || !token) {
                showError('Enter both ID and Token');
                return;
            }
            creds = { id, token, name: 'Device ' + id };
            localStorage.setItem('psms_creds', JSON.stringify(creds));
            socket.emit('device_auth', creds);
        }
        
        function addMessage(msg) {
            const list = document.getElementById('messageList');
            const noMsg = list.querySelector('.no-messages');
            if (noMsg) noMsg.remove();
            
            const p = msg.priority || 'normal';
            const time = new Date().toLocaleTimeString();
            const icon = p === 'emergency' ? '🚨' : p === 'urgent' ? '⚠️' : '📋';
            
            const div = document.createElement('div');
            div.className = 'message-card ' + p;
            div.innerHTML = `
                <div class="message-priority ${p}">${icon} ${p}</div>
                <div class="message-text">${escapeHtml(msg.text)}</div>
                <div class="message-time">${time}</div>
            `;
            list.insertBefore(div, list.firstChild);
            
            // Sound
            playBeep(p === 'emergency' ? 3 : 1);
        }
        
        function showPopup(msg) {
            const p = msg.priority || 'normal';
            document.getElementById('popupCard').className = 'popup-card ' + p;
            document.getElementById('popupIcon').textContent = p === 'emergency' ? '🚨' : p === 'urgent' ? '⚠️' : '📨';
            document.getElementById('popupText').textContent = msg.text;
            document.getElementById('popup').classList.add('active');
            
            if (navigator.vibrate) {
                navigator.vibrate(p === 'emergency' ? [200,100,200,100,200] : 200);
            }
        }
        
        function closePopup() {
            document.getElementById('popup').classList.remove('active');
        }
        
        function escapeHtml(t) {
            const d = document.createElement('div');
            d.textContent = t;
            return d.innerHTML;
        }
        
        function playBeep(n) {
            try {
                const ctx = new (window.AudioContext || window.webkitAudioContext)();
                for (let i = 0; i < n; i++) {
                    setTimeout(() => {
                        const o = ctx.createOscillator();
                        const g = ctx.createGain();
                        o.connect(g);
                        g.connect(ctx.destination);
                        o.frequency.value = 800;
                        g.gain.value = 0.3;
                        o.start();
                        o.stop(ctx.currentTime + 0.15);
                    }, i * 250);
                }
            } catch(e) {}
        }
        
        // Start
        connect();
    </script>
</body>
</html>
"""


# ==================== ROUTES ====================

@app.route('/')
def admin_page():
    return render_template_string(ADMIN_HTML)


@app.route('/mobile')
def mobile_page():
    return render_template_string(MOBILE_HTML)


@app.route('/api/register', methods=['POST'])
def api_register():
    data = request.json
    name = data.get('name', 'Device')
    
    device_id = str(uuid.uuid4())[:8]
    token = generate_device_token()
    
    devices[device_id] = {
        'name': name,
        'token_hash': hash_token(token),
        'sid': None,
        'connected': False
    }
    
    print(f"📱 Registered: {name} (ID: {device_id})")
    broadcast_stats()
    
    return jsonify({
        'success': True,
        'device_id': device_id,
        'token': token
    })


# ==================== SOCKET HANDLERS ====================

@socketio.on('connect')
def on_connect():
    print(f"🔌 Client connected: {request.sid}")


@socketio.on('admin_join')
def on_admin_join():
    join_room('admins')
    broadcast_stats()


@socketio.on('get_stats')
def on_get_stats():
    broadcast_stats()


@socketio.on('device_auth')
def on_device_auth(data):
    device_id = data.get('id')
    token = data.get('token')
    
    print(f"🔐 Auth attempt: {device_id}")
    
    if not device_id or not token:
        emit('auth_fail', {'error': 'Missing credentials'})
        return
    
    if device_id not in devices:
        emit('auth_fail', {'error': 'Device not found. Please register first.'})
        return
    
    device = devices[device_id]
    
    if hash_token(token) != device['token_hash']:
        emit('auth_fail', {'error': 'Invalid token'})
        return
    
    # Success
    device['sid'] = request.sid
    device['connected'] = True
    
    join_room('devices')
    
    print(f"✅ Authenticated: {device['name']} ({device_id})")
    
    emit('auth_ok', {'name': device['name']})
    broadcast_stats()


@socketio.on('send_message')
def on_send_message(data):
    text = data.get('text', '')
    priority = data.get('priority', 'normal')
    
    if not text:
        return
    
    msg = {
        'id': str(uuid.uuid4())[:8],
        'text': text,
        'priority': priority,
        'timestamp': datetime.now().isoformat()
    }
    messages.append(msg)
    
    # Count online devices
    online = sum(1 for d in devices.values() if d['connected'])
    
    print(f"📨 Sending to {online} devices: {text[:50]}...")
    
    # Send to all connected devices
    socketio.emit('message', msg, room='devices')
    
    broadcast_stats()


@socketio.on('disconnect')
def on_disconnect():
    sid = request.sid
    for device_id, device in devices.items():
        if device['sid'] == sid:
            device['connected'] = False
            device['sid'] = None
            print(f"📴 Disconnected: {device['name']}")
            break
    broadcast_stats()


def broadcast_stats():
    """Send stats to admins."""
    online = sum(1 for d in devices.values() if d['connected'])
    device_list = [
        {'id': did, 'name': d['name'], 'connected': d['connected']}
        for did, d in devices.items()
    ]
    
    socketio.emit('stats_update', {
        'total': len(devices),
        'online': online,
        'messages': len(messages),
        'devices': device_list
    }, room='admins')


# ==================== MAIN ====================

if __name__ == '__main__':
    print(f"""
╔══════════════════════════════════════════════════════════════╗
║             🔒 PrivateSMS - All in One 🔒                     ║
╚══════════════════════════════════════════════════════════════╝

🖥️  Admin Panel:   http://{LOCAL_IP}:{PORT}
📱  Mobile Client: http://{LOCAL_IP}:{PORT}/mobile

Open the mobile URL on your phone to receive messages!
============================================================
""")
    
    socketio.run(app, host='0.0.0.0', port=PORT, debug=False, allow_unsafe_werkzeug=True)
