# MCP Access Point Deployment Guide

This tutorial has 3 parts:
- 1. How to deploy the MCP access point service
- 2. How to configure the MCP access point in a full-module deployment
- 3. How to configure the MCP access point in a single-module deployment

# 1. How to deploy the MCP access point service

## Step 1: Download the source code of the MCP access point project

Open the [MCP access point project](https://github.com/xinnan-tech/mcp-endpoint-server) in your browser.

On the page, find the green button labeled `Code`, click it, and you will see a `Download ZIP` button.

Click it to download the source archive. After extracting it on your computer, the folder may be named `mcp-endpoint-server-main`.
Rename it to `mcp-endpoint-server`.

## Step 2: Start the program
This is a very simple project, and we recommend running it with Docker. If you do not want to use Docker, see [this page](https://github.com/xinnan-tech/mcp-endpoint-server/blob/main/README_dev.md) to run it from source. Here is how to run it with Docker:

```
# Go to the root directory of the project source
cd mcp-endpoint-server

# Clear the cache
docker compose -f docker-compose.yml down
docker stop mcp-endpoint-server
docker rm mcp-endpoint-server
docker rmi ghcr.nju.edu.cn/xinnan-tech/mcp-endpoint-server:latest

# Start the Docker container
docker compose -f docker-compose.yml up -d
# View the logs
docker logs -f mcp-endpoint-server
```

The logs then show output similar to this:
```
250705 13:04:20[0.0.7][src.server]-INFO-=====下面的地址分别是智控台/多模块MCP接入点地址====
250705 13:04:20[0.0.7][src.server]-INFO-智控台MCP参数配置: http://172.22.0.2:8004/mcp_endpoint/health?key=abc
250705 13:04:20[0.0.7][src.server]-INFO-单模块部署MCP接入点: ws://172.22.0.2:8004/mcp_endpoint/mcp/?token=abc
250705 13:04:20[0.0.7][src.server]-INFO-=====请根据具体部署选择使用，请勿泄露给任何人======
```

mcp-endpoint-server is a separate project that logs in Chinese. The two addresses are:

| Log label | Meaning |
| --- | --- |
| `智控台MCP参数配置` | **Console MCP parameter**, for full-module deployments |
| `单模块部署MCP接入点` | **Single-module MCP access point**, for single-module deployments |

The other lines say to choose the address that matches your deployment and not to share it with anyone. The wording of the first line depends on the image version of mcp-endpoint-server, so go by the output you actually see.

Copy both addresses.

Because you deployed with Docker, do not use the addresses above directly!

First paste the addresses into a draft. You need to know your computer's LAN IP. For example, my computer's LAN IP is `192.168.1.25`, so
my original addresses
```
Console MCP parameter: http://172.22.0.2:8004/mcp_endpoint/health?key=abc
Single-module MCP access point: ws://172.22.0.2:8004/mcp_endpoint/mcp/?token=abc
```
become
```
Console MCP parameter: http://192.168.1.25:8004/mcp_endpoint/health?key=abc
Single-module MCP access point: ws://192.168.1.25:8004/mcp_endpoint/mcp/?token=abc
```

Then open the `Console MCP parameter` address directly in your browser. If the browser shows something like this, it is working.
```
{"result":{"status":"success","connections":{"tool_connections":0,"robot_connections":0,"total_connections":0}},"error":null,"id":null,"jsonrpc":"2.0"}
```

Keep both addresses. You need them in the next step.

# 2. How to configure the MCP access point in a full-module deployment
First, enable the MCP access point feature. In the console, click `More` at the top and choose `System Feature Management` from the drop-down menu. Select `MCP Access Point` on the page and click `Save Configuration`. On the `Role Configuration` page, click the `Edit Functions` button and you will see the `MCP Access Point` feature.

If you use the full-module deployment, log in to the console with the administrator account, click `More` at the top, and choose `Params Management`.

Search for the parameter `server.mcp_endpoint`. Its value should currently be `null`.
Click the edit button, paste the `Console MCP parameter` address from the previous step into `Parameter Value`, and save.

If it saves successfully, everything is working, and you can go to the agent to see the result. If not, the console cannot reach the MCP access point, most likely because of a network firewall or an incorrect LAN IP.

# 3. How to configure the MCP access point in a single-module deployment

If you use the single-module deployment, find your configuration file `data/.config.yaml`.
Search for `mcp_endpoint` in it. If it is not there, add it. Mine looks like this:
```
server:
  websocket: ws://your-ip-or-domain:port/xiaozhi/v1/
  http_port: 8003
log:
  log_level: INFO

# There may be more settings here..

mcp_endpoint: your-access-point-websocket-address
```
Paste the `Single-module MCP access point` address from [How to deploy the MCP access point service](#1-how-to-deploy-the-mcp-access-point-service) into `mcp_endpoint`, like this:

```
server:
  websocket: ws://your-ip-or-domain:port/xiaozhi/v1/
  http_port: 8003
log:
  log_level: INFO

# There may be more settings here

mcp_endpoint: ws://192.168.1.25:8004/mcp_endpoint/mcp/?token=abc
```

After configuring it, starting the single module outputs logs like these:
```
250705 13:04:20[0.9.9_00000000000000][core.utils.modules_initialize]-INFO-Initialized component: vad SileroVAD
250705 13:04:20[0.9.9_00000000000000][core.utils.modules_initialize]-INFO-Initialized component: asr FunASRServer
250705 13:04:20[0.9.9_00000000000000][__main__]-INFO-OTA endpoint:              http://192.168.1.25:8003/xiaozhi/ota/
250705 13:04:20[0.9.9_00000000000000][__main__]-INFO-Vision analysis endpoint:  http://192.168.1.25:8003/mcp/vision/explain
250705 13:04:20[0.9.9_00000000000000][__main__]-INFO-MCP access point:          ws://192.168.1.25:8004/mcp_endpoint/mcp/?token=abc
250705 13:04:20[0.9.9_00000000000000][__main__]-INFO-WebSocket address:         ws://192.168.1.25:8000/xiaozhi/v1/
250705 13:04:20[0.9.9_00000000000000][__main__]-INFO-=======The address above is a WebSocket address. Do not open it in a browser=======
250705 13:04:20[0.9.9_00000000000000][__main__]-INFO-To test the WebSocket, open main/test-voice/test_page.html
250705 13:04:20[0.9.9_00000000000000][__main__]-INFO-=============================================================
```

If the `MCP access point` line shows an address like `ws://192.168.1.25:8004/mcp_endpoint/mcp/?token=abc`, the configuration succeeded.
