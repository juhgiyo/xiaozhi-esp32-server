# Integrating PaddleSpeechTTS with the Xiaozhi Service

## Key points
- Advantages: local offline deployment, fast
- Disadvantages: As of September 25, 2025, the default model is a Chinese model and does not support English text-to-speech. Text containing English produces no sound. If you need both Chinese and English, you have to train a model yourself.

## 1. Environment requirements
Operating system: Windows / Linux / WSL 2

Python version: 3.9 or later (adjust according to the official Paddle tutorial)

Paddle version: the latest official version   ```https://www.paddlepaddle.org.cn/install```

Dependency management tool: conda or venv

## 2. Start the paddlespeech service
### 1. Pull the source code from the official paddlespeech repository
```bash 
git clone https://github.com/PaddlePaddle/PaddleSpeech.git
```
### 2. Create a virtual environment
```bash

conda create -n paddle_env python=3.10 -y
conda activate paddle_env
```
### 3. Install paddle
CPU and GPU architectures differ, so create the environment with a Python version officially supported by Paddle:  
```
https://www.paddlepaddle.org.cn/install
```

### 4. Go to the paddlespeech directory
```bash
cd PaddleSpeech
```
### 5. Install paddlespeech
```bash
pip install pytest-runner -i https://pypi.tuna.tsinghua.edu.cn/simple

# Run the commands below. The -i mirrors are optional outside mainland China
pip install paddlepaddle -i https://mirror.baidu.com/pypi/simple
pip install paddlespeech -i https://pypi.tuna.tsinghua.edu.cn/simple
```
### 6. Use a command to download the speech model automatically
```bash
# The default model only speaks Chinese, so the test sentence stays in Chinese ("Hello, this is a test")
paddlespeech tts --input "你好，这是一次测试"
```
This step automatically downloads and caches the model in the local .paddlespeech/models directory

### 7. Modify the tts_online_application.yaml configuration
Directory for reference: ```"PaddleSpeech\demos\streaming_tts_server\conf\tts_online_application.yaml"```
On Linux / WSL 2, use forward slashes: ```"PaddleSpeech/demos/streaming_tts_server/conf/tts_online_application.yaml"```
Open the ```tts_online_application.yaml``` file in an editor and set ```protocol``` to ```websocket```

### 8. Start the service
```bash
paddlespeech_server start --config_file ./demos/streaming_tts_server/conf/tts_online_application.yaml
# Official default startup command:
paddlespeech_server start --config_file ./conf/tts_online_application.yaml
```
Use the actual directory of your ```tts_online_application.yaml``` in the startup command. When you see the following logs, it has started successfully:
```
Prefix dict has been built successfully.
[2025-08-07 10:03:11,312] [   DEBUG] __init__.py:166 - Prefix dict has been built successfully.
INFO:     Started server process [2298]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8092 (Press CTRL+C to quit)
```

## 3. Configure the Xiaozhi service
### 1. No code changes needed (the provider is built in at main/xiaozhi-server/core/providers/tts/paddle_speech.py)

### 2. Create `main/xiaozhi-server/data/.config.yaml`

The `main/xiaozhi-server/data/` directory is not in the repository because it is ignored by `.gitignore`. The first time, create it and then create a `.config.yaml` file in it. Run this from the repository root (after `cd PaddleSpeech` above, you are still in the PaddleSpeech source directory):

```bash
mkdir -p main/xiaozhi-server/data
```

This file is required. Without it, the Xiaozhi service cannot start and exits with an error.

For a single-module deployment:
```yaml
selected_module:
  TTS: PaddleSpeechTTS
TTS:
  PaddleSpeechTTS:
      type: paddle_speech
      protocol: websocket  # Only websocket is currently supported
      url:  ws://127.0.0.1:8092/paddlespeech/tts/streaming  # URL of the TTS service, pointing to the local server [websocket default: ws://127.0.0.1:8092/paddlespeech/tts/streaming]
      spk_id: 0  # Speaker ID. 0 usually means the default speaker
      speed: 1.0  # Speech speed. 1.0 is normal, >1 is faster, <1 is slower
      volume: 1.0  # Volume. 1.0 is normal, >1 is louder, <1 is quieter
      save_path:   # Save path
```
The sample rate is fixed at 24000 and hardcoded in the provider, so you do not need to configure it.

### 3. Start the Xiaozhi service

The Xiaozhi service uses a **different** Python environment. Do not use the `paddle_env` you created for PaddleSpeech. That environment holds PaddleSpeech's own dependencies, whose versions may not match the ones this project pins (`paddlespeech` sets no upper limit on numpy, so the installed numpy may not be the one this project needs). The Python and dependency versions recommended for this project are in `main/xiaozhi-server/requirements.txt` (the top of the file recommends python3.10, and it pins torch 2.2.2 and numpy 1.26.4).

First create the environment and install the dependencies (run from the repository root):
```bash
conda create -n xiaozhi-esp32-server python=3.10 -y
conda activate xiaozhi-esp32-server
cd main/xiaozhi-server
pip install -r requirements.txt
```

Then start it in the `main/xiaozhi-server` directory (you must use this directory, because the provider is looked up by the relative path `core/providers/tts/`; see `core/utils/tts.py:35`):
```bash
# The previous block already did cd to main/xiaozhi-server, so there is no need to cd again
# If you opened a new terminal, run cd main/xiaozhi-server first
python app.py
```

To verify the actual speech synthesis output, open another terminal and start the test-voice page:
```bash
cd main/test-voice
python -m http.server 8006
```

Open `http://127.0.0.1:8006/test_page.html`, connect, send a message, and check whether paddlespeech outputs logs.

Example log output:
```
INFO:     127.0.0.1:44312 - "WebSocket /paddlespeech/tts/streaming" [accepted]
INFO:     connection open
[2025-08-07 11:16:33,355] [    INFO] - sentence: 哈哈，怎么突然找我聊天啦？
[2025-08-07 11:16:33,356] [    INFO] - The durations of audio is: 2.4625 s
[2025-08-07 11:16:33,356] [    INFO] - first response time: 0.1143045425415039 s
[2025-08-07 11:16:33,356] [    INFO] - final response time: 0.4777836799621582 s
[2025-08-07 11:16:33,356] [    INFO] - RTF: 0.19402382942625715
[2025-08-07 11:16:33,356] [    INFO] - Other info: front time: 0.06514096260070801 s, first am infer time: 0.008037090301513672 s, first voc infer time: 0.04112648963928223 s,
[2025-08-07 11:16:33,356] [    INFO] - Complete the synthesis of the audio streams
INFO:     connection closed

```
