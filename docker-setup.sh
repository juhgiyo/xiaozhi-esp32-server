#!/usr/bin/env bash
# Sets up and starts all modules with Docker, on macOS and Linux.
# Run it again to update the installation after you change or pull the code. Your data and settings stay.
#
# Usage: ./docker-setup.sh
#
# Optional settings, for example: HOST_IP=192.168.1.20 XIAOZHI_PORT=8010 ./docker-setup.sh
#   HOST_IP            LAN address that the devices use to reach this computer (default: detected)
#   XIAOZHI_PORT       port for the devices (default 8000)
#   XIAOZHI_WEB_PORT   port for the console and the OTA address (default 8002)
#   XIAOZHI_HTTP_PORT  port for the image analysis (default 8003)
#   TZ                 time zone, such as America/Los_Angeles (default: that of this computer)
# The ports and the time zone are saved in main/xiaozhi-server/.env for the next runs.

set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/main/xiaozhi-server"

MODEL=models/SenseVoiceSmall/model.pt
MODEL_URL=https://huggingface.co/FunAudioLLM/SenseVoiceSmall/resolve/main/model.pt
MODEL_SHA256=833ca2dcfdf8ec91bd4f31cfac36d6124e0c459074d5e909aec9cabe6204a3ea
CONFIG=data/.config.yaml
SERVER=xiaozhi-esp32-server
WEB=xiaozhi-esp32-server-web
DB=xiaozhi-esp32-server-db
REDIS=xiaozhi-esp32-server-redis

step() { printf '\n==> %s\n' "$*"; }
fail() { printf '\nError: %s\n' "$*" >&2; exit 1; }
compose() { docker compose -f docker-compose_all.yml "$@"; }

# Print the value of a setting: from the environment, else from .env, else the default
setting() {
    local value="${!1:-}"
    if [ -z "$value" ] && [ -f .env ]; then
        value=$(sed -n "s/^$1=//p" .env | tail -n 1)
    fi
    printf '%s' "${value:-$2}"
}

# Save a setting to .env and keep the other lines
save_setting() {
    touch .env
    { grep -v "^$1=" .env || true; echo "$1=$2"; } > .env.new
    mv .env.new .env
}

detect_time_zone() {
    local zone
    zone=$(readlink /etc/localtime 2>/dev/null | sed -n 's|.*/zoneinfo[^/]*/||p') || true
    if [ -z "$zone" ] && [ -f /etc/timezone ]; then
        zone=$(head -n 1 /etc/timezone)
    fi
    printf '%s' "${zone:-UTC}"
}

detect_ip() {
    local ip="" interface
    if [ "$(uname)" = Darwin ]; then
        interface=$(route -n get default 2>/dev/null | awk '/interface:/ {print $2}') || true
        for interface in $interface en0 en1; do
            ip=$(ipconfig getifaddr "$interface" 2>/dev/null) && break
        done
    else
        # Only looks up the route. It sends nothing to this address
        ip=$(ip -4 route get 1.1.1.1 2>/dev/null | sed -n 's/.* src \([0-9.]*\).*/\1/p') || true
    fi
    printf '%s' "$ip"
}

file_sha256() {
    if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d ' ' -f 1
}

# Fail if another program uses the port. The ports of a running installation are fine
check_port() {
    local container="$1" name="$2" port="$3" inside="$4"
    if docker port "$container" "$inside" 2>/dev/null | grep -q ":$port\$"; then
        return
    fi
    if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
        fail "Another program already uses port $port. Stop that program, or choose another port, for example: $name=$((port + 10)) ./docker-setup.sh"
    fi
}

sql() {
    compose exec -T -e MYSQL_PWD=123456 "$DB" mysql -uroot -N -B xiaozhi_esp32_server -e "$1"
}

param() { sql "SELECT IFNULL(param_value, '') FROM sys_params WHERE param_code = '$1'"; }

# Store an address in the console settings, unless there is already another one
set_address() {
    local code="$1" value="$2" current
    current=$(param "$code")
    if [ "$current" = "$value" ]; then
        return
    fi
    if [ -z "$HOST_IP_GIVEN" ]; then
        case "$current" in
            # The last one is the example value of a new installation
            "" | null | http://xiaozhi.server.com) ;;
            *)
                ADDRESS_NOTE="${ADDRESS_NOTE}  $code is $current, but the address of this computer is now $value"$'\n'
                return
                ;;
        esac
    fi
    sql "UPDATE sys_params SET param_value = '$value' WHERE param_code = '$code'"
    PARAMS_CHANGED=1
}

step "Checking Docker"
command -v docker >/dev/null || fail "Docker is not installed. Get it from https://docs.docker.com/get-started/get-docker/"
docker info >/dev/null 2>&1 || fail "Docker is not running, or you may not use it. Start Docker Desktop, or on Linux run this script with sudo."
docker compose version >/dev/null 2>&1 || fail "Docker Compose is missing. See https://docs.docker.com/compose/install/"

HOST_IP_GIVEN="${HOST_IP:-}"
HOST_IP="${HOST_IP:-$(detect_ip)}"
[ -n "$HOST_IP" ] || fail "Could not find the LAN address of this computer. Give it like this: HOST_IP=192.168.1.20 ./docker-setup.sh"
[[ "$HOST_IP" =~ ^[A-Za-z0-9.-]+$ ]] || fail "HOST_IP must be an IP address or a host name: $HOST_IP"

XIAOZHI_PORT=$(setting XIAOZHI_PORT 8000)
XIAOZHI_WEB_PORT=$(setting XIAOZHI_WEB_PORT 8002)
XIAOZHI_HTTP_PORT=$(setting XIAOZHI_HTTP_PORT 8003)
TZ=$(setting TZ "$(detect_time_zone)")
export XIAOZHI_PORT XIAOZHI_WEB_PORT XIAOZHI_HTTP_PORT TZ

for port in "$XIAOZHI_PORT" "$XIAOZHI_WEB_PORT" "$XIAOZHI_HTTP_PORT"; do
    [[ "$port" =~ ^[1-9][0-9]*$ ]] || fail "Not a port number: $port"
done
check_port "$SERVER" XIAOZHI_PORT "$XIAOZHI_PORT" 8000
check_port "$WEB" XIAOZHI_WEB_PORT "$XIAOZHI_WEB_PORT" 8002
check_port "$SERVER" XIAOZHI_HTTP_PORT "$XIAOZHI_HTTP_PORT" 8003

if [ -f "$CONFIG" ] && ! grep -q '^manager-api:' "$CONFIG"; then
    fail "main/xiaozhi-server/$CONFIG is from an installation without the console. Move it to another folder, then run this script again."
fi

for name in XIAOZHI_PORT XIAOZHI_WEB_PORT XIAOZHI_HTTP_PORT TZ; do
    save_setting "$name" "${!name}"
done
echo "Address of this computer: $HOST_IP, time zone: $TZ"

if [ ! -f "$MODEL" ]; then
    step "Downloading the speech recognition model (about 940 MB)"
    if [ ! -f "$MODEL.part" ] || [ "$(file_sha256 "$MODEL.part")" != "$MODEL_SHA256" ]; then
        # Continues an interrupted download
        curl -fL --retry 3 -C - --progress-bar -o "$MODEL.part" "$MODEL_URL" ||
            fail "The download failed. Run the script again to continue it. If it fails again, delete main/xiaozhi-server/$MODEL.part first."
    fi
    if [ "$(file_sha256 "$MODEL.part")" != "$MODEL_SHA256" ]; then
        rm -f "$MODEL.part"
        fail "The downloaded model file is damaged. Run the script again."
    fi
    mv "$MODEL.part" "$MODEL"
fi

step "Building the images (the first time takes several minutes)"
compose build

step "Starting the database and the console"
compose up -d --wait --wait-timeout 600 "$DB" "$REDIS" "$WEB" ||
    fail "The console did not start. See the log with: docker logs $WEB"

step "Connecting the server to the console"
SECRET=$(param server.secret)
[[ "$SECRET" =~ ^[A-Za-z0-9-]{8,}$ ]] || fail "The console has no valid server.secret. See Params Management in the console."

PARAMS_CHANGED=""
ADDRESS_NOTE=""
set_address server.websocket "ws://$HOST_IP:$XIAOZHI_PORT/xiaozhi/v1/"
set_address server.ota "http://$HOST_IP:$XIAOZHI_WEB_PORT/xiaozhi/ota/"
# A new device shows this address together with its activation code
set_address server.fronted_url "http://$HOST_IP:$XIAOZHI_WEB_PORT"
if [ -n "$PARAMS_CHANGED" ]; then
    # The console keeps these settings in Redis
    compose exec -T "$REDIS" redis-cli DEL sys:params server:config >/dev/null
fi

mkdir -p data
VISION="http://$HOST_IP:$XIAOZHI_HTTP_PORT/mcp/vision/explain"
edits=(-e "/^manager-api:/,\$ s|^  secret:.*|  secret: $SECRET|")
if [ ! -f "$CONFIG" ]; then
    source_file=config_from_api.yaml
    edits+=(-e "/^manager-api:/,\$ s|^  url:.*|  url: http://$WEB:8002/xiaozhi|")
    edits+=(-e "s|^  vision_explain:.*|  vision_explain: $VISION|")
else
    source_file=$CONFIG
    if [ -n "$HOST_IP_GIVEN" ]; then
        edits+=(-e "s|^  vision_explain:.*|  vision_explain: $VISION|")
    fi
fi
# The file contains the secret, so only you may read it
(umask 077 && sed "${edits[@]}" "$source_file" > "$CONFIG.new")
mv "$CONFIG.new" "$CONFIG"

step "Starting the server"
compose up -d --force-recreate --no-deps "$SERVER"
for ((i = 0; ; i++)); do
    if curl -fs -m 3 -o /dev/null "http://127.0.0.1:$XIAOZHI_PORT/"; then
        break
    fi
    [ "$i" -lt 60 ] || fail "The server did not start. See the log with: docker logs $SERVER"
    sleep 3
done

cat <<EOF

Everything is running.

Console:            http://localhost:$XIAOZHI_WEB_PORT
OTA address:        $(param server.ota)
WebSocket address:  $(param server.websocket)

On the first start:
  1. Open the console and register. The first account becomes the administrator.
  2. Under Models, enter your OpenAI API key for "OpenAI" (Large Language Model)
     and for "OpenAI vision" (Visual Language Model).
  3. Enter the OTA address in the settings of your device.

Stop everything:    docker compose -f main/xiaozhi-server/docker-compose_all.yml down
EOF

if [ -n "$ADDRESS_NOTE" ]; then
    printf '\nNote: the console has other addresses than this computer:\n%s' "$ADDRESS_NOTE"
    printf 'If your devices cannot connect, run: HOST_IP=%s ./docker-setup.sh\n' "$HOST_IP"
fi
