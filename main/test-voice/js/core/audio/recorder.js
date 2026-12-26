// Audio recording module (raw PCM upstream: 16k mono, sent as is)
import { log } from '../../utils/logger.js';
import { getAudioPlayer } from './player.js';

// Audio recorder class
export class AudioRecorder {
    constructor() {
        this.isRecording = false;
        this.audioContext = null;
        this.analyser = null;
        this.audioProcessor = null;
        this.audioProcessorType = null;
        this.audioSource = null;
        this.pcmDataBuffer = new Int16Array();
        this.visualizationRequest = null;
        this.recordingTimer = null;
        this.websocket = null;

        // Callback function
        this.onRecordingStart = null;
        this.onRecordingStop = null;
        this.onVisualizerUpdate = null;
    }

    // Set the WebSocket instance
    setWebSocket(ws) {
        this.websocket = ws;
    }

    // Get the AudioContext instance
    getAudioContext() {
        const audioPlayer = getAudioPlayer();
        return audioPlayer.getAudioContext();
    }

    // Code of the PCM processor
    getAudioProcessorCode() {
        return `
            class AudioRecorderProcessor extends AudioWorkletProcessor {
                constructor() {
                    super();
                    this.buffers = [];
                    this.frameSize = 960;
                    this.buffer = new Int16Array(this.frameSize);
                    this.bufferIndex = 0;
                    this.isRecording = false;

                    this.port.onmessage = (event) => {
                        if (event.data.command === 'start') {
                            this.isRecording = true;
                            this.port.postMessage({ type: 'status', status: 'started' });
                        } else if (event.data.command === 'stop') {
                            this.isRecording = false;

                            if (this.bufferIndex > 0) {
                                const finalBuffer = this.buffer.slice(0, this.bufferIndex);
                                this.port.postMessage({
                                    type: 'buffer',
                                    buffer: finalBuffer
                                });
                                this.bufferIndex = 0;
                            }

                            this.port.postMessage({ type: 'status', status: 'stopped' });
                        }
                    };
                }

                process(inputs, outputs, parameters) {
                    if (!this.isRecording) return true;

                    const input = inputs[0][0];
                    if (!input) return true;

                    for (let i = 0; i < input.length; i++) {
                        if (this.bufferIndex >= this.frameSize) {
                            this.port.postMessage({
                                type: 'buffer',
                                buffer: this.buffer.slice(0)
                            });
                            this.bufferIndex = 0;
                        }

                        this.buffer[this.bufferIndex++] = Math.max(-32768, Math.min(32767, Math.floor(input[i] * 32767)));
                    }

                    return true;
                }
            }

            registerProcessor('audio-recorder-processor', AudioRecorderProcessor);
        `;
    }

    // Create the audio processor
    async createAudioProcessor() {
        this.audioContext = this.getAudioContext();

        try {
            if (this.audioContext.audioWorklet) {
                const blob = new Blob([this.getAudioProcessorCode()], { type: 'application/javascript' });
                const url = URL.createObjectURL(blob);
                await this.audioContext.audioWorklet.addModule(url);
                URL.revokeObjectURL(url);

                const audioProcessor = new AudioWorkletNode(this.audioContext, 'audio-recorder-processor');

                audioProcessor.port.onmessage = (event) => {
                    if (event.data.type === 'buffer') {
                        this.processPCMBuffer(event.data.buffer);
                    }
                };

                log('Processing audio with AudioWorklet', 'success');

                const silent = this.audioContext.createGain();
                silent.gain.value = 0;
                audioProcessor.connect(silent);
                silent.connect(this.audioContext.destination);
                return { node: audioProcessor, type: 'worklet' };
            } else {
                log('AudioWorklet is not available, falling back to ScriptProcessorNode', 'warning');
                return this.createScriptProcessor();
            }
        } catch (error) {
            log(`Failed to create the audio processor: ${error.message}, trying the fallback`, 'error');
            return this.createScriptProcessor();
        }
    }

    // Create a ScriptProcessor as the fallback
    createScriptProcessor() {
        try {
            const frameSize = 4096;
            const scriptProcessor = this.audioContext.createScriptProcessor(frameSize, 1, 1);

            scriptProcessor.onaudioprocess = (event) => {
                if (!this.isRecording) return;

                const input = event.inputBuffer.getChannelData(0);
                const buffer = new Int16Array(input.length);

                for (let i = 0; i < input.length; i++) {
                    buffer[i] = Math.max(-32768, Math.min(32767, Math.floor(input[i] * 32767)));
                }

                this.processPCMBuffer(buffer);
            };

            const silent = this.audioContext.createGain();
            silent.gain.value = 0;
            scriptProcessor.connect(silent);
            silent.connect(this.audioContext.destination);

            log('The ScriptProcessorNode fallback works', 'warning');
            return { node: scriptProcessor, type: 'processor' };
        } catch (fallbackError) {
            log(`The fallback failed as well: ${fallbackError.message}`, 'error');
            return null;
        }
    }

    // Process the buffered PCM data
    processPCMBuffer(buffer) {
        // After stop, the last worklet frames still need to be sent
        const newBuffer = new Int16Array(this.pcmDataBuffer.length + buffer.length);
        newBuffer.set(this.pcmDataBuffer);
        newBuffer.set(buffer, this.pcmDataBuffer.length);
        this.pcmDataBuffer = newBuffer;

        const samplesPerFrame = 960;  // 60ms per frame at 16k

        while (this.pcmDataBuffer.length >= samplesPerFrame) {
            const frameData = this.pcmDataBuffer.slice(0, samplesPerFrame);
            this.pcmDataBuffer = this.pcmDataBuffer.slice(samplesPerFrame);
            this.sendPcmFrame(frameData);
        }

        // Send the rest of the last frame as it is
        if (!this.isRecording && this.pcmDataBuffer.length > 0) {
            this.flushPcmBuffer();
        }
    }

    // Send a raw PCM frame (16-bit little-endian)
    sendPcmFrame(pcmData) {
        if (!this.websocket || this.websocket.readyState !== WebSocket.OPEN) {
            return;
        }
        try {
            this.websocket.send(pcmData.buffer);
        } catch (error) {
            log(`WebSocket send error: ${error.message}`, 'error');
        }
    }

    // Send the remaining data
    flushPcmBuffer() {
        if (this.pcmDataBuffer.length > 0) {
            this.sendPcmFrame(this.pcmDataBuffer);
            this.pcmDataBuffer = new Int16Array(0);
        }
    }

    // Start recording
    async start() {
        if (this.isRecording) return false;

        let stream = null;
        try {
            // Check for a WebSocketHandler instance
            const { getWebSocketHandler } = await import('../network/websocket.js');
            const wsHandler = getWebSocketHandler();

            // If the device is speaking, send an abort message
            if (wsHandler && wsHandler.isRemoteSpeaking && wsHandler.currentSessionId) {
                const abortMessage = {
                    session_id: wsHandler.currentSessionId,
                    type: 'abort',
                    reason: 'wake_word_detected'
                };

                if (this.websocket && this.websocket.readyState === WebSocket.OPEN) {
                    this.websocket.send(JSON.stringify(abortMessage));
                    log('Sent an abort message', 'info');
                }
            }

            log('Record at least 1-2 seconds of audio, so that there is enough data', 'info');

            stream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    sampleRate: 16000,
                    channelCount: 1
                }
            });

            this.audioContext = this.getAudioContext();

            if (this.audioContext.state === 'suspended') {
                await this.audioContext.resume();
            }

            const processorResult = await this.createAudioProcessor();
            if (!processorResult) {
                log('Could not create the audio processor', 'error');
                stream.getTracks().forEach(track => track.stop());
                if (this.audioProcessor) { this.audioProcessor.disconnect(); this.audioProcessor = null; }
                if (this.audioSource) { this.audioSource.disconnect(); this.audioSource = null; }
                return false;
            }

            this.audioProcessor = processorResult.node;
            this.audioProcessorType = processorResult.type;

            this.audioSource = this.audioContext.createMediaStreamSource(stream);
            this.analyser = this.audioContext.createAnalyser();
            this.analyser.fftSize = 2048;

            this.audioSource.connect(this.analyser);
            this.audioSource.connect(this.audioProcessor);

            this.pcmDataBuffer = new Int16Array();
            this.isRecording = true;

            if (this.audioProcessorType === 'worklet' && this.audioProcessor.port) {
                this.audioProcessor.port.postMessage({ command: 'start' });
            }

            // Send the message that starts listening
            if (this.websocket && this.websocket.readyState === WebSocket.OPEN) {
                const listenMessage = {
                    type: 'listen',
                    mode: 'manual',
                    state: 'start'
                };

                log(`Sent the start message: ${JSON.stringify(listenMessage)}`, 'info');
                this.websocket.send(JSON.stringify(listenMessage));
            } else {
                log('The WebSocket is not connected, so the start message cannot be sent', 'error');
                this.isRecording = false;
                stream.getTracks().forEach(track => track.stop());
                return false;
            }

            // Start the visualization
            if (this.onVisualizerUpdate) {
                const dataArray = new Uint8Array(this.analyser.frequencyBinCount);
                this.startVisualization(dataArray);
            }

            // Start the recording timer
            let recordingSeconds = 0;
            this.recordingTimer = setInterval(() => {
                recordingSeconds += 0.1;
                if (this.onRecordingStart) {
                    this.onRecordingStart(recordingSeconds);
                }
            }, 100);

            log('Started recording PCM', 'success');
            return true;
        } catch (error) {
            log(`Error while starting the recording: ${error.message}`, 'error');
            this.isRecording = false;
            if (stream) {
                stream.getTracks().forEach(track => track.stop());
            }
            return false;
        }
    }

    // Start the visualization
    startVisualization(dataArray) {
        const draw = () => {
            this.visualizationRequest = requestAnimationFrame(() => draw());

            if (!this.isRecording) return;

            this.analyser.getByteFrequencyData(dataArray);

            if (this.onVisualizerUpdate) {
                this.onVisualizerUpdate(dataArray);
            }
        };
        draw();
    }

    // Stop recording
    stop() {
        if (!this.isRecording) return false;

        try {
            this.isRecording = false;

            if (this.audioProcessor) {
                if (this.audioProcessorType === 'worklet' && this.audioProcessor.port) {
                    this.audioProcessor.port.postMessage({ command: 'stop' });
                }

                this.audioProcessor.disconnect();
                this.audioProcessor = null;
            }

            if (this.audioSource) {
                this.audioSource.disconnect();
                this.audioSource = null;
            }

            if (this.visualizationRequest) {
                cancelAnimationFrame(this.visualizationRequest);
                this.visualizationRequest = null;
            }

            if (this.recordingTimer) {
                clearInterval(this.recordingTimer);
                this.recordingTimer = null;
            }

            // Send the remaining data (PCM has no end marker, the VAD of the server detects the end)
            this.flushPcmBuffer();

            // Send the stop message
            if (this.websocket && this.websocket.readyState === WebSocket.OPEN) {
                const stopMessage = {
                    type: 'listen',
                    mode: 'manual',
                    state: 'stop'
                };

                this.websocket.send(JSON.stringify(stopMessage));
                log('Sent the stop message', 'info');
            }

            if (this.onRecordingStop) {
                this.onRecordingStop();
            }

            log('Stopped recording PCM', 'success');
            return true;
        } catch (error) {
            log(`Error while stopping the recording: ${error.message}`, 'error');
            return false;
        }
    }

    // Get the analyzer
    getAnalyser() {
        return this.analyser;
    }
}

// Create the singleton
let audioRecorderInstance = null;

export function getAudioRecorder() {
    if (!audioRecorderInstance) {
        audioRecorderInstance = new AudioRecorder();
    }
    return audioRecorderInstance;
}
