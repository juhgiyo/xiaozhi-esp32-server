# Building the ESP32 Firmware

## Step 1: Prepare your OTA address

If you are using version 0.3.12 or later of this project, you will have an OTA address whether you use the simple server deployment or the full-module deployment.

The OTA address is set differently in the two deployment types, so choose the one that applies to you:

### If you use the simple server deployment
Open your OTA address in a browser. For example, mine is:
```
http://192.168.1.25:8003/xiaozhi/ota/
```
It should show "OTA endpoint is running normally. The WebSocket address sent to devices is: ws://xxx:8000/xiaozhi/v1/".

You can start the `main/test-voice` page (run `python -m http.server 8006` in `main/test-voice`) and open `http://127.0.0.1:8006/test_page.html` to test whether you can connect to the WebSocket address shown on the OTA page.

If you cannot connect, change the `server.websocket` address in the `.config.yaml` configuration file, restart, and test again until `test_page.html` works.

Once it works, continue to step 2.

### If you use the full-module deployment
Open your OTA address in a browser. For example, mine is:
```
http://192.168.1.25:8002/xiaozhi/ota/
```

If it shows "OTA endpoint is running normally. Number of WebSocket clusters: X", continue to step 2.

If it shows that the OTA endpoint is not running normally, you probably have not configured the WebSocket address in the console yet. In that case:

- 1. Log in to the console as the super administrator

- 2. Click `Params Management` in the top menu

- 3. Find `server.websocket` in the list and enter your WebSocket address. For example, mine is:

```
ws://192.168.1.25:8000/xiaozhi/v1/
```

After configuring it, refresh your OTA address in the browser and see whether it is working. If it is still not working, check again that the WebSocket service started normally and that the WebSocket address is configured.

## Step 2: Set up the environment
First set up the build environment by following this tutorial: [Setting up the ESP IDF 5.3.2 development environment on Windows and compiling Xiaozhi](https://icnynnzcwou8.feishu.cn/wiki/JEYDwTTALi5s2zkGlFGcDiRknXf)

## Step 3: Open the configuration file
Once the build environment is ready, download the source code of Xiage's [xiaozhi-esp32 project](https://github.com/78/xiaozhi-esp32).

Then open the file `xiaozhi-esp32/main/Kconfig.projbuild`.

## Step 4: Change the OTA address

Find the `default` value of `OTA_URL` and change `https://api.tenclass.net/xiaozhi/ota/` to your own address. For example, my address is `http://192.168.1.25:8002/xiaozhi/ota/`, so I change it to that.

Before:
```
config OTA_URL
    string "Default OTA URL"
    default "https://api.tenclass.net/xiaozhi/ota/"
    help
        The application will access this URL to check for new firmwares and server address.
```
After:
```
config OTA_URL
    string "Default OTA URL"
    default "http://192.168.1.25:8002/xiaozhi/ota/"
    help
        The application will access this URL to check for new firmwares and server address.
```

## Step 5: Set the build parameters

```
# In the terminal, go to the root directory of xiaozhi-esp32
cd xiaozhi-esp32
# For example, my board is an esp32s3, so I set the build target to esp32s3. If your board is a different model, use that model instead
idf.py set-target esp32s3
# Open the configuration menu
idf.py menuconfig
```

In the configuration menu, open `Xiaozhi Assistant` and set `BOARD_TYPE` to your specific board model.
Save, exit, and return to the terminal.

## Step 6: Compile the firmware

```
idf.py build
```

## Step 7: Package the bin firmware

```
cd scripts
python release.py
```

When the packaging command finishes, the firmware file `merged-binary.bin` is generated in the `build` directory under the project root.
This `merged-binary.bin` is the firmware file to flash to the hardware.

Note: If the second command reports an error related to "zip", ignore it. As long as `merged-binary.bin` is generated in the `build` directory, it does not affect you, and you can continue.

## Step 8: Flash the firmware
   Connect the ESP32 device to your computer, and open this URL in Chrome:

```
https://espressif.github.io/esp-launchpad/
```

Open this tutorial: [Flash tool / flashing firmware from the web (without the IDF development environment)](https://ccnphfhqs21z.feishu.cn/wiki/Zpz4wXBtdimBrLk25WdcXzxcnNS).
Go to the section "Method 2: ESP-Launchpad browser web flashing" (`方式二：ESP-Launchpad 浏览器WEB端烧录`) and follow the tutorial starting from "3. Flash the firmware / download to the development board" (`3. 烧录固件/下载到开发板`).

After flashing succeeds and the device is online, wake Xiaozhi with the wake word and watch the console output on the server.

## FAQ
Here are some common questions for reference:

[1. Why does Xiaozhi recognize a lot of Korean, Japanese, and English in what I say?](./FAQ.md)

[2. Why does "TTS task error: file does not exist" appear?](./FAQ.md)

[3. TTS often fails or times out](./FAQ.md)

[4. I can connect to my self-hosted server over Wi-Fi, but not in 4G mode](./FAQ.md)

[5. How can I make Xiaozhi respond faster?](./FAQ.md)

[6. I speak slowly, and Xiaozhi keeps interrupting when I pause](./FAQ.md)

[7. I want to control lights, air conditioners, remote power on/off, and so on through Xiaozhi](./FAQ.md)
