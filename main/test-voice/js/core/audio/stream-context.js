import BlockingQueue from '../../utils/blocking-queue.js';
import { log } from '../../utils/logger.js';

// Playback context of the audio stream: the queue holds raw PCM frames (16-bit little-endian), no decoding needed
export class StreamingContext {
    constructor(audioContext, sampleRate, channels, minAudioDuration) {
        this.audioContext = audioContext;

        // Audio parameters
        this.sampleRate = sampleRate;   // Downstream sample rate from the server hello
        this.channels = channels;
        this.minAudioDuration = minAudioDuration;

        // Initialize the queues and state
        this.queue = [];          // Queue of converted PCM that is playing
        this.activeQueue = new BlockingQueue(); // Queue of converted PCM that is ready to play
        this.pendingAudioBufferQueue = [];  // Queue of data waiting to be processed
        this.audioBufferQueue = new BlockingQueue();  // Buffer queue
        this.playing = false;     // Whether audio is playing
        this.endOfStream = false; // Whether the end marker was received
        this.source = null;       // Current audio source
        this.totalSamples = 0;    // Total number of samples
        this.lastPlayTime = 0;    // Timestamp of the last playback
        this.scheduledEndTime = 0; // End time of the scheduled audio
    }

    // Buffer the audio arrays
    pushAudioBuffer(item) {
        this.audioBufferQueue.enqueue(...item);
    }

    // Get the buffer queue to process. Single-threaded, so it is safe while audioBufferQueue keeps changing
    async getPendingAudioBufferQueue() {
        // Wait for data and get it
        const data = await this.audioBufferQueue.dequeue();
        // Assign it to the waiting queue
        this.pendingAudioBufferQueue = data;
    }

    // Get the queue of converted PCM to play. Single-threaded, so it is safe while activeQueue keeps changing
    async getQueue(minSamples) {
        const num = minSamples - this.queue.length > 0 ? minSamples - this.queue.length : 1;

        // Wait for data and get it
        const tempArray = await this.activeQueue.dequeue(num);
        this.queue.push(...tempArray);
    }

    // Get the number of frames waiting to be processed
    getPendingDecodeCount() {
        return this.audioBufferQueue.length + this.pendingAudioBufferQueue.length;
    }

    // Get the number of samples waiting to be played (counted in frames of 60ms)
    getPendingPlayCount() {
        // Count the samples in the queue
        const queuedSamples = this.activeQueue.length + this.queue.length;

        // Count the samples that are scheduled but not played yet (in the Web Audio buffer)
        let scheduledSamples = 0;
        if (this.scheduledEndTime > this.audioContext.currentTime) {
            scheduledSamples = Math.floor((this.scheduledEndTime - this.audioContext.currentTime) * this.sampleRate);
        }

        const total = queuedSamples + scheduledSamples;
        const samplesPerFrame = Math.floor(this.sampleRate * 0.06);
        return Math.ceil(total / samplesPerFrame);
    }

    // Clear all buffers
    clearAllBuffers() {
        log('Clearing all audio buffers', 'info');

        this.audioBufferQueue.clear();
        this.pendingAudioBufferQueue = [];
        this.activeQueue.clear();
        this.queue = [];

        if (this.source) {
            try {
                this.source.stop();
                this.source.disconnect();
            } catch (e) {
                // Ignore a source that has already stopped
            }
            this.source = null;
        }

        this.playing = false;
        this.scheduledEndTime = this.audioContext.currentTime;
        this.totalSamples = 0;

        log('Audio buffers cleared', 'success');
    }

    // Get the analyzer (kept for compatibility)
    getAnalyser() {
        return this.analyser;
    }

    // Convert a raw PCM frame (16-bit little-endian) to Float32 samples and add them to the queue
    async decodePcmFrames() {
        while (true) {
            let sampleCount = 0;
            for (const frame of this.pendingAudioBufferQueue) {
                const int16Data = new Int16Array(
                    frame.buffer,
                    frame.byteOffset,
                    Math.floor(frame.byteLength / 2)
                );
                for (let i = 0; i < int16Data.length; i++) {
                    // Convert the range [-32768,32767] to [-1,1]. Always use 32768.0, to avoid asymmetric distortion
                    this.activeQueue.enqueue(int16Data[i] / 32768.0);
                }
                sampleCount += int16Data.length;
            }

            if (sampleCount === 0) {
                log('No valid PCM samples received', 'debug');
            }
            this.totalSamples += sampleCount;

            await this.getPendingAudioBufferQueue();
        }
    }

    // Start playing the audio
    async startPlaying() {
        this.scheduledEndTime = this.audioContext.currentTime; // Track the end time of the scheduled audio

        while (true) {
            // Initial buffering: wait for enough samples before the playback starts
            const minSamples = this.sampleRate * this.minAudioDuration * 2;
            if (!this.playing && this.queue.length < minSamples) {
                await this.getQueue(minSamples);
            }
            this.playing = true;

            // Keep playing the audio in the queue, one small block at a time
            while (this.playing && this.queue.length > 0) {
                // Play 120ms of audio at a time
                const playDuration = 0.12;
                const targetSamples = Math.floor(this.sampleRate * playDuration);
                const actualSamples = Math.min(this.queue.length, targetSamples);

                if (actualSamples === 0) break;

                const currentSamples = this.queue.splice(0, actualSamples);
                // The buffer uses the sample rate of the server, and the AudioContext resamples it automatically
                const audioBuffer = this.audioContext.createBuffer(this.channels, currentSamples.length, this.sampleRate);
                audioBuffer.copyToChannel(new Float32Array(currentSamples), 0);

                // Create the audio source
                this.source = this.audioContext.createBufferSource();
                this.source.buffer = audioBuffer;

                // Schedule the exact playback time
                const currentTime = this.audioContext.currentTime;
                const startTime = Math.max(this.scheduledEndTime, currentTime);

                // Connect to the output directly
                this.source.connect(this.audioContext.destination);

                log(`Scheduled ${currentSamples.length} samples, about ${(currentSamples.length / this.sampleRate).toFixed(2)} seconds`, 'debug');
                this.source.start(startTime);

                // Update the time for the next audio block
                const duration = audioBuffer.duration;
                this.scheduledEndTime = startTime + duration;
                this.lastPlayTime = startTime;

                // If the queue does not have enough data, wait for more
                if (this.queue.length < targetSamples) {
                    break;
                }
            }

            // Wait for more data
            await this.getQueue(minSamples);
        }
    }
}

// Factory function for streamingContext instances
export function createStreamingContext(audioContext, sampleRate, channels, minAudioDuration) {
    return new StreamingContext(audioContext, sampleRate, channels, minAudioDuration);
}
