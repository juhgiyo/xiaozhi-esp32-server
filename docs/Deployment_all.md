# Data flow diagram
![Data flow diagram](../docs/images/deploy2.png)
# Option 1: Docker, all modules
Since version `0.8.2`, the Docker images published by this project support only the `x86` architecture. To deploy on an `arm64` CPU, build an `arm64` image locally by following [this tutorial](docker-build.md).

> Throughout these docs, "Xiage" is the creator of the [xiaozhi-esp32](https://github.com/78/xiaozhi-esp32) firmware, and "the console" is this project's web management interface (`manager-web`). Some model and plugin names in the console come from the database and are still shown in Chinese, so the Chinese name is given in parentheses where you need to find it on screen.

## 1. Install Docker

If Docker is not installed on your computer yet, follow this tutorial: [Installing Docker](https://www.runoob.com/docker/ubuntu-docker-install.html)

There are two ways to install all modules with Docker. You can [use the one-click script](./Deployment_all.md#11-one-click-script) (by [@VanillaNahida](https://github.com/VanillaNahida)), which downloads the required files and configuration for you, or use [manual deployment](./Deployment_all.md#12-manual-deployment) to set everything up from scratch.



### 1.1 One-click script
This is the easy way to deploy. You can follow the [video tutorial](https://www.bilibili.com/video/BV17bbvzHExd/) or the written steps below:
> [!NOTE]  
> One-click deployment currently supports only Ubuntu servers. It has not been tried on other systems and may behave unexpectedly.

Connect to the server with an SSH tool and run this script with root privileges:
```bash
sudo bash -c "$(wget -qO- https://ghfast.top/https://raw.githubusercontent.com/xinnan-tech/xiaozhi-esp32-server/main/docker-setup.sh)"
```

The script automatically does the following:
> 1. Installs Docker
> 2. Configures the image registry mirror
> 3. Downloads/pulls the images
> 4. Downloads the speech recognition model file
> 5. Guides you through configuring the server
>

When it finishes and you have completed the basic configuration, do the three important things described in [4. Run the program](#4-run-the-program) and [5. Restart xiaozhi-esp32-server](#5-restart-xiaozhi-esp32-server). Once all three are configured, the system is ready to use.

### 1.2 Manual deployment

#### 1.2.1 Create the directories

After installing Docker, choose a directory for this project's configuration files. For example, create a new folder named `xiaozhi-server`.

Inside `xiaozhi-server`, create a `data` folder and a `models` folder. Inside `models`, create a `SenseVoiceSmall` folder.

The final directory structure looks like this:

```
xiaozhi-server
  ├─ data
  ├─ models
     ├─ SenseVoiceSmall
```

#### 1.2.2 Download the speech recognition model file

This project uses the `SenseVoiceSmall` model for speech-to-text by default. Because the model is large, it must be downloaded separately. After downloading, put the `model.pt` file in the `models/SenseVoiceSmall` directory. Choose either of the two download sources below.

- Source 1: Download [SenseVoiceSmall](https://modelscope.cn/models/iic/SenseVoiceSmall/resolve/master/model.pt) from Alibaba ModelScope
- Source 2: Download [SenseVoiceSmall](https://pan.baidu.com/share/init?surl=QlgM58FHhYv1tFnUT_A8Sg&pwd=qvna) from Baidu Netdisk, extraction code: `qvna`

#### 1.2.3 Download the configuration files

You need to download two configuration files from the project repository: `docker-compose_all.yml` and `config_from_api.yaml`.

##### 1.2.3.1 Download docker-compose_all.yml

Open [this link](../main/xiaozhi-server/docker-compose_all.yml) in your browser.

On the right side of the page, find the `RAW` button. Next to it is a download icon. Click it to download the `docker-compose_all.yml` file, and save the file in your `xiaozhi-server` folder.

Or download it directly by running `wget https://raw.githubusercontent.com/xinnan-tech/xiaozhi-esp32-server/refs/heads/main/main/xiaozhi-server/docker-compose_all.yml`.

Then come back to this tutorial and continue.

##### 1.2.3.2 Download config_from_api.yaml

Open [this link](../main/xiaozhi-server/config_from_api.yaml) in your browser.

On the right side of the page, find the `RAW` button. Next to it is a download icon. Click it to download the `config_from_api.yaml` file. Save it in the `data` folder under `xiaozhi-server`, then rename `config_from_api.yaml` to `.config.yaml`.

Or download it directly by running `wget https://raw.githubusercontent.com/xinnan-tech/xiaozhi-esp32-server/refs/heads/main/main/xiaozhi-server/config_from_api.yaml`.

After downloading the configuration files, confirm that the contents of `xiaozhi-server` look like this:

```
xiaozhi-server
  ├─ docker-compose_all.yml
  ├─ data
    ├─ .config.yaml
  ├─ models
     ├─ SenseVoiceSmall
       ├─ model.pt
```

If your directory structure matches, continue. If not, go back and check whether you missed a step.

## 2. Back up your data

If you have already run the console successfully and it holds your keys, copy the important data out of the console first. The upgrade may overwrite existing data.

## 3. Remove old images and containers
Open a terminal or command line tool, go to your `xiaozhi-server` directory, and run:

```
docker compose -f docker-compose_all.yml down

docker stop xiaozhi-esp32-server
docker rm xiaozhi-esp32-server

docker stop xiaozhi-esp32-server-web
docker rm xiaozhi-esp32-server-web

docker stop xiaozhi-esp32-server-db
docker rm xiaozhi-esp32-server-db

docker stop xiaozhi-esp32-server-redis
docker rm xiaozhi-esp32-server-redis

docker rmi ghcr.nju.edu.cn/xinnan-tech/xiaozhi-esp32-server:server_latest
docker rmi ghcr.nju.edu.cn/xinnan-tech/xiaozhi-esp32-server:web_latest
```

## 4. Run the program
Run this command to start the new containers:

```
docker compose -f docker-compose_all.yml up -d
```

Then run this command to view the logs:

```
docker logs -f xiaozhi-esp32-server-web
```

When you see the following output, the console has started successfully.

```
2025-xx-xx 22:11:12.445 [main] INFO  c.a.d.s.b.a.DruidDataSourceAutoConfigure - Init DruidDataSource
2025-xx-xx 21:28:53.873 [main] INFO  xiaozhi.AdminApplication - Started AdminApplication in 16.057 seconds (process running for 17.941)
http://localhost:8002/xiaozhi/doc.html
```

Note that only the console is running at this point. If `xiaozhi-esp32-server` on port 8000 reports errors, ignore them for now.

Open the console in your browser at http://127.0.0.1:8002 and register the first user. The first user is the super administrator, and all later users are regular users. Regular users can only bind devices and configure agents. The super administrator can manage models, users, parameters, and more.

Next, there are three important things to do:

### Important thing 1

Log in to the console with the super administrator account. In the top menu, find `Params Management`, then find the first entry in the list, whose parameter code is `server.secret`. Copy its `Parameter Value`.

A note on `server.secret`: this value is important because it lets our server connect to `manager-api`. `server.secret` is a key that is randomly generated each time the manager module is deployed from scratch.

After copying the parameter value, open the `.config.yaml` file in the `data` directory under `xiaozhi-server`. At this point its contents should look like this:

```
manager-api:
  url:  http://127.0.0.1:8002/xiaozhi
  secret: your-server.secret-value
```
1. Copy the `server.secret` value you just copied from the console into `secret` in the `.config.yaml` file.

2. **Because you deployed with Docker, change `url` to `http://xiaozhi-esp32-server-web:8002/xiaozhi`.** Do not skip this step.

The result should look like this:
```
manager-api:
  url: http://xiaozhi-esp32-server-web:8002/xiaozhi
  secret: 12345678-xxxx-xxxx-xxxx-123456789000
```

Save the file, then continue to the second important thing.

### Important thing 2

Log in to the console with the super administrator account. In the top menu, find `Models`, then click `Large Language Model` in the left sidebar. Find the first entry, `OpenAI`, and click `Edit`.
In the dialog, enter your [OpenAI API key](https://platform.openai.com/api-keys) into the `API key` field, then save. The account needs credits, which are separate from a ChatGPT subscription.

Then click `Visual Language Model` in the left sidebar and enter the same key for `OpenAI vision`. This is the only key you need: speech recognition runs on your own server, and the voice (Microsoft Edge TTS) needs no key.

## 5. Restart xiaozhi-esp32-server

Open a terminal or command line tool and enter:
```
docker restart xiaozhi-esp32-server
docker logs -f xiaozhi-esp32-server
```
If you see logs similar to the following, the server has started successfully.

```
25-02-23 12:01:09[core.websocket_server] - INFO - WebSocket address:      ws://xxx.xx.xx.xx:8000/xiaozhi/v1/
25-02-23 12:01:09[core.websocket_server] - INFO - =======The address above is a WebSocket address. Do not open it in a browser=======
25-02-23 12:01:09[core.websocket_server] - INFO - To test the WebSocket, open main/test-voice/test_page.html
25-02-23 12:01:09[core.websocket_server] - INFO - =======================================================
```

Because you deployed all modules, there are two important endpoints that need to be written to the ESP32.

OTA endpoint:
```
http://your-host-LAN-ip:8002/xiaozhi/ota/
```

WebSocket endpoint:
```
ws://your-host-ip:8000/xiaozhi/v1/
```

### Important thing 3

Log in to the console with the super administrator account. In the top menu, find `Params Management`, find the parameter code `server.websocket`, and enter your WebSocket endpoint.

In the same place, find the parameter code `server.ota` and enter your OTA endpoint.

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
docker run --name xiaozhi-esp32-server-db -e MYSQL_ROOT_PASSWORD=123456 -p 3306:3306 -e MYSQL_DATABASE=xiaozhi_esp32_server -e MYSQL_INITDB_ARGS="--character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci" -e TZ=Asia/Shanghai -d mysql:latest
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

## 6. Install the project dependencies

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

### 7. Download the speech recognition model file

This project uses the `SenseVoiceSmall` model for speech-to-text by default. Because the model is large, it must be downloaded separately. After downloading, put the `model.pt` file in the `models/SenseVoiceSmall` directory. Choose either of the two download sources below.

- Source 1: Download [SenseVoiceSmall](https://modelscope.cn/models/iic/SenseVoiceSmall/resolve/master/model.pt) from Alibaba ModelScope
- Source 2: Download [SenseVoiceSmall](https://pan.baidu.com/share/init?surl=QlgM58FHhYv1tFnUT_A8Sg&pwd=qvna) from Baidu Netdisk, extraction code: `qvna`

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
