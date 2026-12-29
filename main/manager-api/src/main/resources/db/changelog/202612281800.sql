-- Two Edge voices as one choice. The server picks the voice by the language of each phrase.
-- For new sentences in Korean, they answer several seconds faster than the voices that speak many languages
INSERT INTO `ai_tts_voice` (`id`, `tts_model_id`, `name`, `tts_voice`, `languages`, `sort`) VALUES
('TTS_EdgeTTS0015', 'TTS_EdgeTTS', 'EdgeTTS female - SunHi and Ana (Korean and English)', 'ko-KR-SunHiNeural,en-US-AnaNeural', 'Auto, Korean, English', 1);
