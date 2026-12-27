# Building Docker Images Locally

The Docker setup always builds the images from the code in this repository. After you change the code, build and start them again with one command, in the root of the project:

```bash
./docker-setup.sh
```

For the installation without the console, run this in `main/xiaozhi-server`:

```bash
docker compose up -d --build
```

## Build only one image

This is faster while you work on one part. Run it in `main/xiaozhi-server`:

```bash
# The Python server
docker compose -f docker-compose_all.yml up -d --build --no-deps xiaozhi-esp32-server

# The console (manager-web and manager-api)
docker compose -f docker-compose_all.yml up -d --build --no-deps xiaozhi-esp32-server-web
```

## Check the logs

```bash
docker logs -f -n 50 xiaozhi-esp32-server
docker logs -f -n 50 xiaozhi-esp32-server-web
```

## Publish the images

You need this only to run the images on another computer without the code. The `Docker Image CI` workflow on GitHub builds both images for `amd64` and `arm64` and pushes them to the GitHub registry of your repository. It runs when you push a version tag, such as `v1.0.0`, or when you start it by hand.
