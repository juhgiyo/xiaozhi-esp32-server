# Voiceprint Recognition Guide

This tutorial has 3 parts:
- 1. How to deploy the voiceprint recognition service
- 2. How to configure voiceprint recognition in a full-module deployment
- 3. How to configure voiceprint recognition in the simplest deployment

# 1. How to deploy the voiceprint recognition service

## Step 1: Download the source code of the voiceprint recognition project

Open the [voiceprint recognition project](https://github.com/xinnan-tech/voiceprint-api) in your browser.

On the page, find the green button labeled `Code`, click it, and you will see a `Download ZIP` button.

Click it to download the source archive. After extracting it on your computer, the folder may be named `voiceprint-api-main`.
Rename it to `voiceprint-api`.

## Step 2: Confirm that MySQL is reachable

Voiceprint recognition depends on a `mysql` database. If you have already deployed the console, `mysql` is already installed and you can share it.

On the host machine, use the `telnet` command to check whether you can reach port `3306` of `mysql`:
```
telnet 127.0.0.1 3306
```
If you can reach port 3306, ignore the rest of this step and go to step 3.

If you cannot, think back to how `mysql` was installed.

If you installed MySQL yourself with an installer, your `mysql` is network-isolated, and you need to solve access to port `3306` first.

If you installed `mysql` through this project's `docker-compose_all.yml`, find the `docker-compose_all.yml` file you used to create the database and change the following.

Before:
```
  xiaozhi-esp32-server-db:
    ...
    networks:
      - default
    expose:
      - 3306
```

After:
```
  xiaozhi-esp32-server-db:
    ...
    networks:
      - default
    ports:
      - "3306:3306"
```

Note that you are changing `expose` to `ports` under `xiaozhi-esp32-server-db`. You then need to restart. These commands restart MySQL:

```
# Go to the folder containing docker-compose_all.yml. Mine is xiaozhi-server
cd xiaozhi-server
docker compose -f docker-compose_all.yml down
docker compose -f docker-compose_all.yml up -d
```
The database service `xiaozhi-esp32-server-db` is in `docker-compose_all.yml`. The minimal `docker-compose.yml` contains only the server itself, so both commands use `docker-compose_all.yml`.

After it starts, use the `telnet` command on the host machine again to check whether you can reach port `3306` of `mysql`:
```
telnet 127.0.0.1 3306
```
It should now be reachable.

## Step 3: Create the database and table
If your host machine can reach the MySQL database, create a database named `voiceprint_db` and a `voiceprints` table.

```
CREATE DATABASE voiceprint_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE voiceprint_db;

CREATE TABLE voiceprints (
    id INT AUTO_INCREMENT PRIMARY KEY,
    speaker_id VARCHAR(255) NOT NULL UNIQUE,
    feature_vector LONGBLOB NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_speaker_id (speaker_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

## Step 4: Configure the database connection

Go to the `voiceprint-api` folder and create a folder named `data`.

Copy `voiceprint.yaml` from the root of `voiceprint-api` to the `data` folder and rename it to `.voiceprint.yaml`.

Next, configure the database connection in `.voiceprint.yaml`.

```
mysql:
  host: "127.0.0.1"
  port: 3306
  user: "root"
  password: "your_password"
  database: "voiceprint_db"
```

> **Important:** Because your voiceprint recognition service is deployed with Docker, `host` must be the **LAN IP of the machine where MySQL is running**.

## Step 5: Start the program
This is a very simple project, and we recommend running it with Docker. If you do not want to use Docker, see [this page](https://github.com/xinnan-tech/voiceprint-api/blob/main/README.md) to run it from source. Here is how to run it with Docker:

```
# Go to the root directory of the project source
cd voiceprint-api

# Clear the cache
docker compose -f docker-compose.yml down
docker stop voiceprint-api
docker rm voiceprint-api
docker rmi ghcr.nju.edu.cn/xinnan-tech/voiceprint-api:latest

# Start the Docker container
docker compose -f docker-compose.yml up -d
# View the logs
docker logs -f voiceprint-api
```

The logs then show output similar to this. voiceprint-api is a separate project that logs in Chinese; `声纹接口地址` is the **voiceprint API address**.
```
250711 INFO-🚀 开始: 生产环境服务启动（Uvicorn），监听地址: 0.0.0.0:8005
250711 INFO-============================================================
250711 INFO-声纹接口地址: http://127.0.0.1:8005/voiceprint/health?key=abcd
250711 INFO-============================================================
```

Copy the voiceprint API address.

> **Important:** Because you deployed with Docker, do not use the address above directly!

First paste the address into a draft. You need to know your computer's LAN IP. For example, my computer's LAN IP is `192.168.1.25`, so
my original address
```
http://127.0.0.1:8005/voiceprint/health?key=abcd

```
becomes
```
http://192.168.1.25:8005/voiceprint/health?key=abcd
```

Then open the voiceprint API address directly in your browser. If the browser shows something like this, it is working.
```
{"total_voiceprints":0,"status":"healthy"}
```

Keep the modified voiceprint API address. You need it in the next step.

# 2. How to configure voiceprint recognition in a full-module deployment

## Step 1: Configure the API
First, enable the voiceprint recognition feature. In the console, click `More` at the top and choose `System Feature Management` from the drop-down menu. Select `Voiceprint Recognition` on the page and click `Save Configuration`. The `Voiceprint` button then appears on agent cards.

If you use the full-module deployment, log in to the console with the administrator account, click `More` at the top, and choose `Params Management`.

Search for the parameter `server.voice_print`. Its value should currently be `null`.
Click the edit button, paste the voiceprint API address from the previous step into `Parameter Value`, and save.

The similarity threshold is a separate system parameter, `server.voiceprint_similarity_threshold` (default 0.4, range 0.0-1.0, higher is stricter). To adjust it, change it on the same `Params Management` page.

If it saves successfully, everything is working, and you can go to the agent to see the result. If not, the console cannot reach the voiceprint service, most likely because of a network firewall or an incorrect LAN IP.

## Step 2: Set the agent's memory mode

In your agent's role configuration, set memory to `Local short-term memory (summarized)`, and be sure to enable `Text & Voice` reporting.

## Step 3: Chat with your agent

Power on your device and chat with it at a normal speed and tone.

## Step 4: Set up voiceprints

In the console, on the `Agents` page, click the `Voiceprint` button on the agent's panel. There is an `Add` button at the bottom, which lets you register a voiceprint from something a person said.
In the dialog, we recommend filling in the `Description` field. It can be the person's occupation, personality, or hobbies, which helps the agent understand the speaker.

## Step 5: Verify that it works

Power on your device and ask it, "Do you know who I am?" If it can answer, voiceprint recognition is working.

# 3. How to configure voiceprint recognition in the simplest deployment

## Step 1: Configure the API
Open `xiaozhi-server/data/.config.yaml` (create it if it does not exist), then add or change the following:

```
# Voiceprint recognition configuration
voiceprint:
  # Voiceprint API address
  url: your-voiceprint-api-address
  # Speaker configuration: speaker_id,name,description
  speakers:
    - "test1,Zhang San,Zhang San is a programmer"
    - "test2,Li Si,Li Si is a product manager"
    - "test3,Wang Wu,Wang Wu is a designer"
  # Similarity threshold for voiceprint recognition, range 0.0-1.0, default 0.4
  # Higher values are stricter: fewer false matches, but possibly more rejections
  similarity_threshold: 0.4
```

Paste the voiceprint API address from the previous step into `url`, then save.

Add entries to `speakers` as needed. Note the `speaker_id`, because you need it later when registering voiceprints.

## Step 2: Register voiceprints
If the voiceprint service is running, you can view the API documentation at `http://localhost:8005/voiceprint/docs` in your local browser. This section only explains how to use the API for registering voiceprints.

The API address for registering voiceprints is `http://localhost:8005/voiceprint/register`, and the request method is POST.

The request header must include Bearer Token authentication. The token is the part after `?key=` in the voiceprint API address. For example, if my voiceprint API address is `http://127.0.0.1:8005/voiceprint/health?key=abcd`, my token is `abcd`.

The request body contains the speaker ID (speaker_id) and a WAV audio file (file). For example:

```
curl -X POST \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "speaker_id=your_speaker_id_here" \
  -F "file=@/path/to/your/file" \
  http://localhost:8005/voiceprint/register
```

`file` is an audio file of the speaker talking, and `speaker_id` must match the `speaker_id` configured in step 1. For example, to register Zhang San's voiceprint, whose `speaker_id` in `.config.yaml` is `test1`, set `speaker_id` to `test1` in the request body and `file` to an audio file of Zhang San speaking.

## Step 3: Start the services

Start the Xiaozhi server and the voiceprint service, and voiceprint recognition is ready to use.
