# Data flow diagram
![Data flow diagram](../docs/images/deploy2.png)
# Option 1: Docker, all modules
The images are built on your computer from the code in this repository. This works on `amd64` and `arm64` (such as a Mac with an Apple chip).

> Throughout these docs, "Xiage" is the creator of the [xiaozhi-esp32](https://github.com/78/xiaozhi-esp32) firmware, and "the console" is this project's web management interface (`manager-web`). Some model and plugin names in the console come from the database and are still shown in Chinese, so the Chinese name is given in parentheses where you need to find it on screen.

## 1. Install Docker

If Docker is not installed on your computer yet, follow the [Docker instructions](https://docs.docker.com/get-started/get-docker/). On a Mac, start Docker Desktop. You need about 25 GB of free disk space.

## 2. Run the setup script

The script works on macOS and Linux:

```bash
git clone https://github.com/juhgiyo/xiaozhi-esp32-server.git
cd xiaozhi-esp32-server
./docker-setup.sh
```

The first run takes a while, because it does the following:

1. Downloads the speech recognition model (about 940 MB) from Hugging Face
2. Builds the images
3. Starts the database, Redis, and the console
4. Copies `server.secret` from the console to `data/.config.yaml`, and enters the addresses of your computer in the console
5. Starts the server

At the end, it shows the address of the console and the OTA address for your device. Then do these things:

1. Open the console at http://localhost:8002 and register the first user. The first user is the super administrator, and all later users are regular users. Regular users can only bind devices and configure agents. The super administrator can manage models, users, parameters, and more.
2. In the top menu, find `Models`, then click `Large Language Model` in the left sidebar. Find the first entry, `OpenAI`, and click `Edit`. Enter your [OpenAI API key](https://platform.openai.com/api-keys) into the `API key` field, then save. The account needs credits, which are separate from a ChatGPT subscription.
3. Click `Visual Language Model` in the left sidebar and enter the same key for `OpenAI vision`. This is the only key you need: speech recognition runs on your own server, and the voice (Microsoft Edge TTS) needs no key.
4. Enter the OTA address in your device. See [Connect your ESP32 device](#3-connect-your-esp32-device).

### Settings

| Setting | Meaning | Default |
|---|---|---|
| `HOST_IP` | LAN address that the devices use to reach this computer | Detected |
| `XIAOZHI_PORT` | Port for the devices | `8000` |
| `XIAOZHI_WEB_PORT` | Port for the console and the OTA address | `8002` |
| `XIAOZHI_HTTP_PORT` | Port for the image analysis | `8003` |
| `TZ` | Time zone, such as `America/Los_Angeles` | That of the computer |

For example, if another program already uses port 8000:

```bash
XIAOZHI_PORT=8010 ./docker-setup.sh
```

The script saves the ports and the time zone in `main/xiaozhi-server/.env`. If the address of your computer changes, run the script again with the new address in `HOST_IP`. It is best to give the computer a fixed address in your router.

### Update, stop, and back up

All data is in `main/xiaozhi-server`: `mysql` (database), `data` (server configuration), and `uploadfile` (uploaded files). Stop the services before you copy these folders for a backup.

```bash
# Update. Your data and settings stay
git pull
./docker-setup.sh

# Stop
docker compose -f main/xiaozhi-server/docker-compose_all.yml down

# View the logs
docker logs -f xiaozhi-esp32-server
docker logs -f xiaozhi-esp32-server-web
```

## 3. Connect your ESP32 device

These are the two addresses that the script enters in the console, under `Params Management`. Your device needs only the OTA address:

- OTA address (`server.ota`): `http://your-host-LAN-ip:8002/xiaozhi/ota/`
- WebSocket address (`server.websocket`): `ws://your-host-LAN-ip:8000/xiaozhi/v1/`

Now you can start working with your ESP32 device. You can either compile the ESP32 firmware yourself or use the firmware Xiage has already compiled (version 1.6.1 or later). Choose one of the two:

1. [Compile your own ESP32 firmware](firmware-build.md)

2. [Configure a custom server on Xiage's precompiled firmware](firmware-setting.md)


# Option 2: Local source code, all modules

## 1. Install the MySQL database

If MySQL is already installed on your machine, create a database named `xiaozhi_esp32_server`.

```sql
CREATE DATABASE xiaozhi_esp32_server CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

If you do not have MySQL yet, you can install it with Docker:

```
docker run --name xiaozhi-esp32-server-db -e MYSQL_ROOT_PASSWORD=123456 -p 3306:3306 -e MYSQL_DATABASE=xiaozhi_esp32_server -e MYSQL_INITDB_ARGS="--character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci" -d mysql:8.4
```

## 2. Install Redis

If you do not have Redis yet, you can install it with Docker:

```
docker run --name xiaozhi-esp32-server-redis -d -p 6379:6379 redis
```

## 3. Run manager-api

3.1 Install JDK 21 and set the JDK environment variables

3.2 Install Maven and set the Maven environment variables

3.3 Install the Java extensions in VS Code

3.4 Open the manager-api module in VS Code

Configure the database connection in `src/main/resources/application-dev.yml`:

```
spring:
  datasource:
    username: root
    password: 123456
```
Configure the Redis connection in `src/main/resources/application-dev.yml`:
```
spring:
    data:
      redis:
        host: localhost
        port: 6379
        password:
        database: 0
```

3.5 Run the main program

This is a Spring Boot project. To start it, open `AdminApplication.java` and run its `main` method.

```
Path:
src/main/java/xiaozhi/AdminApplication.java
```

When you see the following output, `manager-api` has started successfully.

```
2025-xx-xx 22:11:12.445 [main] INFO  c.a.d.s.b.a.DruidDataSourceAutoConfigure - Init DruidDataSource
2025-xx-xx 21:28:53.873 [main] INFO  xiaozhi.AdminApplication - Started AdminApplication in 16.057 seconds (process running for 17.941)
http://localhost:8002/xiaozhi/doc.html
```

## 4. Run manager-web

4.1 Install Node.js

4.2 Open the manager-web module in VS Code

In a terminal, go to the manager-web directory and run:

```
npm install
```
Then start it:
```
npm run serve
```

If your manager-api is not at `http://localhost:8002`, change the path in `main/manager-web/.env.development` during development.

Once it is running, open the console in your browser at http://127.0.0.1:8001 and register the first user. The first user is the super administrator, and all later users are regular users. Regular users can only bind devices and configure agents. The super administrator can manage models, users, parameters, and more.


**Important:** do the following after registering.

Log in to the console with the super administrator account. In the top menu, find `Models`, then click `Large Language Model` in the left sidebar. Find the first entry, `OpenAI`, and click `Edit`.
In the dialog, enter your [OpenAI API key](https://platform.openai.com/api-keys) into the `API key` field, then save. The account needs credits, which are separate from a ChatGPT subscription.

Then click `Visual Language Model` in the left sidebar and enter the same key for `OpenAI vision`. This is the only key you need: speech recognition runs on your own server, and the voice (Microsoft Edge TTS) needs no key.

## 5. Install the Python environment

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

# libopus and ffmpeg are in this channel
conda config --add channels conda-forge

conda install libopus -y
conda install ffmpeg -y

# When deploying on Linux, if you get an error about a missing library such as libiconv.so.2, install it with this command
conda install libiconv -y
```

Do not paste all of these commands in at once. Run them one step at a time, and check the output after each step to confirm that it succeeded.

## 6. Install the project dependencies

First download the project's source code. You can use the `git clone` command. If you are not familiar with `git clone`, do the following instead.

Open `https://github.com/juhgiyo/xiaozhi-esp32-server.git` in your browser.

On the page, find the green button labeled `Code`, click it, and you will see a `Download ZIP` button.

Click it to download the source archive. After extracting it on your computer, the folder may be named `xiaozhi-esp32-server-main`. Rename it to `xiaozhi-esp32-server`. Inside it, open the `main` folder and then the `xiaozhi-server` folder. Remember this `xiaozhi-server` directory.

```
# Keep using the conda environment
conda activate xiaozhi-esp32-server
# Go to your project root, then into main/xiaozhi-server
cd main/xiaozhi-server
pip install -r requirements.txt
```

### 7. Download the speech recognition model file

This project uses the `SenseVoiceSmall` model for speech-to-text by default. Because the model is large, it must be downloaded separately. After downloading, put the `model.pt` file in the `models/SenseVoiceSmall` directory. For example, run this in the `main/xiaozhi-server` directory:

```
curl -L -o models/SenseVoiceSmall/model.pt https://huggingface.co/FunAudioLLM/SenseVoiceSmall/resolve/main/model.pt
```

## 8. Configure the project files

Log in to the console with the super administrator account. In the top menu, find `Params Management`, then find the first entry in the list, whose parameter code is `server.secret`. Copy its `Parameter Value`.

A note on `server.secret`: this value is important because it lets our server connect to `manager-api`. `server.secret` is a key that is randomly generated each time the manager module is deployed from scratch.

If your `xiaozhi-server` directory does not contain a `data` directory, create one.
If there is no `.config.yaml` file in `data`, copy `config_from_api.yaml` from the `xiaozhi-server` directory to `data` and rename it to `.config.yaml`.

After copying the parameter value, open the `.config.yaml` file in the `data` directory under `xiaozhi-server`. At this point its contents should look like this:

```
manager-api:
  url: http://127.0.0.1:8002/xiaozhi
  secret: your-server.secret-value
```

Copy the `server.secret` value you just copied from the console into `secret` in the `.config.yaml` file.

The result should look like this:
```
manager-api:
  url: http://127.0.0.1:8002/xiaozhi
  secret: 12345678-xxxx-xxxx-xxxx-123456789000
```

## 9. Run the project

```
# Make sure you run this in the xiaozhi-server directory
conda activate xiaozhi-esp32-server
python app.py
```

If you see logs similar to the following, the project's service has started successfully.

```
25-02-23 12:01:09[core.websocket_server] - INFO - Server is running at ws://xxx.xx.xx.xx:8000/xiaozhi/v1/
25-02-23 12:01:09[core.websocket_server] - INFO - =======The address above is a WebSocket address. Do not open it in a browser=======
25-02-23 12:01:09[core.websocket_server] - INFO - To test the WebSocket, open main/test-voice/test_page.html
25-02-23 12:01:09[core.websocket_server] - INFO - =======================================================
```

Because you deployed all modules, you have two important endpoints.

OTA endpoint:
```
http://your-computer-LAN-ip:8002/xiaozhi/ota/
```

WebSocket endpoint:
```
ws://your-computer-LAN-ip:8000/xiaozhi/v1/
```

Be sure to enter both addresses in the console. They affect how WebSocket addresses are issued and whether automatic upgrades work.

1. Log in to the console with the super administrator account. In the top menu, find `Params Management`, find the parameter code `server.websocket`, and enter your WebSocket endpoint.

2. In the same place, find the parameter code `server.ota` and enter your OTA endpoint.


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
