# Default interval between checks (seconds)
INTERVAL_SECONDS: int = 5

# Targets to ping
TARGETS: dict[str, str] = {
    "router": "192.168.50.1",
    "nat_upstream": "1.1.1.1",  # Cloudflare DNS as upstream
    "google": "google.com",  # external check
}
