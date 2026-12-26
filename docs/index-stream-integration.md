# IndexStreamTTS Guide

## Environment preparation
### 1. Clone the project
```bash 
git clone https://github.com/Ksuriuri/index-tts-vllm.git
```
Go to the project directory
```bash
cd index-tts-vllm
```
Switch to the specified version (a historical version that uses VLLM-0.10.2)
```bash
git checkout 224e8d5e5c8f66801845c66b30fa765328fd0be3
```

### 2. Create and activate a conda environment
```bash 
conda create -n index-tts-vllm python=3.12
conda activate index-tts-vllm
```

### 3. Install PyTorch, version 2.8.0 (latest) required
#### Check the highest version your graphics card supports and the version actually installed
```bash
nvidia-smi
nvcc --version
``` 
#### Highest CUDA version supported by the driver
```bash
CUDA Version: 12.8
```
#### CUDA compiler version actually installed
```bash
Cuda compilation tools, release 12.8, V12.8.89
```
#### The corresponding install command (PyTorch defaults to the 12.8 driver version)
```bash
pip install torch torchvision
```
PyTorch 2.8.0 is required (it corresponds to vllm 0.10.2). For the exact install command, see the [PyTorch website](https://pytorch.org/get-started/locally/)

### 4. Install the dependencies
```bash 
pip install -r requirements.txt
```

### 5. Download the model weights
### Option 1: Download the official weights and convert them
These are the official weight files. Download them to any local path. The IndexTTS-1.5 weights are supported.  
| HuggingFace                                                   | ModelScope                                                          |
|---------------------------------------------------------------|---------------------------------------------------------------------|
| [IndexTTS](https://huggingface.co/IndexTeam/Index-TTS)        | [IndexTTS](https://modelscope.cn/models/IndexTeam/Index-TTS)        |
| [IndexTTS-1.5](https://huggingface.co/IndexTeam/IndexTTS-1.5) | [IndexTTS-1.5](https://modelscope.cn/models/IndexTeam/IndexTTS-1.5) |

The steps below use ModelScope as an example.  
#### Note: git lfs must be installed and initialized (skip this if it is already installed)
```bash
sudo apt-get install git-lfs
git lfs install
```
Create the model directory and pull the model
```bash 
mkdir model_dir
cd model_dir
git clone https://www.modelscope.cn/IndexTeam/IndexTTS-1.5.git
```

#### Convert the model weights
```bash 
bash convert_hf_format.sh /path/to/your/model_dir
```
For example, if the IndexTTS-1.5 model you downloaded is in the model_dir directory, run:
```bash
bash convert_hf_format.sh model_dir/IndexTTS-1.5
```
This converts the official model weights to a version compatible with the transformers library and saves them in the vllm folder under the model weights path, so that the vllm library can load them later.

### 6. Change the API to fit this project
The data returned by the API does not fit this project, so change it to return the audio data directly.
```bash
vi api_server.py
```
```bash 
@app.post("/tts", responses={
    200: {"content": {"application/octet-stream": {}}},
    500: {"content": {"application/json": {}}}
})
async def tts_api(request: Request):
    try:
        data = await request.json()
        text = data["text"]
        character = data["character"]

        global tts
        sr, wav = await tts.infer_with_ref_audio_embed(character, text)

        return Response(content=wav.tobytes(), media_type="application/octet-stream")
        
    except Exception as ex:
        tb_str = ''.join(traceback.format_exception(type(ex), ex, ex.__traceback__))
        print(tb_str)
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "error": str(tb_str)
            }
        )
```

### 7. Write a startup shell script (run it in the corresponding conda environment)
```bash 
vi start_api.sh
```
### Paste in the content below, then type `:wq` to save  
#### Change /home/system/index-tts-vllm/model_dir/IndexTTS-1.5 in the script to your actual path
```bash
# Activate the conda environment
conda activate index-tts-vllm 
echo "Activating the project conda environment"
sleep 2
# Find the process ID using port 11996
PID_VLLM=$(sudo netstat -tulnp | grep 11996 | awk '{print $7}' | cut -d'/' -f1)

# Check whether a process ID was found
if [ -z "$PID_VLLM" ]; then
  echo "No process is using port 11996"
else
  echo "Found the process using port 11996, process ID: $PID_VLLM"
  # Try a normal kill first and wait 2 seconds
  kill $PID_VLLM
  sleep 2
  # Check whether the process is still running
  if ps -p $PID_VLLM > /dev/null; then
    echo "The process is still running, forcing termination..."
    kill -9 $PID_VLLM
  fi
  echo "Terminated process $PID_VLLM"
fi

# Find VLLM::EngineCore processes
GPU_PIDS=$(ps aux | grep -E "VLLM|EngineCore" | grep -v grep | awk '{print $2}')

# Check whether a process ID was found
if [ -z "$GPU_PIDS" ]; then
  echo "No VLLM-related processes found"
else
  echo "Found VLLM-related processes, process IDs: $GPU_PIDS"
  # Try a normal kill first and wait 2 seconds
  kill $GPU_PIDS
  sleep 2
  # Check whether the process is still running
  if ps -p $GPU_PIDS > /dev/null; then
    echo "The process is still running, forcing termination..."
    kill -9 $GPU_PIDS
  fi
  echo "Terminated process $GPU_PIDS"
fi

# Create the tmp directory (if it does not exist)
mkdir -p tmp

# Run api_server.py in the background and redirect logs to tmp/server.log
nohup python api_server.py --model_dir /home/system/index-tts-vllm/model_dir/IndexTTS-1.5 --port 11996 > tmp/server.log 2>&1 &
echo "api_server.py is running in the background. See tmp/server.log for logs"
```
Make the script executable and run it
```bash 
chmod +x start_api.sh
./start_api.sh
```
Logs are written to tmp/server.log. You can view them with this command:
```bash
tail -f tmp/server.log
```
If your graphics card has enough memory, you can add the startup parameter `--gpu_memory_utilization` to the script to adjust the proportion of video memory used. The default is 0.25.

## Voice configuration
index-tts-vllm supports registering custom voices through a configuration file, with both single and mixed voices.  
Configure custom voices in the assets/speaker.json file under the project root.
### Configuration format
```bash
{
    "speaker name 1": [
        "path/to/audio1.wav",
        "path/to/audio2.wav"
    ],
    "speaker name 2": [
        "path/to/audio3.wav"
    ]
}
```
### Note (after configuring speakers, restart the service to register the voices)
After adding a speaker, add the corresponding speaker in the console (for a single-module deployment, change the corresponding `voice` setting).
