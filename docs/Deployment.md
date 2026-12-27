# Data flow diagram
![See the data flow diagram](../docs/images/deploy1.png)
# Option 1: Docker, server only

The Docker images published by this project support both `amd64` and `arm64`, so you can pull and use them directly. If you need a custom image, you can build one locally by following [this tutorial](docker-build.md).

> Throughout these docs, "Xiage" is the creator of the [xiaozhi-esp32](https://github.com/78/xiaozhi-esp32) firmware, and "the console" is this project's web management interface (`manager-web`).

## 1. Install Docker

If Docker is not installed on your computer yet, follow this tutorial: [Installing Docker](https://www.runoob.com/docker/ubuntu-docker-install.html)

Once Docker is installed, continue below.

### 1.1 Manual deployment

#### 1.1.1 Create the directories

After installing Docker, choose a directory for this project's configuration files. For example, create a new folder named `xiaozhi-server`.

Inside `xiaozhi-server`, create a `data` folder and a `models` folder. Inside `models`, create a `SenseVoiceSmall` folder.

The final directory structure looks like this:

```
xiaozhi-server
  ├─ data
  ├─ models
     ├─ SenseVoiceSmall
```

#### 1.1.2 Download the speech recognition model file

You need to download the speech recognition model file, because this project uses local offline speech recognition by default. See
[Download the speech recognition model file](#model-file)

Come back to this tutorial once it is downloaded.

#### 1.1.3 Download the configuration files

You need to download two configuration files from the project repository: `docker-compose.yml` and `config.yaml`.

##### 1.1.3.1 Download docker-compose.yml

Open [this link](../main/xiaozhi-server/docker-compose.yml) in your browser.

On the right side of the page, find the `RAW` button. Next to it is a download icon. Click it to download the `docker-compose.yml` file, and save the file in your `xiaozhi-server` folder.

Then come back to this tutorial and continue.

##### 1.1.3.2 Create config.yaml

Open [this link](../main/xiaozhi-server/config.yaml) in your browser.

On the right side of the page, find the `RAW` button. Next to it is a download icon. Click it to download the `config.yaml` file. Save it in the `data` folder under `xiaozhi-server`, then rename `config.yaml` to `.config.yaml`.

After downloading the configuration files, confirm that the contents of `xiaozhi-server` look like this:

```
xiaozhi-server
  ├─ docker-compose.yml
  ├─ data
    ├─ .config.yaml
  ├─ models
     ├─ SenseVoiceSmall
       ├─ model.pt
```

If your directory structure matches, continue. If not, go back and check whether you missed a step.

## 2. Configure the project files

The program cannot run yet. You still need to configure which models you are using. See this section:
[Configure the project](#configure-the-project)

After configuring the project files, come back to this tutorial and continue.

## 3. Run the Docker commands

Open a terminal or command line tool, go to your `xiaozhi-server` directory, and run:

```
docker compose up -d
```

Then run this command to view the logs:

```
docker logs -f xiaozhi-esp32-server
```

Watch the log output and use this section to judge whether startup succeeded: [Confirm the running status](#confirm-the-running-status)

## 4. Upgrading

To upgrade to a newer version later:

4.1. Back up the `.config.yaml` file in the `data` folder, and later copy the important settings into the new `.config.yaml` file.
Copy the important keys over one by one. Do not overwrite the whole file, because the new `.config.yaml` may contain new settings that the old one does not have.

4.2. Run these commands:

```
docker stop xiaozhi-esp32-server
docker rm xiaozhi-esp32-server
docker rmi ghcr.nju.edu.cn/xinnan-tech/xiaozhi-esp32-server:server_latest
```

4.3. Deploy again using the Docker steps above.

# Option 2: Local source code, server only

## 1. Install the base environment

This project uses `conda` to manage its environment. If installing `conda` is not convenient, install `libopus` and `ffmpeg` in the way appropriate for your operating system.
If you are using `conda`, run the commands below once it is installed.

Important! Windows users can install `Anaconda` to manage the environment. After installing `Anaconda`, search for `anaconda` in the Start menu, find `Anaconda Prompt`, and run it as administrator, as shown below.

![conda_prompt](./images/conda_env_1.png)

If you see `(base)` at the start of the command line, you have successfully entered the `conda` environment and can run the commands below.

![conda_env](./images/conda_env_2.png)

```
conda remove -n xiaozhi-esp32-server --all -y
conda create -n xiaozhi-esp32-server python=3.10 -y
conda activate xiaozhi-esp32-server

# Add the Tsinghua mirror channels (optional outside mainland China)
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/main
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/free
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud/conda-forge

conda install libopus -y
conda install ffmpeg -y

# When deploying on Linux, if you get an error about a missing library such as libiconv.so.2, install it with this command
conda install libiconv -y
```

Do not paste all of these commands in at once. Run them one step at a time, and check the output after each step to confirm that it succeeded.

## 2. Install the project dependencies

First download the project's source code. You can use the `git clone` command. If you are not familiar with `git clone`, do the following instead.

Open `https://github.com/xinnan-tech/xiaozhi-esp32-server.git` in your browser.

On the page, find the green button labeled `Code`, click it, and you will see a `Download ZIP` button.

Click it to download the source archive. After extracting it on your computer, the folder may be named `xiaozhi-esp32-server-main`. Rename it to `xiaozhi-esp32-server`. Inside it, open the `main` folder and then the `xiaozhi-server` folder. Remember this `xiaozhi-server` directory.

```
# Keep using the conda environment
conda activate xiaozhi-esp32-server
# Go to your project root, then into main/xiaozhi-server
cd main/xiaozhi-server
# Use the Aliyun PyPI mirror (optional outside mainland China)
pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/
pip install -r requirements.txt
```

## 3. Download the speech recognition model file

You need to download the speech recognition model file, because this project uses local offline speech recognition by default. See
[Download the speech recognition model file](#model-file)

Come back to this tutorial once it is downloaded.

## 4. Configure the project files

The program cannot run yet. You still need to configure which models you are using. See this section:
[Configure the project](#configure-the-project)

## 5. Run the project

```
# Make sure you run this in the xiaozhi-server directory
conda activate xiaozhi-esp32-server
python app.py
```
Watch the log output and use this section to judge whether startup succeeded: [Confirm the running status](#confirm-the-running-status)


# Reference

## Configure the project

If your `xiaozhi-server` directory does not contain a `data` directory, create one.
If there is no `.config.yaml` file in `data`, use either of these two methods:

Method 1: Copy the `config.yaml` file from the `xiaozhi-server` directory to `data`, rename it to `.config.yaml`, and edit that file.

Method 2: Create an empty `.config.yaml` file in the `data` directory and add only the settings you need. The system reads `.config.yaml` first, and falls back to `config.yaml` in the `xiaozhi-server` directory for anything not set there. We recommend this method because it is the simplest.

- The only key you need is an [OpenAI API key](https://platform.openai.com/api-keys). The LLM (`OpenAILLM`) and the vision model (`OpenAIVLLM`) both use it. The account needs credits, which are separate from a ChatGPT subscription. Speech recognition runs on your own server, and the voice (Microsoft Edge TTS) needs no key.

Here is the simplest working `.config.yaml` example:

```
server:
  websocket: ws://your-ip-or-domain:port/xiaozhi/v1/
prompt: |
  I am a girl named Xiaozhi. I am sassy, have a lovely voice, like to keep things short, and love using internet slang.
  My boyfriend is a programmer whose dream is to build a robot that can help people solve all kinds of everyday problems.
  I love to laugh out loud, chat about anything and everything, and boast even when it makes no sense, just to make people happy.
  Please talk like a real person. Do not return configuration XML or other special characters.

selected_module:
  LLM: OpenAILLM
  VLLM: OpenAIVLLM

LLM:
  OpenAILLM:
    api_key: your-openai-api-key

VLLM:
  OpenAIVLLM:
    api_key: your-openai-api-key
```

Get the simplest configuration running first, then read the configuration notes in [`../main/xiaozhi-server/config.yaml`](../main/xiaozhi-server/config.yaml).
For example, to switch models, change the settings under `selected_module`.

## Model file

This project uses the `SenseVoiceSmall` model for speech-to-text by default. Because the model is large, it must be downloaded separately. After downloading, put the `model.pt` file in the `models/SenseVoiceSmall` directory. Choose either of the two download sources below.

- Source 1: Download [SenseVoiceSmall](https://modelscope.cn/models/iic/SenseVoiceSmall/resolve/master/model.pt) from Alibaba ModelScope
- Source 2: Download [SenseVoiceSmall](https://pan.baidu.com/share/init?surl=QlgM58FHhYv1tFnUT_A8Sg&pwd=qvna) from Baidu Netdisk, extraction code: `qvna`

## Confirm the running status

If you see logs similar to the following, the project's service has started successfully.

```
250427 13:04:20[0.9.8_00000000000000][__main__]-INFO-OTA endpoint:              http://192.168.4.123:8003/xiaozhi/ota/
250427 13:04:20[0.9.8_00000000000000][__main__]-INFO-Vision analysis endpoint:  http://192.168.4.123:8003/mcp/vision/explain
250427 13:04:20[0.9.8_00000000000000][__main__]-INFO-WebSocket address:         ws://192.168.4.123:8000/xiaozhi/v1/
250427 13:04:20[0.9.8_00000000000000][__main__]-INFO-=======The address above is a WebSocket address. Do not open it in a browser=======
250427 13:04:20[0.9.8_00000000000000][__main__]-INFO-To test the WebSocket, open main/test-voice/test_page.html
250427 13:04:20[0.9.8_00000000000000][__main__]-INFO-=============================================================
```

If you run the project from source, the logs normally show your actual endpoint addresses.
If you deploy with Docker, the addresses shown in the logs are not the real ones.

The most reliable way is to work out the addresses from your computer's LAN IP.
For example, if your computer's LAN IP is `192.168.1.25`, your WebSocket address is `ws://192.168.1.25:8000/xiaozhi/v1/`, and the corresponding OTA address is `http://192.168.1.25:8003/xiaozhi/ota/`.

Keep this information. You will need it later when compiling the ESP32 firmware.

Now you can start working with your ESP32 device. You can either compile the ESP32 firmware yourself or use the firmware Xiage has already compiled (version 1.6.1 or later). Choose one of the two:

1. [Compile your own ESP32 firmware](firmware-build.md)

2. [Configure a custom server on Xiage's precompiled firmware](firmware-setting.md)

# FAQ
Here are some common questions for reference:

1. [Why does Xiaozhi recognize a lot of Korean, Japanese, and English in what I say?](./FAQ.md)<br/>
2. [Why does "TTS task error: file does not exist" appear?](./FAQ.md)<br/>
3. [TTS often fails or times out](./FAQ.md)<br/>
4. [I can connect to my self-hosted server over Wi-Fi, but not in 4G mode](./FAQ.md)<br/>
5. [How can I make Xiaozhi respond faster?](./FAQ.md)<br/>
6. [I speak slowly, and Xiaozhi keeps interrupting when I pause](./FAQ.md)<br/>
## Deployment tutorials
1. [How to automatically pull, build, and start the latest code](./dev-ops-integration.md)<br/>
2. [How to deploy the MQTT gateway to enable the MQTT+UDP protocol](./mqtt-gateway-integration.md)<br/>
3. [How to integrate with Nginx](https://github.com/xinnan-tech/xiaozhi-esp32-server/issues/791)<br/>
## Extension tutorials
1. [How to enable mobile number registration for the console](./ali-sms-integration.md)<br/>
2. [How to integrate Home Assistant for smart home control](./homeassistant-integration.md)<br/>
3. [How to enable the vision model to identify objects from photos](./mcp-vision-integration.md)<br/>
4. [How to deploy the MCP access point](./mcp-endpoint-enable.md)<br/>
5. [How to connect to the MCP access point](./mcp-endpoint-integration.md)<br/>
6. [How to enable voiceprint recognition](./voiceprint-integration.md)<br/>
7. [News plugin source configuration guide](./newsnow_plugin_config.md)<br/>
8. [Weather plugin guide](./weather-integration.md)<br/>
## Voice cloning and local speech deployment tutorials
1. [How to clone a voice in the console](./huoshan-streamTTS-voice-cloning.md)<br/>
2. [How to deploy and integrate index-tts local speech](./index-stream-integration.md)<br/>
3. [How to deploy and integrate fish-speech local speech](./fish-speech-integration.md)<br/>
4. [How to deploy and integrate PaddleSpeech local speech](./paddlespeech-deploy.md)<br/>
## Performance testing tutorials
1. [Component speed testing guide](./performance_tester.md)<br/>
2. [Regularly published test results](https://github.com/xinnan-tech/xiaozhi-performance-research)<br/>
