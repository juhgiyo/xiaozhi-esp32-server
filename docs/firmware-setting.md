# Configuring a Custom Server on Xiage's Precompiled Firmware

## Step 1: Confirm the version
Flash Xiage's precompiled [firmware, version 1.6.1 or later](https://github.com/78/xiaozhi-esp32/releases)

## Step 2: Prepare your OTA address
If you followed the tutorial for the full-module deployment, you should have an OTA address.

Open your OTA address in a browser. For example, mine is:
```
https://2662r3426b.vicp.fun/xiaozhi/ota/
```

If it shows "OTA endpoint is running normally. Number of WebSocket clusters: X", continue below.

If it shows that the OTA endpoint is not running normally, you probably have not configured the WebSocket address in the console yet. In that case:

- 1. Log in to the console as the super administrator

- 2. Click `Params Management` in the top menu

- 3. Find `server.websocket` in the list and enter your WebSocket address. For example, mine is:

```
wss://2662r3426b.vicp.fun/xiaozhi/v1/
```

After configuring it, refresh your OTA address in the browser and see whether it is working. If it is still not working, check again that the WebSocket service started normally and that the WebSocket address is configured.

## Step 3: Enter network configuration mode
Put the device into network configuration mode. At the top of the page, click "Advanced Options" (`高级选项`), enter your server's `ota` address, and click save. Then restart the device.
![OTA address setting](../docs/images/firmware-setting-ota.png)

## Step 4: Wake Xiaozhi and check the log output

Wake Xiaozhi and check whether the logs are output normally.


## FAQ
Here are some common questions for reference:

[1. Why does Xiaozhi recognize a lot of Korean, Japanese, and English in what I say?](./FAQ.md)

[2. Why does "TTS task error: file does not exist" appear?](./FAQ.md)

[3. TTS often fails or times out](./FAQ.md)

[4. I can connect to my self-hosted server over Wi-Fi, but not in 4G mode](./FAQ.md)

[5. How can I make Xiaozhi respond faster?](./FAQ.md)

[6. I speak slowly, and Xiaozhi keeps interrupting when I pause](./FAQ.md)

[7. I want to control lights, air conditioners, remote power on/off, and so on through Xiaozhi](./FAQ.md)
