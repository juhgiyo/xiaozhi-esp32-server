#!/usr/bin/env bash
# Builds the device firmware with the address of your own server, and installs it over USB.
# See docs/firmware-build.md
#
# Usage:
#   ./firmware/firmware.sh build http://192.168.1.20:8002/xiaozhi/ota/
#   ./firmware/firmware.sh install [port]
#
# Optional settings for the build (default: Waveshare ESP32-S3-CAM with the 1.83-inch screen):
#   BOARD              board, as listed by scripts/build.py --list-boards
#   VARIANT            variant of the board, such as its screen
#   WAKE_WORD          wake word model, as listed by scripts/build.py --list-wake-words
#   WAKE_WORD_NAME     the wake word as shown on the screen
#   SPEECH_VERSION     version of the speech library esp-sr (default 3.0.0). The firmware comes with 2.4.7,
#                      which does not have the wake word "Hey, Buddy"
#   DEVICE_LANGUAGE    language of the device itself (default en-US)
#   CAMERA_UPSIDE_DOWN 1 (default) if the camera hangs upside down, as in the bear case. Otherwise 0
#   MAX_VOLUME         the loudest the device can get, 1 to 100 (default 60). The device still shows and
#                      accepts 0 to 100, where 100 means this limit
#   IDF_PATH           folder of ESP-IDF (default ~/esp/esp-idf)

set -euo pipefail

REPO=https://github.com/78/xiaozhi-esp32.git
VERSION=v2.6.1
COMMIT=275a70764fb24fb7c9bd0e2aee5112d51a313902
DEFAULT_OTA=https://api.tenclass.net/xiaozhi/ota/

BOARD="${BOARD:-waveshare/esp32-s3-cam}"
VARIANT="${VARIANT:-esp32-s3-cam-1.83}"
WAKE_WORD="${WAKE_WORD:-wn10_en_heybuddy}"
WAKE_WORD_NAME="${WAKE_WORD_NAME:-Hey, Buddy}"
SPEECH_VERSION="${SPEECH_VERSION:-3.0.0}"
DEVICE_LANGUAGE="${DEVICE_LANGUAGE:-en-US}"
CAMERA_UPSIDE_DOWN="${CAMERA_UPSIDE_DOWN:-1}"
MAX_VOLUME="${MAX_VOLUME:-60}"
IDF_PATH="${IDF_PATH:-$HOME/esp/esp-idf}"

cd "$(dirname "${BASH_SOURCE[0]}")"
SOURCE=.build/xiaozhi-esp32
IMAGE=$SOURCE/build/merged-binary.bin

step() { printf '\n==> %s\n' "$*"; }
fail() { printf '\nError: %s\n' "$*" >&2; exit 1; }

load_idf() {
    [ -f "$IDF_PATH/export.sh" ] || fail "ESP-IDF is not in $IDF_PATH. See docs/firmware-build.md"
    export IDF_PATH
    # shellcheck disable=SC1091
    . "$IDF_PATH/export.sh" >/dev/null || fail "ESP-IDF could not be loaded. Run $IDF_PATH/install.sh esp32s3"
}

# Scales the volume where it goes to the audio chip, so the voice command, the saved setting, and the
# volume at startup all stay below the limit
limit_volume() {
    local codecs=main/audio/codecs header=main/audio/audio_codec.h
    [ "$MAX_VOLUME" -eq 100 ] && return
    if grep -rqE 'esp_codec_dev_set_out_vol|SetOutputVolume\(int' "main/boards/$BOARD"; then
        fail "This board has its own audio code, which MAX_VOLUME does not limit. To build without a limit, set MAX_VOLUME=100"
    fi
    sed -E -i.bak "s|^( *)inline int output_volume\(\) const .*|&\\
\\1static int LimitVolume(int volume) {\\
\\1    volume = volume < 0 ? 0 : (volume > 100 ? 100 : volume);\\
\\1    return (volume * $MAX_VOLUME + 99) / 100;\\
\\1}|" "$header"
    sed -E -i.bak \
        -e 's/(esp_codec_dev_set_out_vol\([a-z_]+, )(volume|output_volume_)\)/\1LimitVolume(\2))/' \
        -e 's/double\(output_volume_\)/double(LimitVolume(output_volume_))/' "$codecs"/*.cc
    rm -f "$header.bak" "$codecs"/*.bak
    grep -q 'static int LimitVolume' "$header" && grep -q 'LimitVolume' "$codecs/no_audio_codec.cc" \
        && ! grep -h 'esp_codec_dev_set_out_vol(' "$codecs"/*.cc | grep -qv LimitVolume \
        || fail "The volume limit could not be added to the source"
}

# The build options that turn the camera picture by 180 degrees from the normal direction of the board
camera_options() {
    python - "main/boards/$BOARD/config.json" "$VARIANT" <<'PYTHON'
import json, sys
builds = json.load(open(sys.argv[1]))["builds"]
options = next((b.get("build_options", {}) for b in builds if b["name"] == sys.argv[2]), {})
print(json.dumps({k: not options.get(k, False) for k in ("camera_hmirror", "camera_vflip")}))
PYTHON
}

build() {
    local ota="${1:-}"
    [ -n "$ota" ] || fail "Give the OTA address of your server, such as http://192.168.1.20:8002/xiaozhi/ota/"
    [[ "$ota" =~ ^https?://[A-Za-z0-9.-]+(:[0-9]+)?/[A-Za-z0-9._/-]*$ ]] || fail "This is not a valid address: $ota"
    [[ "$MAX_VOLUME" =~ ^[0-9]{1,3}$ ]] && MAX_VOLUME=$((10#$MAX_VOLUME)) && [ "$MAX_VOLUME" -ge 1 ] && [ "$MAX_VOLUME" -le 100 ] \
        || fail "MAX_VOLUME must be 1 to 100"
    [[ "$CAMERA_UPSIDE_DOWN" =~ ^[01]$ ]] || fail "CAMERA_UPSIDE_DOWN must be 0 or 1"
    curl -fs -m 5 "$ota" >/dev/null || echo "Warning: $ota does not answer now. The device needs it when it starts."
    load_idf

    step "Getting the firmware source $VERSION"
    if [ ! -d "$SOURCE/.git" ]; then
        git clone -q -c advice.detachedHead=false --depth 1 --branch "$VERSION" "$REPO" "$SOURCE"
    fi
    [ "$(git -C "$SOURCE" rev-parse HEAD)" = "$COMMIT" ] || fail "$SOURCE is not $VERSION. Delete it and try again"

    cd "$SOURCE"
    git checkout -q -- main
    grep -q "default \"$DEFAULT_OTA\"" main/Kconfig.projbuild || fail "The default OTA address was not found in the source"
    sed "s|default \"$DEFAULT_OTA\"|default \"$ota\"|" main/Kconfig.projbuild > main/Kconfig.new
    mv main/Kconfig.new main/Kconfig.projbuild
    [[ "$SPEECH_VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail "This is not a version: $SPEECH_VERSION"
    grep -q "espressif/esp-sr: ==" main/idf_component.yml || fail "The speech library was not found in the source"
    sed "s|espressif/esp-sr: ==.*|espressif/esp-sr: ==$SPEECH_VERSION|" main/idf_component.yml > main/idf_component.new
    mv main/idf_component.new main/idf_component.yml

    limit_volume
    local camera='{}'
    [ "$CAMERA_UPSIDE_DOWN" = 0 ] || camera=$(camera_options)

    step "Building $VARIANT (maximum volume $MAX_VOLUME, camera $([ "$CAMERA_UPSIDE_DOWN" = 1 ] && echo "upside down" || echo upright))"
    rm -f build/merged-binary.bin
    python scripts/build.py "$BOARD" --name "$VARIANT" --language "$DEVICE_LANGUAGE" \
        --wake-word "$WAKE_WORD" --wake-word-display-name "$WAKE_WORD_NAME" \
        --build-options-json "$camera"
    cd - >/dev/null

    step "Checking the firmware"
    [ -f "$IMAGE" ] || fail "The build did not create $IMAGE"
    grep -aqF "$ota" "$IMAGE" || fail "The firmware does not contain the address $ota"
    if grep -aqF "api.tenclass.net" "$IMAGE"; then
        fail "The firmware still contains api.tenclass.net"
    fi
    printf '\nThe firmware is ready: firmware/%s\nConnect the board and run: ./firmware/firmware.sh install\n' "$IMAGE"
}

install() {
    [ -f "$IMAGE" ] || fail "Build the firmware first"
    load_idf
    step "Installing the firmware. This replaces everything on the board"
    python -m esptool --chip esp32s3 ${1:+--port "$1"} write-flash 0x0 "$IMAGE"
}

case "${1:-}" in
    build) build "${2:-}" ;;
    install) install "${2:-}" ;;
    *) fail "Usage: ./firmware/firmware.sh build <OTA address> | install [port]" ;;
esac
