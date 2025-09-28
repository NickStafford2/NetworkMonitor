# Network Monitor

`network-monitor` is a simple Python utility to watch your network connection.  
It periodically pings your router, an upstream NAT server, and Google.

- ✅ Logs success checks every cycle (one line per interval).
- ⚠️ On failure, logs detailed info, retries immediately, and runs a traceroute.
- 📄 Creates a timestamped log file in `../logs/` for each run.

---

## Requirements

- Python 3.10+
- Linux or macOS with `ping` and `traceroute` installed  
  (Debian/Ubuntu: `sudo apt install inetutils-ping traceroute`)

---

## Installation

Clone this repository and install in editable mode:

```bash
git clone https://github.com/NickStafford2/network_monitor.git
cd network_monitor
pip install -e .
```
