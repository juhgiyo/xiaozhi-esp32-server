# Vision Model Guide
This tutorial has two parts:
- Part 1: Enabling the vision model when running xiaozhi-server as a single module
- Part 2: Enabling the vision model when running all modules

Before enabling the vision model, you need three things:
- A device with a camera, for which camera support is already implemented in Xiage's repository. For example, the `LCSC SZPI ESP32-S3 development board` (`立创·实战派ESP32-S3开发板`)
- Device firmware version 1.6.6 or later
- The basic conversation module already running successfully

## Enabling the vision model with single-module xiaozhi-server

### Step 1: Check the network
The vision model uses port 8003 by default.

If you run with Docker, check whether your `docker-compose.yml` maps port `8003`. If not, update to the latest `docker-compose.yml`.

If you run from source, check whether your firewall allows port `8003`.

### Step 2: Choose your vision model
Open your `data/.config.yaml` file and set `selected_module.VLLM` to a vision model. We currently support vision models with an `openai`-type interface. `ChatGLMVLLM` is one of the models compatible with `openai`.

```
selected_module:
  VAD: ..
  ASR: ..
  LLM: ..
  VLLM: ChatGLMVLLM
  TTS: ..
  Memory: ..
  Intent: ..
```

If we use `ChatGLMVLLM` as the vision model, we first need to log in to the [Zhipu AI](https://bigmodel.cn/usercenter/proj-mgmt/apikeys) website and apply for a key. If you already have a key, you can reuse it.

Add this to your configuration file. If it is already there, set your api_key.

```
VLLM:
  ChatGLMVLLM:
    api_key: your-api-key
```

### Step 3: Start the xiaozhi-server service
If you run from source, start it with:
```
python app.py
```
If you run with Docker, restart the container:
```
docker restart xiaozhi-esp32-server
```

After it starts, it outputs logs like these:

```
2025-06-01 **** - OTA endpoint:              http://192.168.4.7:8003/xiaozhi/ota/
2025-06-01 **** - Vision analysis endpoint:  http://192.168.4.7:8003/mcp/vision/explain
2025-06-01 **** - WebSocket address:         ws://192.168.4.7:8000/xiaozhi/v1/
2025-06-01 **** - =======The address above is a WebSocket address. Do not open it in a browser=======
2025-06-01 **** - To test the WebSocket, open main/test-voice/test_page.html
2025-06-01 **** - =============================================================
```

After it starts, open the vision analysis endpoint from the logs in your browser and see what it outputs. If you are on Linux without a browser, run this command:
```
curl -i <your vision analysis endpoint>
```

Normally it shows:
```
MCP Vision endpoint is running normally. The vision explanation address is: http://xxxx:8003/mcp/vision/explain
```

Note: if you deploy on a public network or with Docker, you must change this setting in your `data/.config.yaml`:
```
server:
  vision_explain: http://your-ip-or-domain:port/mcp/vision/explain
```

Why? The vision explanation address is sent to the device. If it is a LAN address or an address internal to Docker, the device cannot reach it.

If your public address is `111.111.111.111`, configure `vision_explain` like this:

```
server:
  vision_explain: http://111.111.111.111:8003/mcp/vision/explain
```

If the MCP Vision endpoint is running normally and you can also open the vision explanation address in your browser, continue to the next step.

### Step 4: Wake the device and try it

Say to the device, "Please turn on the camera and tell me what you see."

Watch the xiaozhi-server log output for errors.


## Enabling the vision model when running all modules

### Step 1: Check the network
The vision model uses port 8003 by default.

If you run with Docker, check whether your `docker-compose_all.yml` maps port `8003`. If not, update to the latest `docker-compose_all.yml`.

If you run from source, check whether your firewall allows port `8003`.

### Step 2: Check your configuration file

Open your `data/.config.yaml` file and check whether its structure matches `config_from_api.yaml`. If it differs or something is missing, fill it in.

### Step 3: Configure the vision model key

First log in to the [Zhipu AI](https://bigmodel.cn/usercenter/proj-mgmt/apikeys) website and apply for a key. If you already have a key, you can reuse it.

Log in to the console, click `Models` in the top menu, and click `Visual Language Model` in the left sidebar. Find `VLLM_ChatGLMVLLM` and click the edit button. In the dialog, enter your key in the `API key` field and click save.

After saving, go to the agent you want to test and click `Config Role`. Check whether the vision model (VLLM) field is set to the vision model you just configured, then click save.

### Step 4: Start the xiaozhi-server module
If you run from source, start it with:
```
python app.py
```
If you run with Docker, restart the container:
```
docker restart xiaozhi-esp32-server
```

After it starts, it outputs logs like these:

```
2025-06-01 **** - Vision analysis endpoint:  http://192.168.4.7:8003/mcp/vision/explain
2025-06-01 **** - WebSocket address:         ws://192.168.4.7:8000/xiaozhi/v1/
2025-06-01 **** - =======The address above is a WebSocket address. Do not open it in a browser=======
2025-06-01 **** - To test the WebSocket, open main/test-voice/test_page.html
2025-06-01 **** - =============================================================
```

After it starts, open the vision analysis endpoint from the logs in your browser and see what it outputs. If you are on Linux without a browser, run this command:
```
curl -i <your vision analysis endpoint>
```

Normally it shows:
```
MCP Vision endpoint is running normally. The vision explanation address is: http://xxxx:8003/mcp/vision/explain
```

Note: if you deploy on a public network or with Docker, you must change this setting in your `data/.config.yaml`:
```
server:
  vision_explain: http://your-ip-or-domain:port/mcp/vision/explain
```

Why? The vision explanation address is sent to the device. If it is a LAN address or an address internal to Docker, the device cannot reach it.

If your public address is `111.111.111.111`, configure `vision_explain` like this:

```
server:
  vision_explain: http://111.111.111.111:8003/mcp/vision/explain
```

If the MCP Vision endpoint is running normally and you can also open the vision explanation address in your browser, continue to the next step.

### Step 5: Wake the device and try it

Say to the device, "Please turn on the camera and tell me what you see."

Watch the xiaozhi-server log output for errors.
