# Performance Testing Tool Guide: ASR, Streaming ASR, LLM, Non-Streaming TTS, Streaming TTS, and Vision Models

0\. Install the dependencies first (run from the repository root)
```
cd main/xiaozhi-server
pip install -r requirements.txt
```
The test scripts import `yaml`, `aiohttp`, and `tabulate`, and will not start if any of them is missing. `tabulate` is not in requirements.txt; it is installed indirectly by `edge-tts`.

1. Create a data directory in the main/xiaozhi-server directory
2. Create a .config.yaml file in the data directory
3. In data/.config.yaml, enter the parameters for your ASR, streaming ASR, LLM, non-streaming TTS, streaming TTS, and vision models.

For example:
```
LLM:
  ChatGLMLLM:
    # LLM API type
    type: openai
    # glm-4-flash is free, but you still need to register and enter an api_key
    # You can find your api key here: https://bigmodel.cn/usercenter/proj-mgmt/apikeys
    model_name: glm-4-flash
    url: https://open.bigmodel.cn/api/paas/v4/
    api_key: your-chat-glm-web-key

TTS:
  EdgeTTS:
    # TTS API type
    type: edge
    voice: en-US-AvaMultilingualNeural

VLLM:
  ChatGLMVLLM:
    # Vision model API type
    type: openai
    # glm-4v-flash is Zhipu's vision model. Apply for an api_key on the Zhipu platform
    model_name: glm-4v-flash
    url: https://open.bigmodel.cn/api/paas/v4/
    api_key: your-api-key

ASR:
  FunASR:
    type: fun_local
    model_dir: models/SenseVoiceSmall
    language: auto
```
4\. Run performance_tester.py in the main/xiaozhi-server directory:
```
python performance_tester.py
```

## Notes

- The `docs/performance_tester.md` mentioned in the first line of the script's output is this document, in `docs/` under the repository root. The script itself runs in `main/xiaozhi-server/`, which is a different directory.
- The LLM, VLLM, and non-streaming TTS tests merge `config.yaml` and `data/.config.yaml` and iterate over the result, so they test **every provider with an api_key configured**, not only the one in your `.config.yaml`. Providers whose api_key is still a placeholder are skipped.
- The non-streaming ASR test reads its configuration differently: it scans `*.config.yaml` in the `data/` directory itself and takes only the `ASR` section. It does **not** use the defaults in `config.yaml`. To test ASR, you must put the provider in `data/.config.yaml`.
- The streaming ASR test reads the merged configuration and always tests `DoubaoStreamASR`, `Qwen3ASRFlash`, and `XunfeiStreamASR`. Their keys in `config.yaml` are placeholders, so enter your own keys in the `ASR` section of `data/.config.yaml` to get latency results.
- Vision model configuration goes in the `VLLM:` section of `data/.config.yaml`. This section **must not be just an empty key**: if it is empty, the whole section is empty after merging, and the test is skipped without testing anything.
- The streaming TTS test runs these providers in one go:

| Provider | Description |
|---|---|
| `AliyunStreamTTS` | Alibaba Cloud streaming TTS, called unconditionally |
| `HuoshanDoubleStreamTTS` | Volcano Engine streaming TTS, called unconditionally |
| `PaddleSpeechTTS` | PaddleSpeech streaming TTS, called unconditionally |
| `IndexStreamTTS` | IndexStream streaming TTS, called unconditionally |
| `LinkeraiTTS` | Not in the TTS section of `config.yaml`, so it is skipped entirely by default. To test it, add it to `.config.yaml` yourself |
| `AliBLTTS` | Alibaba Bailian streaming TTS, tested by default: the check reads the merged configuration, and `config.yaml` already includes this entry |
| `XunFeiTTS` | iFLYTEK streaming TTS, tested by default for the same reason |

The default keys for `AliBLTTS` and `XunFeiTTS` are placeholders, so these tests fail unless you replace them with your own keys in `.config.yaml`. To skip them, leave both entries empty in `.config.yaml` (the key name with nothing under it).

For the providers marked "called unconditionally" (`AliyunStreamTTS`, `HuoshanDoubleStreamTTS`, `PaddleSpeechTTS`, `IndexStreamTTS`), a missing or empty provider raises an error. The test method's own exception handling catches it and records a failure, so the results table has an extra failed row, but other tests are not affected. The guarded providers (`AliBLTTS`, `XunFeiTTS`, `LinkeraiTTS`) are skipped entirely: if they are not configured, there is no error and no row in the results table.
