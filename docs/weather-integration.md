# Weather Plugin Guide

## Overview

The weather plugin `get_weather` is one of the core features of the Xiaozhi ESP32 voice assistant. It lets you ask about the weather across China by voice. The plugin uses the QWeather (和风天气) API to provide current weather and a 7-day forecast.

## The repository no longer includes credentials

In a single-module deployment, weather credentials are read from `plugins.get_weather` in the server configuration. This section is empty in the repository template `main/xiaozhi-server/config.yaml`, so you need to apply for your own credentials and enter them. If the plugin cannot read `api_key` or `api_host`, it tells you that they are not configured. It does not fall back to a shared account.

Old database migration scripts in the repository (in manager-api's changelog directory) still contain an old key that has **expired**. Do not use it, and do not copy it into your configuration. Those scripts have already been run on live databases, and changing them would cause checksum mismatches when existing databases start up, so they are left as they are.

When creating the credentials, select all three permissions. If you miss one, the corresponding data is unavailable:

| Permission | What it is for |
| --- | --- |
| GeoAPI city lookup (`GeoAPI 城市查询`) | Converts a place name to a city ID |
| Current weather (`实时天气`) | Current temperature, wind, humidity, and so on |
| 7-day forecast (`7 天天气预报`) | The forecast for the coming days |

If you miss one or two of the three, the JSON API cannot return complete data, and the plugin falls back to scraping the web page, which shows less information than the API.

## API Key application guide

### 1. Register a QWeather account

1. Go to the [QWeather console](https://console.qweather.com/)
2. Register an account and verify your email address
3. Log in to the console

### 2. Create an application and get an API key

1. In the console, click ["Project Management"](https://console.qweather.com/project?lang=zh) (`项目管理`) on the right → "Create Project" (`创建项目`)
2. Fill in the project information:
   - **Project name**: for example, "Xiaozhi Voice Assistant"
3. Click save
4. After the project is created, click "Create Credential" (`创建凭据`) in the project
5. Fill in the credential information:
    - **Credential name**: for example, "Xiaozhi Voice Assistant"
    - **Authentication method**: choose "API Key"
6. Click save
7. Copy the `API Key` from the credential. This is the first key piece of configuration

### 3. Get the API Host

1. In the console, click ["Settings"](https://console.qweather.com/setting?lang=zh) (`设置`) → "API Host"
2. Find the dedicated `API Host` address assigned to you. This is the second key piece of configuration

These steps give you two important pieces of configuration: the `API Key` and the `API Host`.

## Configuration (choose one method)

### Method 1: If you use the console deployment (recommended)

1. Log in to the console
2. Open the "Role Configuration" page
3. Choose the agent to configure
4. Click the "Edit Functions" button
5. In the parameter configuration area on the right, find the "Weather query" (`天气查询`) plugin
6. Select "Weather query"
7. Enter the `API Key` you copied in the weather plugin API key field (`天气插件 API 密钥`)
8. Enter the `API Host` you copied in the developer API Host field (`开发者 API Host`)
9. Save the configuration, then save the agent configuration

In the console, the API key and API Host plugin parameters are empty by default. Early versions of the repository had a built-in QWeather credential that has since expired, and a database migration script cleared it. Apply for your own by following the [API Key application guide](#api-key-application-guide) in this document, then enter it. The parentheses after each field name show where to apply.

The script clears only the credential built into the repository (by comparing a fingerprint of the old value). Credentials you entered yourself are kept. To change them later, edit the parameter form in the console under **Role Configuration → Edit Functions → Weather query** and save. See the last section for what the cleanup covers.

### Method 2: If you deploy only the single-module xiaozhi-server

Configure it in `data/.config.yaml`:

1. Enter the `API Key` you copied in `api_key`
2. Enter the `API Host` you copied in `api_host`
3. Enter your city in `default_location`, for example `广州` (Guangzhou)

```yaml
plugins:
  get_weather:
    api_key: "your-qweather-api-key"
    api_host: "your-qweather-api-host"
    default_location: "your-default-city"
```

## How far the built-in credentials were cleaned up in the console

Early versions stored a QWeather API key and an API Host in the default field values of the "Weather query" (`天气查询`) row of the model provider table. The role configuration form was prefilled with these defaults, so leaving them unchanged meant using the repository's credentials. That key has expired, and the repository should not ship credentials anyway. The database migration script (`202612241140.sql`) clears values that still match the old built-in ones, in three places:

- The default field values in the model provider row: entries still set to the old built-in value are cleared, and the field names are changed to text that includes where to apply
- Parameters of existing agents that are still set to the old built-in value: cleared
- Two rows that may be left over in the system parameters from early versions: cleared if still set to the old built-in value (these rows do not exist in a normal installation)

The script does not store the credentials in plain text. It stores only SHA-256 fingerprints of the old values and compares them at run time with `SHA2(value, 256)`. Credentials that an administrator applied for have different values and fingerprints, so they are not cleared. If an administrator changed the default values in that row, old built-in values in early agents are still recognized, so there is no blind spot there. The two parameters are checked independently, so deleting one field does not affect the other. The script can be run repeatedly.

The old credentials remain in plain text in two historical migration scripts, `202504112058.sql` and `202505142037.sql`. Changing them would cause checksum mismatches when existing databases start up, so they are left as they are. That key has expired. Do not use it or copy it into your configuration.
