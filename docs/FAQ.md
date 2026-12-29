# FAQ ❓

### 1. Why does Xiaozhi recognize a lot of Korean, Japanese, and English in what I say? 🇰🇷

Suggestion: Check whether `models/SenseVoiceSmall` already contains the `model.pt` file. If it does not, download it. See [Download the speech recognition model file](Deployment.md#model-file).

### 2. Why does "TTS task error: file does not exist" appear? 📁

Suggestion: Check whether you correctly installed the `libopus` and `ffmpeg` libraries with `conda`.

If they are not installed, install them:

```
conda install conda-forge::libopus
conda install conda-forge::ffmpeg
```

### 3. TTS often fails or times out ⏰

Suggestion: If `EdgeTTS` often fails, first check whether you are using a proxy (VPN). If you are, turn it off and try again.  
If you use Volcano Engine's Doubao TTS and it often fails, we recommend the paid version, because the trial version supports only 2 concurrent requests.

### 4. I can connect to my self-hosted server over Wi-Fi, but not in 4G mode 🔐

Cause: Xiage's firmware requires a secure connection in 4G mode.

Solution: There are currently two ways to solve this. Choose one:

1. Change the code. See this video: https://www.bilibili.com/video/BV18MfTYoE85

2. Configure an SSL certificate with nginx. See this tutorial: https://icnt94i5ctj4.feishu.cn/docx/GnYOdMNJOoRCljx1ctecsj9cnRe

### 5. How can I make Xiaozhi respond faster? ⚡

The default configuration needs only an OpenAI API key, which is paid by use. We recommend that beginners get it running with the defaults first, and then work on making it fast.  
To improve response speed, try replacing individual components. Since version `0.5.2`, the project supports streaming configuration, which responds about `2.5 seconds` faster than earlier versions and significantly improves the user experience.

| Module | Default setup | Streaming configuration |
|:---:|:---:|:---:|
| ASR (speech recognition) | FunASR (local) | 👍XunfeiStreamASR (iFLYTEK streaming) |
| LLM (large language model) | gpt-5.4-mini (OpenAI) | 👍qwen-flash (Alibaba Bailian) |
| VLLM (vision model) | gpt-5.4-mini (OpenAI) | 👍qwen3.5-flash (Alibaba Bailian) |
| TTS (speech synthesis) | EdgeTTS (Microsoft) | 👍HuoshanDoubleStreamTTS (Volcano streaming) |
| Intent (intent recognition) | function_call (function calling) | function_call (function calling) |
| Memory | mem_local_short (local short-term memory) | mem_local_short (local short-term memory) |

If you care about how long each component takes, see the [Xiaozhi component performance test report](https://github.com/xinnan-tech/xiaozhi-performance-research). You can use the test methods in the report to measure performance in your own environment.

### 6. I speak slowly, and Xiaozhi keeps interrupting when I pause 🗣️

Suggestion: Find the following section in the configuration file and increase `min_silence_duration_ms` (for example, to `1000`):

```yaml
VAD:
  SileroVAD:
    threshold: 0.5
    model_dir: models/snakers4_silero-vad
    min_silence_duration_ms: 700  # Increase this value if you pause for longer while speaking
```

### 7. Deployment tutorials
1. [How to do the simplest deployment](./Deployment.md)<br/>
2. [How to deploy all modules](./Deployment_all.md)<br/>
3. [How to deploy the MQTT gateway to enable the MQTT+UDP protocol](./mqtt-gateway-integration.md)<br/>
4. [How to automatically pull, build, and start the latest code](./dev-ops-integration.md)<br/>
5. [How to integrate with Nginx](https://github.com/xinnan-tech/xiaozhi-esp32-server/issues/791)<br/>
6. [How to build your own Docker image after changing the code](./docker-build.md)<br/>

### 8. Firmware tutorials
1. [How to compile the Xiaozhi firmware yourself](./firmware-build.md)<br/>
2. [How to change the OTA address on Xiage's precompiled firmware](./firmware-setting.md)<br/>
3. [How to configure automatic OTA firmware upgrades for a single-module deployment](./ota-upgrade-guide.md)<br/>

### 9. Extension tutorials
1. [How to enable mobile number registration for the console](./ali-sms-integration.md)<br/>
2. [How to integrate Home Assistant for smart home control](./homeassistant-integration.md)<br/>
3. [How to enable the vision model to identify objects from photos](./mcp-vision-integration.md)<br/>
4. [How to deploy the MCP access point](./mcp-endpoint-enable.md)<br/>
5. [How to connect to the MCP access point](./mcp-endpoint-integration.md)<br/>
6. [How MCP methods can get device information](./mcp-get-device-info.md)<br/>
7. [How to enable voiceprint recognition](./voiceprint-integration.md)<br/>
8. [News plugin source configuration guide](./newsnow_plugin_config.md)<br/>
9. [RAGFlow knowledge base integration guide](./ragflow-integration.md)<br/>
10. [How to deploy context providers](./context-provider-integration.md)<br/>
11. [How to integrate PowerMem intelligent memory](./powermem-integration.md)<br/>
12. [How to configure the weather plugin](./weather-integration.md)<br/>
13. [How to enable the device calling plugin](./device-call-guide.md)<br/>
14. [How to enable web search](./web-search-integration.md)<br/>
15. [How to enable the WebSocket heartbeat](./websocket-ping-guide.md)<br/>

### 10. Voice cloning and local speech deployment tutorials
1. [How to clone a voice in the console](./huoshan-streamTTS-voice-cloning.md)<br/>
2. [How to deploy and integrate index-tts local speech](./index-stream-integration.md)<br/>
3. [How to deploy and integrate fish-speech local speech](./fish-speech-integration.md)<br/>
4. [How to deploy and integrate PaddleSpeech local speech](./paddlespeech-deploy.md)<br/>

### 11. Performance testing tutorials
1. [Component speed testing guide](./performance_tester.md)<br/>
2. [Regularly published test results](https://github.com/xinnan-tech/xiaozhi-performance-research)<br/>

### 12. How do I make Xiaozhi reply in the language I speak? 🌍

Set the language to `Auto`. Xiaozhi then follows you when you switch languages, even within one conversation.

- **Console**: open `Config Role` for the agent, choose `Auto` under `Select Language`, and save. Then restart the device. The voice list then shows only voices that speak many languages: Ava, Emma, Brian, and "SunHi and Jenny" (Korean and English) for Edge TTS, and the voices of OpenAI, MiniMax, CosyVoice (SiliconFlow), GPT-SoVITS, and FishSpeech. If the list has no `Auto`, the voices of that service speak only one or two languages. New agents start with `Auto` if they use Ava, which is the default voice. Existing agents keep their language.
- **Configuration file**: set `language: Auto` under the TTS you use in `config.yaml`. It is already set for `EdgeTTS`.
- **Korean and English with Edge TTS**: choose "SunHi and Jenny" in the console, or set `voice: ko-KR-SunHiNeural,en-US-JennyNeural`. Each phrase uses the voice of its language. In our test, Korean answers started several seconds sooner than with Ava. Phrases in other languages use Ava.

Two other parts also need to support the languages you speak:

- **Voice**: a voice made for one language cannot read the others properly, and some return no sound at all. If you know that a voice in the console speaks many languages, add `Auto` to its languages, for example `Auto, English`.
- **Speech recognition**: the default FunASR (SenseVoice) recognizes Mandarin, Cantonese, English, Japanese, and Korean, and its `language` must stay `auto`. For other languages, use a service such as OpenAI speech recognition.

### 13. How do I tell Xiaozhi where it is? 📍

Set a city and a time zone. Both are optional.

- **Console**: open `Params Management` and edit `location.city`, for example `Seoul, South Korea`, and `location.timezone`, for example `Asia/Seoul`. To remove a value, enter `null`. Then restart xiaozhi-server.
- **Configuration file**: set `city` and `timezone` under `location` in `data/.config.yaml`.

Without a city, it depends on the LLM of the agent:

- **OpenAI API or Gemini**: Xiaozhi does not know where it is, and asks for the city when it matters.
- **Other LLMs**: the server looks up the city by sending the public IP address of the device to `whois.pconline.com.cn`. Set a city to stop this.

### 14. How does Xiaozhi look things up with OpenAI? 🔎

If the LLM of the agent is OpenAI itself (base URL `https://api.openai.com/v1`), Xiaozhi uses OpenAI's built-in web search for weather, news, and other current questions. It decides by itself when to search. The weather, news, and web search plugins are then not used, even if the agent has them, and nothing is sent to their services. Agents on other LLMs use the plugins as before, except Gemini: it cannot look things up, because the terms of Google Search require a screen that shows its suggestions.

- **Cost**: OpenAI charges for each search, about $10 per 1,000 searches in December 2026, plus the tokens of the results.
- **Location**: set a city (see question 13), or Xiaozhi asks for one when it matters.
- **Sources**: replies are spoken, so links to the sources are left out.
- **Model**: choose one that supports web search in the Responses API. If the model rejects it, Xiaozhi answers without searching and the server log says so.
- **Turn it off**: open `Models` → `Large Language Model` in the console, edit the OpenAI model, and enter `false` for `OpenAI web search`. In `data/.config.yaml`, set `web_search: false` in the settings of the LLM. The agent then uses its plugins.

### 15. Which companies receive my data? 🔐

With the default setup and your own server:

- **OpenAI** (USA) receives the conversation as text, web searches, and photos if the device has a camera.
- **Microsoft** (USA) receives the text of each reply, to turn it into speech (Edge TTS).
- **Speech recognition** runs on your server, so recordings of your voice are not sent to anyone.

If you choose Gemini, **Google** (USA) receives the conversation instead of OpenAI. Without billing, Google may read it and use it to improve its products. [Google's terms](https://ai.google.dev/gemini-api/terms) do not allow the Gemini API in services that people under 18 are likely to use. Without billing, `gemini-3.5-flash-lite` also stops at 15 requests per minute (December 2026). A question that uses a function takes two.

Many other services you can choose are run by Chinese companies, for example Alibaba, Volcano Engine (ByteDance), iFLYTEK, Zhipu, DeepSeek, and all services in the streaming column of question 5. An agent that uses one of them sends its data there. Agents on an LLM other than OpenAI or Gemini also use the IP address lookup, weather, and news services in China, unless you set a city (question 13) and remove those plugins from the agent.

The standard Xiaozhi firmware connects to `api.tenclass.net`, a server of the Chinese company behind the original Xiaozhi, until you set the OTA address of your own server. See the [firmware setting guide](./firmware-setting.md).

### 16. For more questions, contact us 💬

You can submit your question in [issues](https://github.com/xinnan-tech/xiaozhi-esp32-server/issues).
