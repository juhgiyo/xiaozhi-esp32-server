-- "Auto" makes the assistant reply in the language the user speaks. It is listed as a language
-- of the voices that speak many languages, so it can be selected in the console.
-- The first language of a voice is the default, so new agents that use Ava start with Auto.
-- Existing agents keep the language they have.
UPDATE `ai_tts_voice` SET `languages` = 'Auto, English' WHERE `id` = 'TTS_EdgeTTS0012' AND `languages` = 'English';
UPDATE `ai_tts_voice` SET `languages` = CONCAT(`languages`, ', Auto') WHERE `id` = 'TTS_OpenAITTS0001' AND `languages` <> '' AND `languages` NOT LIKE '%Auto%';
