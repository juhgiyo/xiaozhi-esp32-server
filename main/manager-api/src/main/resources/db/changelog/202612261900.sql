-- "Auto" makes the assistant reply in the language the user speaks. It is listed as a language
-- of the voices that speak many languages, so it can be selected in the console.
-- The first language of a voice is the default, so new agents that use Ava start with Auto.
-- Existing agents keep the language they have.
UPDATE `ai_tts_voice` SET `languages` = 'Auto, English' WHERE `id` = 'TTS_EdgeTTS0012' AND `languages` = 'English';

-- More Edge voices that speak many languages. The other Edge voices return no audio for some languages
INSERT INTO `ai_tts_voice` (`id`, `tts_model_id`, `name`, `tts_voice`, `languages`, `sort`) VALUES
('TTS_EdgeTTS0013', 'TTS_EdgeTTS', 'EdgeTTS female - Emma', 'en-US-EmmaMultilingualNeural', 'Auto, English', 1),
('TTS_EdgeTTS0014', 'TTS_EdgeTTS', 'EdgeTTS male - Brian', 'en-US-BrianMultilingualNeural', 'Auto, English', 1);

-- Services whose model speaks at least Mandarin, English, Japanese, and Korean with any voice.
-- Auto comes last, so the default language of these voices does not change
UPDATE `ai_tts_voice` SET `languages` = CONCAT(`languages`, ', Auto')
WHERE `tts_model_id` IN ('TTS_OpenAITTS', 'TTS_MinimaxStreamTTS', 'TTS_CosyVoiceSiliconflow', 'TTS_GPT_SOVITS_V2', 'TTS_GPT_SOVITS_V3', 'TTS_FishSpeech')
  AND `languages` <> '' AND `languages` NOT LIKE '%Auto%';
