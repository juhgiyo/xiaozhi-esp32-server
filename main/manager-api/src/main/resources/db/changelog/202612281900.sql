-- Jenny, an adult voice, fits SunHi better than Ana, a child's voice, and answers faster
UPDATE `ai_tts_voice` SET `name` = 'EdgeTTS female - SunHi and Jenny (Korean and English)', `tts_voice` = 'ko-KR-SunHiNeural,en-US-JennyNeural' WHERE `id` = 'TTS_EdgeTTS0015' AND `tts_voice` = 'ko-KR-SunHiNeural,en-US-AnaNeural';
