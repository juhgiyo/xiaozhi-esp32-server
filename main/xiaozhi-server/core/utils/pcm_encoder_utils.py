"""Passes PCM through in frames. Same interface as OpusEncoderUtils, used as
opus_encoder on PCM connections"""


class PcmFrameEncoder:
    """Cuts PCM into fixed-length frames and passes them to the callback, without
    encoding

    Raises:
        ValueError: invalid framing parameters (bytes per frame <= 0)
    """

    def __init__(self, sample_rate: int, channels: int = 1, frame_size_ms: int = 60):
        self.sample_rate = sample_rate
        self.channels = channels
        self.frame_size_ms = frame_size_ms
        self.frame_bytes = int(sample_rate * frame_size_ms / 1000) * channels * 2
        if self.frame_bytes <= 0:
            raise ValueError(
                f"Invalid PCM framing parameters: sample_rate={sample_rate}, "
                f"channels={channels}, frame_size_ms={frame_size_ms} "
                f"(bytes per frame={self.frame_bytes})"
            )
        self.buffer = bytearray()
        self._offset = 0  # Consumption cursor, so the buffer is not moved

    def encode_pcm_to_opus_stream(self, pcm_data, end_of_stream=False, callback=None):
        """Pass raw PCM to the callback frame by frame (same method name as the Opus
        encoder, so it can be swapped in directly)"""
        if pcm_data:
            self.buffer.extend(pcm_data)

        frame_bytes = self.frame_bytes
        buf = self.buffer
        pos = self._offset
        end = len(buf)
        while pos + frame_bytes <= end:
            if callback:
                callback(bytes(buf[pos : pos + frame_bytes]))
            pos += frame_bytes

        # Pad the end of the sentence with silence
        if end_of_stream and pos < end:
            frame = bytes(buf[pos:end]) + b"\x00" * (frame_bytes - (end - pos))
            self.buffer.clear()
            self._offset = 0
            if callback:
                callback(frame)
            return

        self._offset = pos
        # Shrink the buffer once the cursor passes the middle
        if pos and pos * 2 >= len(buf):
            del buf[:pos]
            self._offset = 0

    def reset_state(self):
        self.buffer.clear()
        self._offset = 0

    def close(self):
        self.buffer.clear()
        self._offset = 0

    def encode_pcm_stream(self, pcm_data, end_of_stream=False, callback=None):
        """Alias for callers that think in PCM. Forwards to encode_pcm_to_opus_stream"""
        return self.encode_pcm_to_opus_stream(pcm_data, end_of_stream, callback)
