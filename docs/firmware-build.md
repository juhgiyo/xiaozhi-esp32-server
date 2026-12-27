# Building the ESP32 Firmware

The firmware is in its own repository: [juhgiyo/xiaozhi-esp32](https://github.com/juhgiyo/xiaozhi-esp32). The ready-made firmware contacts `api.tenclass.net`, a server of the company behind the original Xiaozhi, until you change its address. Firmware that you build yourself with your own address never does.

You need the OTA address of this server. The device asks it where the server is:

- **All modules** (`docker-setup.sh`): open `Params Management` in the console and copy `server.ota`, for example `http://192.168.1.20:8002/xiaozhi/ota/`.
- **Server only**: `http://192.168.1.20:8003/xiaozhi/ota/`, with the address of your computer.

## The talking bear

Follow [the guide of the bear](https://github.com/juhgiyo/xiaozhi-esp32/blob/bear/docs/bear.md). It covers installing the build tools, building, installing over USB, and connecting the device. The plan and issues of the firmware are in that repository too.

## Other boards

Install ESP-IDF as the guide of the bear describes, and clone the branch `bear`. Then list the boards and build yours with your address:

```
git clone -b bear https://github.com/juhgiyo/xiaozhi-esp32.git
cd xiaozhi-esp32
. ~/esp/esp-idf/export.sh
python scripts/build.py --list-boards
python scripts/build.py <board> --name <variant> --ota-url http://192.168.1.20:8002/xiaozhi/ota/
```

The result is `build/merged-binary.bin`. For a board with an ESP32-S3, connect it over USB and run `./scripts/bear.sh install`.
