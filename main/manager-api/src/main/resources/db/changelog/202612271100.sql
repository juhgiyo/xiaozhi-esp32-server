-- Google shut down gemini-2.0-flash on June 1, 2026
UPDATE `ai_model_config` SET `config_json` = JSON_SET(`config_json`, '$.model_name', 'gemini-3.5-flash-lite')
WHERE `id` = 'LLM_GeminiLLM' AND JSON_UNQUOTE(JSON_EXTRACT(`config_json`, '$.model_name')) = 'gemini-2.0-flash';

UPDATE `ai_model_config` SET `doc_link` = 'https://aistudio.google.com/apikey', `remark` = 'Get an API key at https://aistudio.google.com/apikey
Google does not allow the Gemini API in services that people under 18 are likely to use
Without billing, Google may read the conversations and use them to improve its products
Gemini cannot look up weather or news here: the weather, news, and web search plugins are off' WHERE `id` = 'LLM_GeminiLLM';

INSERT INTO `ai_model_config` (`id`, `model_type`, `model_code`, `model_name`, `is_default`, `is_enabled`, `config_json`, `doc_link`, `remark`, `sort`) VALUES
('VLLM_GeminiVLLM', 'VLLM', 'GeminiVLLM', 'Google Gemini vision', 0, 1, '{"type": "openai", "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/", "model_name": "gemini-3.5-flash-lite", "api_key": "your-gemini-api-key"}', 'https://aistudio.google.com/apikey', 'Use the same API key as for the Google Gemini LLM
Google does not allow the Gemini API in services that people under 18 are likely to use', 1);
