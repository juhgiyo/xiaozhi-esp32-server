# Building the ESP32 Firmware

This guide builds the [xiaozhi-esp32](https://github.com/78/xiaozhi-esp32) firmware with the address of your own server. The ready-made firmware contacts `api.tenclass.net`, a server of the Chinese company behind the original Xiaozhi, until you change its address. Firmware that you build with this guide never does.

It works on macOS and Linux. The default board is the Waveshare ESP32-S3-CAM with the 1.83-inch touch screen. For others, see [Other boards and wake words](#other-boards-and-wake-words).

## Step 1: Find your OTA address

The device asks this address where your server is.

- **All modules** (`docker-setup.sh`): open `Params Management` in the console and copy `server.ota`, for example `http://192.168.1.20:8002/xiaozhi/ota/`.
- **Server only**: `http://192.168.1.20:8003/xiaozhi/ota/`, with the address of your computer.

Open it in a browser. It should show `OTA endpoint is running normally`.

The address is built into the firmware, so reserve the IP address of your computer in the settings of your router. If the address changes later, either build and install the firmware again, or change it in the Wi-Fi setup of the device ([guide](./firmware-setting.md)).

## Step 2: Install ESP-IDF

ESP-IDF is Espressif's set of build tools. You need version 6.0.1 or later. This installs the recommended version, which takes several GB:

```
mkdir -p ~/esp && cd ~/esp
git clone --depth 1 --shallow-submodules --recursive -b release/v6.1 https://github.com/espressif/esp-idf.git
cd esp-idf
./install.sh esp32s3
python3 tools/idf_tools.py install cmake ninja
```

On Linux, first install the [packages that ESP-IDF needs](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/get-started/linux-macos-setup.html).

## Step 3: Build the firmware

In the folder of this repository, with your own address:

```
./firmware/firmware.sh build http://192.168.1.20:8002/xiaozhi/ota/
```

The first build downloads the source code and libraries. At the end, the script checks that the firmware contains your address and not `api.tenclass.net`.

The wake word is "Hey, Buddy". It needs a newer version of the speech library than the one that the firmware comes with, so the script replaces it. You can choose [another one](#other-boards-and-wake-words).

## Step 4: Install it on the board

1. Connect the board to your computer with a USB cable that carries data. Some cables only charge.
2. Run:

   ```
   ./firmware/firmware.sh install
   ```

This replaces everything on the board, including its Wi-Fi settings. If the board is not found, hold `BOOT`, briefly press `RESET`, release `BOOT`, and try again. With several serial devices, add the port, such as `/dev/cu.usbmodem101`.

## Step 5: Connect the device

1. Restart the board. It opens a Wi-Fi network whose name starts with `Xiaozhi`.
2. Join that network with your phone, choose your home Wi-Fi (2.4 GHz), and enter its password.
3. The device shows and says a 6-digit code. Add it to your agent in the console.
4. Say "Hey, Buddy", or press `BOOT`, and start talking.

So that the server answers the wake word with a quick greeting, add `;Hey Buddy` to `wakeup_words` in `Params Management`, and restart the server.

## Camera

When someone asks the device to look at something, it takes a photo and sends it to your server. The server sends it to the vision model of the agent, so that model needs an API key.

The script expects the camera to hang upside down, as in the bear case, and turns its picture by 180 degrees. For a camera that is the right way up, add `CAMERA_UPSIDE_DOWN=0` before the build command. To check the direction, hold up something with text and ask "What does this say, and is it upside down?"

## Maximum volume

The firmware limits how loud the device can get, so that nobody can set it too loud for a child, also not by voice. The device still shows and accepts 0 to 100, where 100 means the limit. The default limit is 60, which is 20 dB below the full volume of the board.

How loud that is depends on the speaker and the case, so measure it once:

1. Ask the device to set the volume to 100 and to tell a long story.
2. Hold a sound level meter, or a phone with a sound meter app, 50 cm away. Phone apps are less accurate.
3. If it shows more than about 65 dB(A), build again with a lower limit. If the device is too quiet, use a higher one. 10 steps change the sound by 5 dB:

   ```
   MAX_VOLUME=50 ./firmware/firmware.sh build http://192.168.1.20:8002/xiaozhi/ota/
   ```

Installing the firmware again also deletes the Wi-Fi settings, so you need to repeat step 5.

## Other boards and wake words

List the boards and wake words that the firmware supports, after the first build:

```
. ~/esp/esp-idf/export.sh
cd firmware/.build/xiaozhi-esp32
python scripts/build.py --list-boards
python scripts/build.py --list-wake-words
```

Then build with your choice, for example the same board with a 2-inch screen and another wake word:

```
VARIANT=esp32-s3-cam-2 WAKE_WORD=wn9_heywillow_tts WAKE_WORD_NAME="Hey, Willow" ./firmware/firmware.sh build http://192.168.1.20:8002/xiaozhi/ota/
```

If the device does not hear well, try the speech library that the firmware comes with, and one of its wake words:

```
SPEECH_VERSION=2.4.7 WAKE_WORD=wn9_jarvis_tts WAKE_WORD_NAME=Jarvis ./firmware/firmware.sh build http://192.168.1.20:8002/xiaozhi/ota/
```

`BOARD` selects another board. The `install` command supports only boards with an ESP32-S3. If the board has no camera, add `CAMERA_UPSIDE_DOWN=0`. If it has its own audio code, the script stops, because the volume limit does not work there. `MAX_VOLUME=100` builds without a limit.
