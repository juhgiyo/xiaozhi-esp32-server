// Audio playback module (raw PCM downstream: the server sends 16-bit little-endian data)
import { log } from '../../utils/logger.js';
import BlockingQueue from '../../utils/blocking-queue.js';
import { createStreamingContext } from './stream-context.js';

// Audio player class
export class AudioPlayer {
    constructor() {
        // Audio parameters
        this.SAMPLE_RATE = 16000;           // Sample rate for recording and upstream audio, and of the AudioContext
        this.DOWNLINK_SAMPLE_RATE = 16000;  // Downstream sample rate, taken from the server hello
        this.CHANNELS = 1;
        this.MIN_AUDIO_DURATION = 0.12;

        // State
        this.audioContext = null;
        this.streamingContext = null;
        this.queue = new BlockingQueue();
        this.isPlaying = false;
    }

    // Get or create the AudioContext
    getAudioContext() {
        if (!this.audioContext) {
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)({
                sampleRate: this.SAMPLE_RATE,
                latencyHint: 'interactive'
            });
            log('Created the audio context, sample rate: ' + this.SAMPLE_RATE + 'Hz', 'debug');
        }
        return this.audioContext;
    }

    // Update the downstream sample rate from the server hello (raw PCM has no container header, so only the server knows it)
    setDownlinkSampleRate(rate) {
        if (!rate || rate === this.DOWNLINK_SAMPLE_RATE) return;
        this.DOWNLINK_SAMPLE_RATE = rate;
        if (this.streamingContext) {
            this.streamingContext.sampleRate = rate;
        }
        log(`Downstream sample rate set to ${rate}Hz`, 'info');
    }

    // Start buffering
    async startAudioBuffering() {
        log("Buffering audio...", 'info');

        const timeout = 400;
        while (true) {
            const packets = await this.queue.dequeue(
                6,
                timeout,
                (count) => {
                    log(`Buffering timed out, packets in the buffer: ${count}. Starting playback`, 'info');
                }
            );
            if (packets.length) {
                log(`Buffered ${packets.length} audio packets, starting playback`, 'info');
                this.streamingContext.pushAudioBuffer(packets);
            }

            while (true) {
                const data = await this.queue.dequeue(99, 30);
                if (data.length) {
                    this.streamingContext.pushAudioBuffer(data);
                } else {
                    break;
                }
            }
        }
    }

    // Play the buffered audio
    async playBufferedAudio() {
        try {
            this.audioContext = this.getAudioContext();

            if (!this.streamingContext) {
                this.streamingContext = createStreamingContext(
                    this.audioContext,
                    this.DOWNLINK_SAMPLE_RATE,
                    this.CHANNELS,
                    this.MIN_AUDIO_DURATION
                );
            }

            this.streamingContext.decodePcmFrames();
            this.streamingContext.startPlaying();

        } catch (error) {
            log(`Error while playing the buffered audio: ${error.message}`, 'error');
            this.isPlaying = false;
            this.streamingContext = null;
        }
    }

    // Add audio data to the queue
    enqueueAudioData(pcmData) {
        if (pcmData.length > 0) {
            this.queue.enqueue(pcmData);
        } else {
            log('Received an empty audio frame, which may be the end marker', 'warning');
            if (this.isPlaying && this.streamingContext) {
                this.streamingContext.endOfStream = true;
            }
        }
    }

    // Start the playback system
    async start() {
        this.playBufferedAudio();
        this.startAudioBuffering();
    }

    // Get statistics about the audio packets
    getAudioStats() {
        if (!this.streamingContext) {
            return {
                pendingDecode: 0,
                pendingPlay: 0,
                totalPending: 0
            };
        }

        const pendingDecode = this.streamingContext.getPendingDecodeCount();
        const pendingPlay = this.streamingContext.getPendingPlayCount();

        return {
            pendingDecode,  // Packets waiting to be decoded
            pendingPlay,    // Packets waiting to be played
            totalPending: pendingDecode + pendingPlay  // All waiting packets
        };
    }

    // Clear all audio buffers and stop the playback
    clearAllAudio() {
        log('AudioPlayer: clearing all audio', 'info');

        // Clear the receive queue (the clear method keeps the object reference)
        this.queue.clear();

        // Clear all buffers of the stream context
        if (this.streamingContext) {
            this.streamingContext.clearAllBuffers();
        }

        log('AudioPlayer: audio cleared', 'success');
    }
}

// Create the singleton
let audioPlayerInstance = null;

export function getAudioPlayer() {
    if (!audioPlayerInstance) {
        audioPlayerInstance = new AudioPlayer();
    }
    return audioPlayerInstance;
}
