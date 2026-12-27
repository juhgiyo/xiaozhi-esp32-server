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

build() {
    local ota="${1:-}"
    [ -n "$ota" ] || fail "Give the OTA address of your server, such as http://192.168.1.20:8002/xiaozhi/ota/"
    [[ "$ota" =~ ^https?://[A-Za-z0-9.-]+(:[0-9]+)?/[A-Za-z0-9._/-]*$ ]] || fail "This is not a valid address: $ota"
    curl -fs -m 5 "$ota" >/dev/null || echo "Warning: $ota does not answer now. The device needs it when it starts."
    load_idf

    step "Getting the firmware source $VERSION"
    if [ ! -d "$SOURCE/.git" ]; then
        git clone -q -c advice.detachedHead=false --depth 1 --branch "$VERSION" "$REPO" "$SOURCE"
    fi
    [ "$(git -C "$SOURCE" rev-parse HEAD)" = "$COMMIT" ] || fail "$SOURCE is not $VERSION. Delete it and try again"

    cd "$SOURCE"
    git checkout -q -- main/Kconfig.projbuild main/idf_component.yml
    grep -q "default \"$DEFAULT_OTA\"" main/Kconfig.projbuild || fail "The default OTA address was not found in the source"
    sed "s|default \"$DEFAULT_OTA\"|default \"$ota\"|" main/Kconfig.projbuild > main/Kconfig.new
    mv main/Kconfig.new main/Kconfig.projbuild
    [[ "$SPEECH_VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail "This is not a version: $SPEECH_VERSION"
    grep -q "espressif/esp-sr: ==" main/idf_component.yml || fail "The speech library was not found in the source"
    sed "s|espressif/esp-sr: ==.*|espressif/esp-sr: ==$SPEECH_VERSION|" main/idf_component.yml > main/idf_component.new
    mv main/idf_component.new main/idf_component.yml

    step "Building $VARIANT"
    rm -f build/merged-binary.bin
    python scripts/build.py "$BOARD" --name "$VARIANT" --language "$DEVICE_LANGUAGE" \
        --wake-word "$WAKE_WORD" --wake-word-display-name "$WAKE_WORD_NAME"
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
