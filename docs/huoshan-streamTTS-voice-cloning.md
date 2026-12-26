# Volcano Dual-Stream TTS and Voice Cloning in the Console

This tutorial has 4 stages: preparation, configuration, cloning, and use. It explains how to configure Volcano dual-stream speech synthesis with voice cloning through the console.

## Stage 1: Preparation
The super administrator first activates the Volcano Engine service and obtains the App ID and Access Token. Volcano Engine gives you one voice resource by default, which you need to copy into this project.

To clone several voices, you need to purchase and activate several voice resources. Copy the voice ID (S_xxxxx) of each voice resource into this project, then assign it to a system account. The detailed steps are below.

### 1. Activate the Volcano Engine service
Go to https://console.volcengine.com/speech/app, create an application under application management, and select the speech synthesis large model (`语音合成大模型`) and the voice cloning large model (`声音复刻大模型`).

### 2. Get the voice resource ID
Go to https://console.volcengine.com/speech/service/9999 and copy three items: the App ID, the Access Token, and the voice ID (S_xxxxx), as shown below.

![Get the voice resource](images/image-clone-integration-01.png)

## Stage 2: Configure the Volcano Engine service

### 1. Enter the Volcano Engine settings

Log in to the console with the super administrator account. Click `Models` at the top, then click `Text-to-Speech` on the left side of the page. Search for "Volcano dual-stream speech synthesis" (`火山双流式语音合成`) and click edit. Enter your Volcano Engine `App ID` in the application ID field (`应用ID`) and your `Access Token` in the access token field (`访问令牌`). Then save.

### 2. Assign the voice resource ID to a system account

Log in to the console with the super administrator account. Click `More` at the top and choose `System Feature Management` from the drop-down menu. Select `Voice Clone` on the page and click save. The `Voice Clone` button then appears in the top menu.

Log in to the console with the super administrator account and click `Voice Clone`, then `Voice Resource`, at the top.

Click the add button, and for `Platform Name` choose "Volcano dual-stream speech synthesis" (`火山双流式语音合成`).

In the voice resource ID field, enter your Volcano Engine voice resource ID (S_xxxxx) and press Enter.

For `Account Owner`, choose the system account you want to assign it to. You can assign it to yourself. Then click save.

## Stage 3: Cloning

If you log in, click `Voice Clone` > `Voice Clone` at the top, and see a message that your account has no voice resources and that you should contact the administrator, then the voice resource ID has not been assigned to this account in stage 2. Go back to stage 2 and assign a voice resource to the account.

If you log in, click `Voice Clone` > `Voice Clone` at the top, and see the list of voices, continue.

In the list, choose one of the voice resources and click the `Upload Audio` button. After uploading, you can preview the audio or trim out a section. When you are satisfied, click the `Upload Audio` button.
![Upload audio](images/image-clone-integration-02.png)

After uploading the audio, the voice in the list changes to the "Waiting for clone" status. Click the `Clone Voice` button. The result is returned in 1-2 seconds.

If cloning fails, hover over the error information icon to see the reason.

If cloning succeeds, the voice in the list changes to the "Training successful" status. You can then click the edit button in the `Voice Name` column to rename the voice resource, which makes it easier to choose later.

## Stage 4: Use

Click `Agents` at the top, choose any agent, and click the `Config Role` button.

For text-to-speech (TTS), choose "Volcano dual-stream speech synthesis" (`火山双流式语音合成`). In the list, find the voice resource whose name contains "cloned voice" (`克隆音色`), as shown below, select it, and click save.
![Choose a voice](images/image-clone-integration-03.png)

Now you can wake Xiaozhi and talk to it.
