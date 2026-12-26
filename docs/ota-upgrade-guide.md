# Automatic OTA Firmware Upgrades for Single-Module Deployments

This tutorial shows how to configure automatic OTA firmware upgrades in a **single-module deployment**, so that device firmware updates automatically.

If you already use the **full-module deployment**, ignore this tutorial.

## About this feature

In a single-module deployment, xiaozhi-server has built-in OTA firmware management that automatically detects the device version and sends upgrade firmware. The system matches and pushes the latest firmware version based on the device model and current version.

## Prerequisites

- You have completed a **single-module deployment** and xiaozhi-server is running
- The device can connect to the server normally

## Step 1: Prepare the firmware files

### 1. Create the firmware directory

Firmware files must be placed in the `data/bin/` directory. If it does not exist, create it manually:

```bash
mkdir -p data/bin
```

### 2. Firmware file naming rules

Firmware files must follow this naming format:

```
{device-model}_{version}.bin
```

**Naming rules:**
- `device-model`: The model name of the device, such as `lichuang-dev` or `bread-compact-wifi`
- `version`: The firmware version. It must start with a digit and may contain digits, letters, dots, underscores, and hyphens, such as `1.6.6` or `2.0.0`
- The file extension must be `.bin`

**Examples:**
```
bread-compact-wifi_1.6.6.bin
lichuang-dev_2.0.0.bin
```

### 3. Place the firmware file

Copy the prepared firmware file (.bin) to the `data/bin/` directory.

> **Important:** The bin file for upgrades is `xiaozhi.bin`, not the full firmware file `merged-binary.bin`!

```bash
cp xiaozhi.bin data/bin/device-model_version.bin
```

For example:
```bash
cp xiaozhi.bin data/bin/bread-compact-wifi_1.6.6.bin
```

## Step 2: Configure the public address (public deployments only)

**Note: This step applies only to single-module deployments on a public network.**

If your xiaozhi-server is deployed on a public network (using a public IP or domain name), you **must** configure `server.vision_explain`, because the OTA firmware download address uses its domain name and port.

If you deploy on a LAN, you can skip this step.

### Why is this setting needed?

In a single-module deployment, the system uses the domain name and port configured in `vision_explain` as the base address when generating firmware download addresses. If it is missing or wrong, the device cannot reach the download address.

### How to configure it

Open `data/.config.yaml`, find the `server` section, and set `vision_explain`:

```yaml
server:
  vision_explain: http://your-domain-or-ip:port/mcp/vision/explain
```

**Examples:**

LAN deployment (default):
```yaml
server:
  vision_explain: http://192.168.1.100:8003/mcp/vision/explain
```

Public domain deployment:
```yaml
server:
  vision_explain: http://yourdomain.com:8003/mcp/vision/explain
```

### Notes

- The domain name or IP must be reachable from the device
- With a Docker deployment, do not use an address internal to Docker (such as 127.0.0.1 or localhost)
- If you use an nginx reverse proxy, enter the external address and port, not the port this project runs on


## FAQ

### 1. The device does not receive firmware updates

**Possible causes and solutions:**

- Check that the firmware file name follows the rule: `{device-model}_{version}.bin`
- Check that the firmware file is in the `data/bin/` directory
- Check that the device model matches the model in the firmware file name
- Check that the firmware version is higher than the device's current version
- Check the server logs to confirm that the OTA request was processed normally

### 2. The device reports that the download address is unreachable

**Possible causes and solutions:**

- Check that the domain name or IP in `server.vision_explain` is correct
- Confirm that the port is correct (8003 by default)
- For a public deployment, make sure the device can reach the public address
- For a Docker deployment, make sure you are not using an internal address (127.0.0.1)
- Check that the firewall allows the port
- If you use an nginx reverse proxy, enter the external address and port, not the port this project runs on

### 3. How to check the device's current version

Check the OTA request logs, which show the version reported by the device:

```
[ota_handler] - Device AA:BB:CC:DD:EE:FF firmware is up to date: 1.6.6
```

### 4. The firmware file has no effect after being placed

The system caches for 30 seconds (by default). You can:
- Wait 30 seconds before having the device make an OTA request
- Restart the xiaozhi-server service
- Set `firmware_cache_ttl` to a shorter time
