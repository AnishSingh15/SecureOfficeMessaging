# 🔒 PrivateSMS

A secure internal messaging system for controlled office environments. Send encrypted messages to all registered devices within a local network.

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-2.3+-green.svg)](https://flask.palletsprojects.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## ✨ Features

- 🔐 **AES-256-GCM Encryption** - Military-grade encryption for all messages
- 📡 **Real-time Delivery** - Instant message delivery via WebSockets
- 🏢 **Local Network Only** - Messages never leave your network
- 📱 **Mobile Friendly** - Web-based client works on any device with a browser
- 🎨 **Priority Levels** - Normal, Urgent, and Emergency message types
- 🔔 **Sound & Vibration Alerts** - Get notified instantly
- 👥 **Multi-device Support** - Broadcast to unlimited devices

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    LOCAL OFFICE NETWORK                          │
│                                                                  │
│    ┌──────────────┐                                              │
│    │ ADMIN PANEL  │ ──────────────┐                              │
│    │ (Browser)    │               │                              │
│    └──────────────┘               ▼                              │
│                            ┌──────────────┐                      │
│                            │   SERVER     │                      │
│                            │  (app.py)    │                      │
│                            │              │                      │
│                            │ • Encrypts   │                      │
│                            │ • Routes     │                      │
│                            │ • Broadcasts │                      │
│                            └──────┬───────┘                      │
│                                   │                              │
│              ┌────────────────────┼────────────────────┐         │
│              ▼                    ▼                    ▼         │
│       ┌──────────┐         ┌──────────┐         ┌──────────┐    │
│       │ Device 1 │         │ Device 2 │         │ Device 3 │    │
│       │ (Phone)  │         │ (Tablet) │         │ (Laptop) │    │
│       └──────────┘         └──────────┘         └──────────┘    │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/privateSMS.git
cd privateSMS

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Running

```bash
# Activate virtual environment (if not already)
source venv/bin/activate

# Start the server
python app.py
```

The server will display:
```
🖥️  Admin Panel:   http://YOUR_IP:5050
📱  Mobile Client: http://YOUR_IP:5050/mobile
```

## 📖 Usage

### For Admins

1. Open `http://YOUR_IP:5050` in a browser
2. Type your message
3. Select priority (Normal / Urgent / Emergency)
4. Click **Send to All Devices**

### For Users (Mobile Devices)

1. Connect to the same WiFi network as the server
2. Open `http://YOUR_IP:5050/mobile` in browser
3. Register with a device name
4. Save your Device ID and Token
5. Keep the page open to receive messages

## 🔒 Security Features

| Feature | Description |
|---------|-------------|
| **AES-256-GCM** | Industry-standard authenticated encryption |
| **Random Nonce** | Each message encrypted uniquely |
| **Token Auth** | Devices must authenticate to receive messages |
| **Local Only** | No data leaves your network |
| **In-Memory** | No persistent storage - restart clears all data |
| **Hashed Tokens** | Tokens stored as SHA-256 hashes |

## 📁 Project Structure

```
privateSMS/
├── app.py              # Main server application
├── crypto_utils.py     # Encryption utilities
├── requirements.txt    # Python dependencies
├── README.md           # This file
├── LEARN_PYTHON.md     # Python tutorial using this codebase
└── .gitignore          # Git ignore rules
```

## ⚙️ Configuration

Environment variables (optional):

| Variable | Default | Description |
|----------|---------|-------------|
| `PRIVATE_SMS_PORT` | `5050` | Server port |
| `PRIVATE_SMS_KEY` | (generated) | Encryption key |

## 🛠️ API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Admin panel |
| `/mobile` | GET | Mobile client |
| `/api/register` | POST | Register new device |

## 📱 Device Options

For environments with keypad phones (no browser):

1. **Cheap Android Tablets** (~$30) - Best option
2. **Raspberry Pi + Display** - DIY solution
3. **Old Smartphones** - Use WiFi only, no SIM needed

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Flask](https://flask.palletsprojects.com/) - Web framework
- [Socket.IO](https://socket.io/) - Real-time communication
- [Cryptography](https://cryptography.io/) - Encryption library

---

Made with ❤️ for secure internal communications
