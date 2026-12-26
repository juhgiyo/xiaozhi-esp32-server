# MQTT Gateway Deployment Tutorial

With a simple modification of Xiage's open source [xiaozhi-mqtt-gateway](https://github.com/78/xiaozhi-mqtt-gateway) project, `xiaozhi-esp32-server` can support MQTT+UDP connections from Xiaozhi hardware.
This tutorial has three parts. Follow the ones that match your deployment (full-module or single-module) to connect to the MQTT gateway:
- Part 1: Deploy the MQTT gateway
- Part 2: MQTT+UDP connections for Xiaozhi hardware when running all modules
- Part 3: MQTT+UDP connections for Xiaozhi hardware with single-module xiaozhi-server

## Preparation
Prepare the `mqtt-websocket` connection address of your `xiaozhi-server`. Append `?from=mqtt_gateway` to your original WebSocket address to get it.

1. If you deployed from source, your `mqtt-websocket` address is:
```
ws://127.0.0.1:8000/xiaozhi/v1/?from=mqtt_gateway
```

2. If you deployed with Docker, your `mqtt-websocket` address is:
```
ws://your-host-LAN-ip:8000/xiaozhi/v1/?from=mqtt_gateway
```

## Important

**If you deploy on a server, make sure ports `1883`, `8884`, and `8007` are all open to the outside. Port `8884` uses `UDP`; the others use `TCP`.**


## Part 1: Deploy the MQTT gateway

1. Clone the [modified xiaozhi-mqtt-gateway project](https://github.com/xinnan-tech/xiaozhi-mqtt-gateway.git) (outside mainland China you can drop the `https://ghfast.top/` prefix):
```bash
git clone https://ghfast.top/https://github.com/xinnan-tech/xiaozhi-mqtt-gateway.git
cd xiaozhi-mqtt-gateway
```

2. Install the dependencies:
```bash
npm install
npm install -g pm2
```

3. Create the configuration file:
```bash
cp config/mqtt.json.example config/mqtt.json
```

4. Edit the configuration file config/mqtt.json and put the `mqtt-websocket` address from the [Preparation](#preparation) section into `chat_servers`. For example, for a `xiaozhi-server` deployed from source:

``` 
{
    "production": {
        "chat_servers": [
            "ws://127.0.0.1:8000/xiaozhi/v1/?from=mqtt_gateway"
        ]
    },
    "debug": false,
    "max_mqtt_payload_size": 8192,
    "mcp_client": {
        "capabilities": {
        },
        "client_info": {
            "name": "xiaozhi-mqtt-client",
            "version": "1.0.0"
        },
        "max_tools_count": 128
    }
}
```
5. Create a `.env` file in the project root and set the following environment variables:
```
PUBLIC_IP=your-ip         # Public IP of the server
MQTT_PORT=1883            # MQTT server port
UDP_PORT=8884             # UDP server port
API_PORT=8007             # Management API port
MQTT_SIGNATURE_KEY=test   # MQTT signature key
SERVER_SECRET=Te1st12134  # Server secret. Must match server.secret in the console, or server.auth_key in xiaozhi-server
```
Make sure `PUBLIC_IP` matches your actual public IP. If you have a domain name, use that.

`MQTT_SIGNATURE_KEY` is the key used to authenticate MQTT connections. Make it reasonably complex, ideally at least 8 characters with both uppercase and lowercase letters. You will need this key again later.

- **Do not use a simple password such as `123456` or `test`.**

`SERVER_SECRET` is used to generate authentication information for WebSocket connections.

1. If you use the full-module deployment and `server.auth.enabled` is set to `true` under `Params Management` in the console, `SERVER_SECRET` must match `server.secret` in the console.

2. If you use the single-module deployment and `server.auth.enabled` is set to `true` in the configuration file, `SERVER_SECRET` must match `server.auth_key` in the configuration file.


6. Start the MQTT gateway
```
# Start the service
pm2 start ecosystem.config.js

# View the logs
pm2 logs xz-mqtt
```

When you see logs like these, the MQTT gateway has started successfully. (The gateway is a separate project that logs in Chinese. The lines say that the MQTT server is listening on port 1883 and the UDP server is listening on x.x.x.x:8884.)
```
0|xz-mqtt  | 2025-09-11T12:14:48: MQTT 服务器正在监听端口 1883
0|xz-mqtt  | 2025-09-11T12:14:48: UDP 服务器正在监听 x.x.x.x:8884
```

To restart the MQTT gateway, run:
```
pm2 restart xz-mqtt
```

## Part 2: MQTT+UDP connections for Xiaozhi hardware when running all modules

Check the version number at the bottom of the console home page and confirm that it is `0.7.7` or later. If not, upgrade the console.

1. At the top of the console, click `Params Management`, search for `server.mqtt_gateway`, click edit, and enter the `PUBLIC_IP`+`:`+`MQTT_PORT` you set in the `.env` file, like this:
```
192.168.0.7:1883
```
2. At the top of the console, click `Params Management`, search for `server.mqtt_signature_key`, click edit, and enter the `MQTT_SIGNATURE_KEY` you set in the `.env` file.

3. At the top of the console, click `Params Management`, search for `server.udp_gateway`, click edit, and enter the `PUBLIC_IP`+`:`+`UDP_PORT` you set in the `.env` file, like this:
```
192.168.0.7:8884
```
4. At the top of the console, click `Params Management`, search for `server.mqtt_manager_api`, click edit, and enter the `PUBLIC_IP`+`:`+`API_PORT` you set in the `.env` file, like this:
```
192.168.0.7:8007
```

After completing this configuration, you can use curl to verify that your OTA address sends the MQTT configuration. Change `http://localhost:8002/xiaozhi/ota/` below to your OTA address:
```
curl 'http://localhost:8002/xiaozhi/ota/' \
  -H 'Content-Type: application/json' \
  -H 'Client-Id: 7b94d69a-9808-4c59-9c9b-704333b38aff' \
  -H 'Device-Id: 11:22:33:44:55:66' \
  --data-raw $'{\n  "application": {\n    "version": "1.0.1",\n    "elf_sha256": "1"\n  },\n  "board": {\n    "mac": "11:22:33:44:55:66"\n  }\n}'
```

If the response contains `mqtt` configuration, it is configured correctly. For example:

```
{"server_time":{"timestamp":1757567894012,"timeZone":"Asia/Shanghai","timezone_offset":480},"activation":{"code":"460609","message":"http://xiaozhi.server.com\n460609","challenge":"11:22:33:44:55:66"},"firmware":{"version":"1.0.1","url":"http://xiaozhi.server.com:8002/xiaozhi/otaMag/download/NOT_ACTIVATED_FIRMWARE_THIS_IS_A_INVALID_URL"},"websocket":{"url":"ws://192.168.4.23:8000/xiaozhi/v1/"},"mqtt":{"endpoint":"192.168.0.7:1883","client_id":"GID_default@@@11_22_33_44_55_66@@@7b94d69a-9808-4c59-9c9b-704333b38aff","username":"eyJpcCI6IjA6MDowOjA6MDowOjA6MSJ9","password":"Y8XP9xcUhVIN9OmbCHT9ETBiYNE3l3Z07Wk46wV9PE8=","publish_topic":"device-server","subscribe_topic":"devices/p2p/11_22_33_44_55_66"}}
```

The MQTT information is sent through the OTA address, so as long as the device can connect to the server's OTA address, just restart the device and wake it.

After waking it, watch the mqtt-gateway logs and check for a successful connection.
```
pm2 logs xz-mqtt
```

## Part 3: MQTT+UDP connections for Xiaozhi hardware with single-module xiaozhi-server

Open your `data/.config.yaml` file. Under `server`, find `mqtt_gateway` and enter the `PUBLIC_IP`+`:`+`MQTT_PORT` you set in the `.env` file, like this:
```
192.168.0.7:1883
```
Under `server`, find `mqtt_signature_key` and enter the `MQTT_SIGNATURE_KEY` you set in the `.env` file.

Under `server`, find `udp_gateway` and enter the `PUBLIC_IP`+`:`+`UDP_PORT` you set in the `.env` file, like this:
```
192.168.0.7:8884
```

After completing this configuration, you can use curl to verify that your OTA address sends the MQTT configuration. Change `http://localhost:8002/xiaozhi/ota/` below to your OTA address:
```
curl 'http://localhost:8002/xiaozhi/ota/' \
  -H 'Device-Id: 11:22:33:44:55:66' \
  --data-raw $'{\n  "application": {\n    "version": "1.0.1",\n    "elf_sha256": "1"\n  },\n  "board": {\n    "mac": "11:22:33:44:55:66"\n  }\n}'
```

If the response contains `mqtt` configuration, it is configured correctly. For example:
```
{"server_time":{"timestamp":1758781561083,"timeZone":"GMT+08:00","timezone_offset":480},"activation":{"code":"527111","message":"http://xiaozhi.server.com\n527111","challenge":"11:22:33:44:55:66"},"firmware":{"version":"1.0.1","url":"http://xiaozhi.server.com:8002/xiaozhi/otaMag/download/NOT_ACTIVATED_FIRMWARE_THIS_IS_A_INVALID_URL"},"websocket":{"url":"ws://192.168.1.15:8000/xiaozhi/v1/"},"mqtt":{"endpoint":"192.168.1.15:1883","client_id":"GID_default@@@11_22_33_44_55_66@@@11_22_33_44_55_66","username":"eyJpcCI6IjE5Mi4xNjguMS4xNSJ9","password":"fjAYs49zTJecWqJ3jBt+kqxVn/x7vkXRAc85ak/va7Y=","publish_topic":"device-server","subscribe_topic":"devices/p2p/11_22_33_44_55_66"}}
```

The MQTT information is sent through the OTA address, so as long as the device can connect to the server's OTA address, just restart the device and wake it.

After waking it, watch the mqtt-gateway logs and check for a successful connection.
```
pm2 logs xz-mqtt
```
