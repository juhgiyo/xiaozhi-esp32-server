# RAGFlow Integration Guide

This tutorial has two parts:

- Part 1: How to deploy RAGFlow
- Part 2: How to configure the RAGFlow API in the console

If you are familiar with RAGFlow and have already deployed it, you can skip Part 1 and go straight to Part 2. If you would like guidance on deploying RAGFlow so that it shares the `mysql` and `redis` services with `xiaozhi-esp32-server` to save resources, start with Part 1.

# Part 1: How to deploy RAGFlow
## Step 1: Confirm that MySQL and Redis are available

RAGFlow depends on a `mysql` database. If you have already deployed the console, `mysql` is already installed and you can share it.

On the host machine, use the `telnet` command to check whether you can reach port `3306` of `mysql`:
``` shell
telnet 127.0.0.1 3306

telnet 127.0.0.1 6379
```
If you can reach ports `3306` and `6379`, ignore the rest of this step and go to step 2.

If you cannot, think back to how `mysql` was installed.

If you installed MySQL yourself with an installer, your `mysql` is network-isolated, and you need to solve access to port `3306` first.

If you installed `mysql` through this project's `docker-compose_all.yml`, find the `docker-compose_all.yml` file you used to create the database and change the following.

Before:
``` yaml
  xiaozhi-esp32-server-db:
    ...
    networks:
      - default
    expose:
      - "3306:3306"
  xiaozhi-esp32-server-redis:
    ...
    expose:
      - 6379
```

After:
``` yaml
  xiaozhi-esp32-server-db:
    ...
    networks:
      - default
    ports:
      - "3306:3306"
  xiaozhi-esp32-server-redis:
    ...
    ports:
      - "6379:6379"
```

Note that you are changing `expose` to `ports` under `xiaozhi-esp32-server-db` and `xiaozhi-esp32-server-redis`. You then need to restart. These commands restart MySQL:

``` shell
# Go to the folder containing docker-compose_all.yml. Mine is xiaozhi-server
cd xiaozhi-server
docker compose -f docker-compose_all.yml down
docker compose -f docker-compose_all.yml up -d
```

After it starts, use the `telnet` command on the host machine again to check whether you can reach port `3306` of `mysql`:
``` shell
telnet 127.0.0.1 3306

telnet 127.0.0.1 6379
```
It should now be reachable.

## Step 2: Create the database and user
If your host machine can reach the MySQL database, create a database named `rag_flow` and a user `rag_flow` with the password `infini_rag_flow`.

``` sql
-- Create the database
CREATE DATABASE IF NOT EXISTS rag_flow CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Create the user and grant privileges
CREATE USER IF NOT EXISTS 'rag_flow'@'%' IDENTIFIED BY 'infini_rag_flow';
GRANT ALL PRIVILEGES ON rag_flow.* TO 'rag_flow'@'%';

-- Reload privileges
FLUSH PRIVILEGES;
```

## Step 3: Download the RAGFlow project

Choose a folder on your computer for the RAGFlow project. For example, I use `/home/system/xiaozhi`.

You can use `git` to download the RAGFlow project to this folder. This tutorial uses version `v0.22.0`. Outside mainland China you can drop the `https://ghfast.top/` prefix.
```
git clone https://ghfast.top/https://github.com/infiniflow/ragflow.git
cd ragflow
git checkout v0.22.0
```
After downloading, go to the `docker` folder.
``` shell
cd docker
```
Edit the `docker-compose.yml` file in the `ragflow/docker` folder and remove the `depends_on` configuration from the `ragflow-cpu` and `ragflow-gpu` services, so that they no longer depend on the bundled `mysql`.

Before:
``` yaml
  ragflow-cpu:
    depends_on:
      mysql:
        condition: service_healthy
    profiles:
      - cpu
  ...
  ragflow-gpu:
    depends_on:
      mysql:
        condition: service_healthy
    profiles:
      - gpu
```
After:
``` yaml
  ragflow-cpu:
    profiles:
      - cpu
  ...
  ragflow-gpu:
    profiles:
      - gpu
```

Next, edit the `docker-compose-base.yml` file in the `ragflow/docker` folder and remove the `mysql` and `redis` configuration.

For example, before:
``` yaml
services:
  minio:
    image: quay.io/minio/minio:RELEASE.2025-06-13T11-33-47Z
    ...
  mysql:
    image: mysql:8.0
    ...
  redis:
    image: redis:6.2-alpine
    ...
```

After:
``` yaml
services:
  minio:
    image: quay.io/minio/minio:RELEASE.2025-06-13T11-33-47Z
    ...
```
## Step 4: Modify the environment variables

Edit the `.env` file in the `ragflow/docker` folder. Find each of the settings below and change them one by one.

> **Important:** 60% of people overlook the `MYSQL_USER` setting when editing `.env`, which prevents RAGFlow from starting. If your `.env` file has no `MYSQL_USER` setting, add it!

``` env
# Port settings
SVR_WEB_HTTP_PORT=8008           # HTTP port
SVR_WEB_HTTPS_PORT=8009          # HTTPS port
# MySQL configuration - change to your local MySQL information
MYSQL_HOST=host.docker.internal  # Use host.docker.internal so the container can reach services on the host
MYSQL_PORT=3306                  # Local MySQL port
MYSQL_USER=rag_flow              # The username created above. Add this setting if it is missing
MYSQL_PASSWORD=infini_rag_flow   # The password set above
MYSQL_DBNAME=rag_flow            # Database name

# Redis configuration - change to your local Redis information
REDIS_HOST=host.docker.internal  # Use host.docker.internal so the container can reach services on the host
REDIS_PORT=6379                  # Local Redis port
REDIS_PASSWORD=                  # Leave it like this if your Redis has no password. Otherwise enter the password
```

Note: if your Redis has no password, you also need to edit `service_conf.yaml.template` in the `ragflow/docker` folder and replace `infini_rag_flow` with an empty string.

Before:
``` shell
redis:
  db: 1
  password: '${REDIS_PASSWORD:-infini_rag_flow}'
  host: '${REDIS_HOST:-redis}:6379'
```
After:
``` shell
redis:
  db: 1
  password: '${REDIS_PASSWORD:-}'
  host: '${REDIS_HOST:-redis}:6379'
```

## Step 5: Start the RAGFlow service
Run:
``` shell
docker-compose -f docker-compose.yml up -d
```
After it succeeds, use `docker logs -n 20 -f docker-ragflow-cpu-1` to view the logs of the `docker-ragflow-cpu-1` service.

If there are no errors in the logs, the RAGFlow service has started successfully.

## Step 6: Register an account
Open `http://127.0.0.1:8008` in your browser, click `Sign Up`, and register an account.

After registering, click `Sign In` to log in to RAGFlow. If you want to turn off registration so that other people cannot create accounts, set `REGISTER_ENABLED` to `0` in the `.env` file in the `ragflow/docker` folder.

``` dotenv
REGISTER_ENABLED=0
```
After changing it, restart the RAGFlow service.
``` shell
docker-compose -f docker-compose.yml down
docker-compose -f docker-compose.yml up -d
```

## Step 7: Configure the models for the RAGFlow service
Open `http://127.0.0.1:8008` in your browser, click `Sign In`, and log in to RAGFlow. Click your avatar in the upper right corner to open the settings page.
First, click `Model providers` in the left navigation bar to open the model configuration page. Under the `Available models` search box on the right, select `LLM`, choose your model provider from the list, click `Add`, and enter your key.
Then select `TEXT EMBEDDING`, choose your model provider from the list, click `Add`, and enter your key.
Finally, refresh the page, and under `Set default models` choose the models you use for LLM and Embedding. Confirm that your key has the corresponding service activated. For example, if the embedding model you use comes from a certain provider, check that provider's website to see whether you need to buy a resource package to use it.


# Part 2: Configure the RAGFlow service

## Step 1: Log in to RAGFlow
Open `http://127.0.0.1:8008` in your browser, click `Sign In`, and log in to RAGFlow.

Click your avatar in the upper right corner to open the settings page. In the left navigation bar, click `API`, then click the "API Key" button. A dialog appears.

In the dialog, click the "Create new Key" button to generate an API key. Copy it. You will need it shortly.

## Step 2: Configure it in the console
Make sure your console version is `0.8.7` or later. Log in to the console with the super administrator account.

First, enable the knowledge base feature. In the top navigation bar, click `More` and choose `System Feature Management` from the drop-down menu. Select the knowledge base feature on the page and click `Save Configuration`. `Knowledge` then appears in the navigation bar.

In the top navigation bar, click `Models`, then click `RAG` in the left navigation bar. Find `RAG_RAGFlow` in the list and click the `Edit` button.

In the service address field, enter `http://<LAN IP of your RAGFlow service>:8008`. For example, if the LAN IP of my RAGFlow service is `192.168.1.100`, I enter `http://192.168.1.100:8008`.

In the API key field, enter the `API Key` you copied earlier.

Finally, click the save button.

## Step 3: Create a knowledge base
Log in to the console with the super administrator account. In the top navigation bar, click `Knowledge`, then click the `Add` button at the lower left of the list. Enter a name and description for the knowledge base and click save.

To help the large language model understand and retrieve from the knowledge base, give it a meaningful name and description. For example, for a knowledge base about your company, the name could be `Company introduction` and the description could be `Information about the company, such as basic facts, services, contact numbers, and address.`

After saving, the knowledge base appears in the list. Click its `View` button to open the details page.

On the details page, click the `Add` button at the lower left to upload documents to the knowledge base.

After uploading, the documents appear on the details page. Click a document's `Parse` button to parse it.

Once parsing is complete, you can view the resulting chunks. On the details page, click the `Retrieval Test` button to test the knowledge base's retrieval.

## Step 4: Let Xiaozhi use the RAGFlow knowledge base
Log in to the console. In the top navigation bar, click `Agents`, find the agent you want to configure, and click the `Config Role` button.

Next to intent recognition, click the `Edit Functions` button. In the dialog that opens, select the knowledge base you want to add, then save.
