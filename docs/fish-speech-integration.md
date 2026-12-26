# Fish Speech Integration Guide

Log in to AutoDL and rent an instance.
Choose this image:
```
PyTorch / 2.1.0 / 3.10(ubuntu22.04) / cuda 12.1
```

After the machine starts, enable academic network acceleration:
```
source /etc/network_turbo
```

Go to the working directory:
```
cd autodl-tmp/
```

Clone the project:
```
git clone https://gitclone.com/github.com/fishaudio/fish-speech.git ; cd fish-speech
```

Install the dependencies:
```
pip install -e.
```

If you get an error, install portaudio:
```
apt-get install portaudio19-dev -y
```

After installation, run:
```
pip install torch==2.3.1 torchvision==0.18.1 torchaudio==2.3.1 --index-url https://download.pytorch.org/whl/cu121
```

Download the model:
```
cd tools
python download_models.py 
```

After downloading the model, run the API:
```
python -m tools.api_server --listen 0.0.0.0:6006 
```

Then open the AutoDL instance page in your browser:
```
https://autodl.com/console/instance/list
```

As shown below, click the `Custom service` (`自定义服务`) button for your machine to enable port forwarding.
![Custom service](images/fishspeech/autodl-01.png)

Once port forwarding is set up, open `http://localhost:6006/` on your local computer to access the fish-speech API.
![Service preview](images/fishspeech/autodl-02.png)


If you use the single-module deployment, the core configuration is as follows. `reference_text` must be the exact transcript of the reference audio, so it stays in Chinese for the bundled recording. If you use your own recording, replace both values.
```
selected_module:
  TTS: FishSpeech
TTS:
  FishSpeech:
    reference_audio: ["config/assets/wakeup_words.wav",]
    reference_text: ["哈啰啊，我是小智啦，声音好听的台湾女孩一枚，超开心认识你耶，最近在忙啥，别忘了给我来点有趣的料哦，我超爱听八卦的啦",]
    api_key: "123"
    api_url: "http://127.0.0.1:6006/v1/tts"
```

Then restart the service.
