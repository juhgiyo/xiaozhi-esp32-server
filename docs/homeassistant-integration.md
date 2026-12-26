# Xiaozhi ESP32 Open Source Server and Home Assistant Integration Guide

[TOC]

-----

## Introduction

This document explains how to integrate ESP32 devices with Home Assistant.

## Prerequisites

- `Home Assistant` is installed and configured
- The model I chose for this guide is the free ChatGLM, which supports function calling

## Before you start (required)

### 1. Get the network address of Home Assistant

Find the network address of your Home Assistant. For example, if its address is 192.168.4.7 and the port is the default 8123, open this in your browser:

```
http://192.168.4.7:8123
```

> How to look up the IP address of Home Assistant manually **(only when the xiaozhi-esp32-server and Home Assistant are deployed on the same network, for example the same Wi-Fi)**:
>
> 1. Open Home Assistant (the frontend).
>
> 2. In the lower left corner, click **Settings** → **System** → **Network**.
>
> 3. Scroll to the `Home Assistant website` section at the bottom. Under `local network`, click the `eye` button to see the IP address currently in use (such as `192.168.1.10`) and the network interface. Click `copy link` to copy it directly.
>
>    ![image-20250504051716417](images/image-ha-integration-01.png)

Or, if you have already set up a directly accessible OAuth address for Home Assistant, you can open it in your browser:

```
http://homeassistant.local:8123
```

### 2. Log in to `Home Assistant` and get a developer key

Log in to `Home Assistant`, click `your avatar in the lower left corner -> Profile`, switch to the `Security` tab, scroll down to `Long-lived access tokens`, generate an api_key, and copy and save it. All of the methods below need this API key, and it is shown only once. (Tip: You can save the generated QR code image and scan it later to retrieve the API key.)

## Method 1: The Home Assistant functions built by the Xiaozhi community

### Description

- If you add new devices later, this method requires you to manually restart `xiaozhi-esp32-server` to update the device information **(important)**.

- You must have integrated `Xiaomi Home` in Home Assistant and imported your Mi Home devices into `Home Assistant`.

- The `xiaozhi-esp32-server` console must be working normally.

- My `xiaozhi-esp32-server` console and `Home Assistant` are deployed on the same machine on different ports. The version is `0.3.10`:

  ```
  http://192.168.4.7:8002
  ```


### Configuration steps

#### 1. Log in to `Home Assistant` and list the devices you want to control

Log in to `Home Assistant`, click `Settings` in the lower left corner, open `Devices & services`, then click `Entities` at the top.

Search the entities for the switch you want to control. When the results appear, click one of them in the list to open the switch's page.

On the switch's page, try clicking the switch and see whether it turns on/off. If it responds, it is connected properly.

Next, find the settings button on the switch panel and click it to see the switch's `Entity ID`.

Open a text editor and write one record in this format:

location + comma + device name + comma + `entity ID` + semicolon

For example, I have a toy light at the office whose entity ID is switch.cuco_cn_460494544_cp1_on_p_2_1, so I write this record:

```
Office,toy light,switch.cuco_cn_460494544_cp1_on_p_2_1;
```

I may want to control two lights in the end, so my final result is:

```
Office,toy light,switch.cuco_cn_460494544_cp1_on_p_2_1;
Office,desk lamp,switch.iot_cn_831898993_socn1_on_p_2_1;
```

We call this the "device list string". Save it, because you will need it shortly.

#### 2. Log in to the console

![image-20250504051716417](images/image-ha-integration-06.png)

Log in to the console with the administrator account. Under `Agents`, find your agent and click `Config Role`.

Set intent recognition to the external LLM intent recognition option (`外挂的大模型意图识别`) or the LLM function calling option (`大模型自主函数调用`). An `Edit Functions` button then appears on the right. Click it to open the `Function Management` dialog.

In the `Function Management` dialog, select `HomeAssistant device state query` (`HomeAssistant设备状态查询`) and `HomeAssistant device state change` (`HomeAssistant设备状态修改`).

After selecting them, click `HomeAssistant device state query` under `Selected Functions`, then enter your `Home Assistant` address, key, and device list string under `Parameter Configuration`.

When you have finished editing, click `Save Configuration`. The `Function Management` dialog closes. Then click save for the agent configuration.

Once it is saved, you can wake the device and use it.

#### 3. Wake the device and control things

Try saying "turn on the XXX light" to the ESP32.

## Method 2: Use Home Assistant's voice assistant as Xiaozhi's LLM tool

### Description

- This method has a fairly serious drawback: **it cannot use the function_call plugins of Xiaozhi's open source ecosystem**, because using Home Assistant as Xiaozhi's LLM tool hands intent recognition over to Home Assistant. However, **it gives you the native Home Assistant control experience, and Xiaozhi's chat ability is unchanged**. If this is a problem for you, use [Method 3](#method-3-use-home-assistants-mcp-service-recommended), which is also supported by Home Assistant and gives you the fullest access to its features.

### Configuration steps

#### 1. Configure Home Assistant's LLM voice assistant.

**You need to configure Home Assistant's voice assistant or LLM tool in advance.**

#### 2. Get the Agent ID of Home Assistant's voice assistant.

1. Open the Home Assistant page and click `Developer tools` on the left.
2. In `Developer tools`, click the `Actions` tab (step 1 in the image). In the `Action` field on the page, find or type `conversation.process` and select `Conversation: Process` (step 2 in the image).

![image-20250504043539343](images/image-ha-integration-02.png)

3. Select the `Agent` checkbox on the page. In the `Conversation agent` field that becomes active, select the name of the voice assistant you configured in step 1. In the image, mine is `ZhipuAi`.

![image-20250504043854760](images/image-ha-integration-03.png)

4. Then click `Go to YAML mode` at the lower left of the form.

![image-20250504043951126](images/image-ha-integration-04.png)

5. Copy the value of agent-id. In the image, mine is `01JP2DYMBDF7F4ZA2DMCF2AGX2` (for reference only).

![image-20250504044046466](images/image-ha-integration-05.png)

6. Open the `config.yaml` file of the open source server `xiaozhi-esp32-server`. In the LLM configuration, find Home Assistant and set your Home Assistant network address, API key, and the agent_id you just found.
7. In `config.yaml`, under `selected_module`, change `LLM` to `HomeAssistant` and `Intent` to `nointent`.
8. Restart the open source server `xiaozhi-esp32-server` and you can use it normally.

## Method 3: Use Home Assistant's MCP service (recommended)

### Description

- You need to install the Home Assistant integration [Model Context Protocol Server](https://www.home-assistant.io/integrations/mcp_server/) in Home Assistant in advance.

- Like Method 2, this is an official Home Assistant solution. Unlike Method 2, you can still use the community plugins of the open source server `xiaozhi-esp32-server`, and you can use any LLM that supports function_call.

### Configuration steps

#### 1. Install Home Assistant's MCP service integration.

Official integration page: [Model Context Protocol Server](https://www.home-assistant.io/integrations/mcp_server/).

Or follow these manual steps.

> - Go to **[Settings > Devices & Services](https://my.home-assistant.io/redirect/integrations)** in Home Assistant.
>
> - In the lower right corner, select the **[Add Integration](https://my.home-assistant.io/redirect/config_flow_start?domain=mcp_server)** button.
>
> - Select **Model Context Protocol Server** from the list.
>
> - Follow the on-screen instructions to complete the setup.

#### 2. Configure MCP on the Xiaozhi open source server


Go to the `data` directory and find the `.mcp_server_settings.json` file.

If there is no `.mcp_server_settings.json` file in your `data` directory:
- Copy the `mcp_server_settings.json` file from the root of the `xiaozhi-server` folder to the `data` directory and rename it to `.mcp_server_settings.json`
- Or [download this file](https://github.com/xinnan-tech/xiaozhi-esp32-server/blob/main/main/xiaozhi-server/mcp_server_settings.json) to the `data` directory and rename it to `.mcp_server_settings.json`


Modify this part of `"mcpServers"`:

```json
"Home Assistant": {
      "command": "mcp-proxy",
      "args": [
        "http://YOUR_HA_HOST/mcp_server/sse"
      ],
      "env": {
        "API_ACCESS_TOKEN": "YOUR_API_ACCESS_TOKEN"
      }
},
```

Note:

1. **Replace the settings:**
   - Replace `YOUR_HA_HOST` in `args` with the address of your Home Assistant service. If your address already includes https/http (for example `http://192.168.1.101:8123`), enter only `192.168.1.101:8123`.
   - Replace `YOUR_API_ACCESS_TOKEN` for `API_ACCESS_TOKEN` in `env` with the developer API key you obtained earlier.
2. **If no other `mcpServers` configuration follows yours inside the `"mcpServers"` braces, remove the trailing comma `,`**, otherwise parsing may fail.

**The final result should look like this**:

```json
 "mcpServers": {
    "Home Assistant": {
      "command": "mcp-proxy",
      "args": [
        "http://192.168.1.101:8123/mcp_server/sse"
      ],
      "env": {
        "API_ACCESS_TOKEN": "abcd.efghi.jkl"
      }
    }
  }
```

#### 3. Configure the system settings of the Xiaozhi open source server

1. **Choose any LLM that supports function_call as Xiaozhi's chat assistant (but do not choose Home Assistant as the LLM tool)**. The model I chose here is the free ChatGLM. It supports function calling, but calls are sometimes unstable. If you want stability, set the LLM to DoubaoLLM with the model_name doubao-1-5-pro-32k-250115.

2. Open the `config.yaml` file of the open source server `xiaozhi-esp32-server`, configure your LLM, and set `Intent` under `selected_module` to `function_call`.

3. Restart the open source server `xiaozhi-esp32-server` and you can use it normally.
