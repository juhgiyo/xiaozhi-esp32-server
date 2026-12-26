# Device-to-Device Calling Plugin Guide

## Overview

Device calling lets two configured devices communicate in both directions over voice/data channels. When device A calls device B, the system works as follows:

```
Device A → Authorization check → MQTT gateway → Remote wakeup of device B → Connection established → Call established
```
## Requirements
1. You need at least two devices, and each must be an `ESP32-S3`, because only the `ESP32-S3` supports remote wakeup.
2. Your devices should have `two microphones`. If a device has only `one microphone` and you just want to try the feature, it will work, but the audio will be very choppy.
3. You must deploy this project with the [full-module deployment](Deployment_all.md), because you need the console to manage device permissions and communication.
4. You must install and configure a version of the [MQTT gateway service](mqtt-gateway-integration.md) from after `May 27, 2026`. If you have already deployed the MQTT gateway, confirm that its code is from after `May 27, 2026`.

These are hard requirements for this feature. The details follow.

## Configuration steps

### Step 1: Enable the address book

1. Confirm that your console version is `0.9.4` or later.
2. Log in to the console
3. Open **System Feature Management**
4. Select **Address Book** in the feature list on the left
5. Click **Save Configuration** to confirm

### Step 2: Configure call permissions between devices

1. Click **Address Book** in the console's top menu
2. Under the agent on the left, select your device A from the device list (you can search by MAC address or remark)
3. In the details panel on the right, find the name setting for the target device B, for example **"Xiao Wang"**
4. Select the **Device Call Permission** checkbox for device B
5. Click **Save Permissions**

**About two-way authorization:** For device A and device B to call each other, you must configure permission for the other device on both sides. For example:

- Select device B in device A's configuration → device A can call device B
- Select device A in device B's configuration → device B can call device A

### Step 3: Add the calling tool to the agent

1. Click **Agents** in the console's top menu
2. Click **Config Role** on the agent whose device contacts you just configured
3. In the details panel on the right, click **Edit Functions**
4. Select the **Device-to-device call** (`设备呼叫设备`) tool
5. Click **Save Configuration** to confirm
6. Click **Save Configuration** again on the outer page, then restart the device

### Step 4: Add the remote wakeup tool to the firmware

1. Add the remote wakeup MCP tool on top of the [xiaozhi-esp32](https://github.com/78/xiaozhi-esp32) code. Versions 2.1.0 to 2.2.6 (the May 29, 2026 version) are supported.
2. Add the remote wakeup function declaration to application.h
    ```cpp
    void RemoteWakeup(const std::string& reason);
    ```
3. Add the remote wakeup function to application.cc
    ```cpp
    void Application::RemoteWakeup(const std::string& reason){
        if (!protocol_) {
            return;
        }

        auto state = GetDeviceState();
        
        if (state == kDeviceStateIdle) {
            audio_service_.EncodeWakeWord();

            if (!protocol_->IsAudioChannelOpened()) {
                SetDeviceState(kDeviceStateConnecting);
                if (!protocol_->OpenAudioChannel()) {
                    audio_service_.EnableWakeWordDetection(true);
                    return;
                }
            }
            std::string wake_word = reason;
    #if CONFIG_USE_AFE_WAKE_WORD || CONFIG_USE_CUSTOM_WAKE_WORD
            // Encode and send the wake word data to the server
            while (auto packet = audio_service_.PopWakeWordPacket()) {
                protocol_->SendAudio(std::move(packet));
            }
            // Set the chat state to wake word detected
            protocol_->SendWakeWordDetected(wake_word);
            SetListeningMode(aec_mode_ == kAecOff ? kListeningModeAutoStop : kListeningModeRealtime);
    #else
            // Set flag to play popup sound after state changes to listening
            // (PlaySound here would be cleared by ResetDecoder in EnableVoiceProcessing)
            play_popup_on_listening_ = true;
            SetListeningMode(aec_mode_ == kAecOff ? kListeningModeAutoStop : kListeningModeRealtime);
    #endif
        } else if (state == kDeviceStateSpeaking) {
            AbortSpeaking(kAbortReasonWakeWordDetected);
            SetDeviceState(kDeviceStateIdle);
        } else if (state == kDeviceStateActivating) {
            SetDeviceState(kDeviceStateIdle);
        }
    }
    ```
4. Add the remote wakeup tool to mcp_server.cc
    ```cpp
    AddUserOnlyTool("self.remote_wakeup", "Remote wakeup function with configurable parameters",
        PropertyList({
            Property("reason", kPropertyTypeString, "Wakeup reason"),
        }),
        [this](const PropertyList& properties) -> ReturnValue {
            std::string reason = properties["reason"].value<std::string>();
            ESP_LOGI(TAG, "Wakeup reason=%s", reason.c_str());
            auto& app = Application::GetInstance();
            app.RemoteWakeup(reason);
            return true;
    ```
5. Compile and flash the firmware by following the [firmware build and flashing guide](firmware-build.md)
6. **Important:** Whether your device has one microphone or two, be sure to enable the AEC feature when compiling!

### Step 5: Configure the MQTT gateway service

1. Deploy the MQTT gateway service by following the [MQTT gateway integration doc](mqtt-gateway-integration.md)
2. If you have already deployed it, confirm that the code is the May 27, 2026 version or later

## Making a call

Prepare two devices, configure the call permissions in the console, and add the calling tool to the agent. Then say "call XXX" to one of the Xiaozhi devices and see whether device B responds.

## FAQ

### Q: Device B does not respond to the call?

- Check whether device B is online (device status in the console)
- Confirm that the remote wakeup tool is correctly integrated into device B's firmware
- Check whether the MQTT gateway connection is working
- Verify that two-way permissions are fully configured

### Q: It says there is no call permission?

- In the console, confirm that device A has call permission for device B selected
- Confirm that the configuration was saved, not just changed

### Q: How do I confirm that the address book is enabled?

- If "Address Book" appears in the console's top menu, it is enabled

### Q: I ask it to call "Zhang Shan" (`张山`), but it keeps hearing "Zhang San" (`张三`). What can I do?
- Check the documentation of the ASR service you use to see whether it supports hot words.
- If you use `FunASRServer`, add the name (`张山`) to the hot word file in the container, then restart the container.
- If you use the `Volcano Engine` service, add a hot word file in the Volcano Engine console. Then go back to the `Models` page in this project's console, and under `Speech Recognition` find the model named `Doubao Speech Recognition (Streaming)` (`豆包语音识别(流式)`). Click `Edit`. The `Supplier` in the dialog is `Volcano Engine Speech Recognition (Streaming)` (`火山引擎语音识别(流式)`). In the `Call Information` section, enter the hot word file name in the `热词文件名称` (hot word file name) field, then save.
- `Doubao Speech Recognition 2.0 (Streaming)` (`豆包语音识别2.0(流式)`, supplier `火山引擎语音识别(流式)`) and `Doubao Speech Recognition` (`豆包语音识别`, supplier `火山引擎语音识别`) also have this field and work the same way. Be careful not to pick the wrong row.
- The device must reconnect for the change to take effect. A device only pulls the latest private configuration when it connects, so a device that stays connected will not pick it up.
