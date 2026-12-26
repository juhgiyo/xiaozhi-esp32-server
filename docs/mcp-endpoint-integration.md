# MCP Access Point User Guide

This tutorial uses Xiage's open source MCP calculator as an example to show how to connect your own custom MCP service to your access point.

It assumes that the MCP access point feature is already enabled on your `xiaozhi-server`. If it is not, enable it first by following [this tutorial](./mcp-endpoint-enable.md).

# How to give an agent a simple MCP feature, such as a calculator

### If you use the full-module deployment
Open the console, go to `Agents`, and click `Config Role`. To the right of `Intent Recognition` there is an `Edit Functions` button.

Click it. At the bottom of the dialog that opens is `MCP Access Point`, which normally shows this agent's MCP access point address. Next, we will extend this agent with an MCP-based calculator.

This MCP access point address is important. You will need it shortly.

### If you use the single-module deployment
If you have configured the MCP access point address in the configuration file, starting the single module normally outputs logs like these:
```
250705[__main__]-INFO-Initialized component: vad SileroVAD
250705[__main__]-INFO-Initialized component: asr FunASRServer
250705[__main__]-INFO-OTA endpoint:              http://192.168.1.25:8002/xiaozhi/ota/
250705[__main__]-INFO-Vision analysis endpoint:  http://192.168.1.25:8002/mcp/vision/explain
250705[__main__]-INFO-MCP access point:          ws://192.168.1.25:8004/mcp_endpoint/mcp/?token=abc
250705[__main__]-INFO-WebSocket address:         ws://192.168.1.25:8000/xiaozhi/v1/
250705[__main__]-INFO-=======The address above is a WebSocket address. Do not open it in a browser=======
250705[__main__]-INFO-To test the WebSocket, open main/test-voice/test_page.html
250705[__main__]-INFO-=============================================================
```

The address on the `MCP access point` line, `ws://192.168.1.25:8004/mcp_endpoint/mcp/?token=abc`, is your MCP access point address.

This MCP access point address is important. You will need it shortly.

## Step 1: Download the code of Xiage's MCP calculator project

Open the [calculator project](https://github.com/78/mcp-calculator) written by Xiage in your browser.

On the page, find the green button labeled `Code`, click it, and you will see a `Download ZIP` button.

Click it to download the source archive. After extracting it on your computer, the folder may be named `mcp-calculator-main`.
Rename it to `mcp-calculator`. Then use the command line to go to the project directory and install the dependencies:


```bash
# Go to the project directory
cd mcp-calculator

conda remove -n mcp-calculator --all -y
conda create -n mcp-calculator python=3.10 -y
conda activate mcp-calculator

pip install -r requirements.txt
```

## Step 2: Start it

Before starting, copy the MCP access point address from your agent in the console.

For example, my agent's MCP address is:
```
ws://192.168.1.25:8004/mcp_endpoint/mcp/?token=abc
```

Enter this command:

```bash
export MCP_ENDPOINT=ws://192.168.1.25:8004/mcp_endpoint/mcp/?token=abc
```

Then start the program:

```bash
python mcp_pipe.py calculator.py
```

### If you use the console deployment
After starting it, go back to the console and click refresh on the MCP connection status. You will see the list of features you have added.

### If you use the single-module deployment
When a device connects, logs similar to these are output, which means it worked:

```
250705 -INFO-Initializing MCP access point: wss://2662r3426b.vicp.fun/mcp_e 
250705 -INFO-Sending MCP access point initialization message
250705 -INFO-MCP access point connected
250705 -INFO-MCP access point initialized
250705 -INFO-Unified tool handler initialized
250705 -INFO-MCP access point server info: name=Calculator, version=1.9.4
250705 -INFO-Number of tools supported by the MCP access point: 1
250705 -INFO-All MCP access point tools retrieved, client ready
250705 -INFO-Tool cache refreshed
250705 -INFO-Currently supported functions: [ 'get_time', 'get_lunar', 'play_music', 'get_weather', 'handle_exit_intent', 'calculator']
```
If the list includes `'calculator'`, the device can call the calculator tool based on intent recognition.
