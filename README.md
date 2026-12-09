# SitStand - BLE Standing Desk Controller

Control your UPLIFT or Jiecang-based standing desk via Bluetooth Low Energy (BLE).

![Web Interface Screenshot](screenshot.png)

## Features

- **Command Line Control** - Simple `sit` and `stand` commands
- **Web Interface** - Full dashboard with 3D desk visualization
- **Activity Tracking** - Logs sit/stand transitions with daily/hourly statistics
- **Multiple Desk Variants** - Supports various Jiecang BLE hardware revisions (0xFF00, 0xFE60, 0x00FF, 0xFF12)
- **Auto-discovery** - Automatically finds and caches your desk's BLE address

## Requirements

- Python 3.8+
- macOS, Linux, or Windows with BLE support
- UPLIFT desk with Bluetooth adapter (or compatible Jiecang desk)

## Installation

```bash
# Clone the repository
git clone https://github.com/aklowther/sitstand.git
cd sitstand

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Quick Commands

```bash
# Move desk to sitting position (preset 1)
./sit

# Move desk to standing position (preset 2)
./stand
```

### Command Line Interface

```bash
# Available commands: sit, stand, up, down, stop
python desk_control.py sit
python desk_control.py stand
python desk_control.py up
python desk_control.py down
python desk_control.py stop
```

### Web Interface

Start the web server for a full dashboard experience:

```bash
python desk_server.py
```

Then open http://localhost:8080 in your browser.

The web interface includes:
- Real-time height display
- Sit/Stand/Up/Down/Stop controls
- 3D desk visualization that tracks actual height
- Daily and hourly activity charts
- Recent activity log

### Standalone Web App (No Server)

Open `index.html` directly in Chrome, Edge, or Opera for a Web Bluetooth version that connects directly from your browser without needing the Python server.

> Note: Web Bluetooth requires a compatible browser (Chrome, Edge, Opera) and HTTPS or localhost.

## Raspberry Pi Deployment (API for agents)

Run `desk_server.py` on a Raspberry Pi within Bluetooth range of the desk, and expose it to agents through LiteLLM.

### Configuration

| Variable | Default | Purpose |
|---|---|---|
| `DESK_HOST` | `127.0.0.1` | Address to listen on (`0.0.0.0` for LAN) |
| `DESK_PORT` | `8080` | Port |
| `DESK_API_TOKEN` | unset | Bearer token required on `/api/*`. Unset = no auth (local use only) |
| `DESK_ID` | `99B319` | Last 6 hex digits of the desk's BLE MAC, used for discovery |

`/` (dashboard) and `/openapi.yaml` are always open; the dashboard prompts for the token and stores it in the browser.

### Install

```bash
sudo apt install -y python3-venv bluez git
sudo useradd --system --home /var/lib/sitstand --create-home --groups bluetooth sitstand
sudo git clone https://github.com/aklowther/sitstand.git /opt/sitstand
sudo python3 -m venv /opt/sitstand/.venv
sudo /opt/sitstand/.venv/bin/pip install -r /opt/sitstand/requirements.txt

sudo mkdir -p /etc/sitstand
sudo cp /opt/sitstand/deploy/sitstand.env.example /etc/sitstand/sitstand.env
sudo sed -i "s/^DESK_API_TOKEN=.*/DESK_API_TOKEN=$(openssl rand -hex 32)/" /etc/sitstand/sitstand.env
sudo chmod 600 /etc/sitstand/sitstand.env

sudo cp /opt/sitstand/deploy/sitstand.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now sitstand
journalctl -u sitstand -f
```

To update: `cd /opt/sitstand && sudo git pull && sudo systemctl restart sitstand`.

### Verify

```bash
TOKEN=$(sudo grep DESK_API_TOKEN /etc/sitstand/sitstand.env | cut -d= -f2)
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/status
curl -H "Authorization: Bearer $TOKEN" -X POST -d '{"command":"stand"}' http://localhost:8080/api/command
```

### API

| Method | Path | Notes |
|---|---|---|
| GET | `/api/status` | `{connected, height_mm, height_in, variant}` |
| POST | `/api/command` | `{"command": "sit\|stand\|up\|down\|stop\|mem3\|mem4"}`, auto-connects |
| GET | `/api/activity` | Sit/stand history |
| POST | `/api/connect`, `/api/disconnect` | Manage the BLE connection |

Errors: `400` bad/unknown command, `401` bad token, `503` desk unreachable, `500` desk rejected the command.

### LiteLLM (MCP)

The service publishes an OpenAPI spec at `/openapi.yaml`. LiteLLM can turn it into MCP tools (`get_desk_status`, `send_desk_command`, `get_desk_activity`), so agents reach the desk through the gateway. For example:

```yaml
mcp_servers:
  sitstand:
    url: https://sitstand.internal.lowther.me
    spec_path: https://sitstand.internal.lowther.me/openapi.yaml
    auth_type: bearer_token
    auth_value: os.environ/SITSTAND_API_TOKEN
```

This was checked against LiteLLM 1.113.0. LiteLLM blocks requests to LAN hosts by default, so add the host to `general_settings.user_url_allowed_hosts`. LiteLLM fetches the spec only when it loads its config, so if the Pi is down at that moment, restart LiteLLM once the Pi is back. If you proxy through nginx, set `proxy_read_timeout` to at least 60s, because a cold Bluetooth connect can take about 25s.

## How It Works

The desk communicates over BLE using the Jiecang protocol:

1. **Discovery** - Scans for BLE devices advertising known service UUIDs or matching the desk name pattern
2. **Connection** - Connects and detects which hardware variant based on available services
3. **Wake Sequence** - Sends wake packets to ensure the desk controller is responsive
4. **Commands** - Sends command packets with proper framing and checksum

### Protocol Details

Command packet format:
```
[0xF1, 0xF1] [opcode] [length] [payload...] [checksum] [0x7E]
```

Checksum = (opcode + length + sum(payload)) mod 256

## Configuration

The controller caches configuration in your home directory:

- `~/.desk_address` - Cached BLE MAC address
- `~/.desk_config` - Detected desk variant
- `~/.desk_log` - Activity log (CSV format)

To re-scan for your desk, delete `~/.desk_address`.

## Troubleshooting

**Desk not found:**
- Press a button on your desk's physical controller to wake it up
- Make sure Bluetooth is enabled
- Delete `~/.desk_address` to force a fresh scan

**Connection errors:**
- The desk may be connected to another device (phone app, etc.)
- Try power cycling the desk
- Check that your BLE adapter is working

**Commands not working:**
- Some desk variants need multiple command sends (handled automatically)
- The wake sequence is required before commands

## Credits

Protocol information adapted from [librick/uplift-ble](https://github.com/librick/uplift-ble).

## License

MIT
