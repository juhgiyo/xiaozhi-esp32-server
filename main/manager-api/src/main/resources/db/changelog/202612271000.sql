-- OpenAI is the default LLM and vision model, so a new installation needs only an OpenAI API key.
-- If Zhipu AI, the previous default, has an API key, the installation is in use and its defaults stay.
-- Existing agents keep their models. Voice and speech recognition do not change.
INSERT INTO `ai_model_config` (`id`, `model_type`, `model_code`, `model_name`, `is_default`, `is_enabled`, `config_json`, `doc_link`, `remark`, `sort`) VALUES
('LLM_OpenAILLM', 'LLM', 'OpenAILLM', 'OpenAI', 0, 1, '{"type": "openai", "base_url": "https://api.openai.com/v1", "model_name": "gpt-5.4-mini", "api_key": "your-openai-api-key"}', 'https://platform.openai.com/api-keys', 'Get an API key at https://platform.openai.com/api-keys
It needs credits, which are separate from a ChatGPT subscription
Use the same key for the vision model', 0),
('VLLM_OpenAIVLLM', 'VLLM', 'OpenAIVLLM', 'OpenAI vision', 0, 1, '{"type": "openai", "base_url": "https://api.openai.com/v1", "model_name": "gpt-5.4-mini", "api_key": "your-openai-api-key"}', 'https://platform.openai.com/api-keys', 'Use the same API key as for the OpenAI LLM', 0);

-- Models of new agents
UPDATE `ai_agent_template` t JOIN `ai_model_config` z ON z.`id` = 'LLM_ChatGLMLLM'
SET t.`llm_model_id` = 'LLM_OpenAILLM'
WHERE t.`llm_model_id` = 'LLM_ChatGLMLLM' AND (COALESCE(JSON_UNQUOTE(JSON_EXTRACT(z.`config_json`, '$.api_key')), '') = '' OR JSON_UNQUOTE(JSON_EXTRACT(z.`config_json`, '$.api_key')) LIKE 'your-%' OR JSON_UNQUOTE(JSON_EXTRACT(z.`config_json`, '$.api_key')) LIKE '你的%');
UPDATE `ai_agent_template` t JOIN `ai_model_config` z ON z.`id` = 'VLLM_ChatGLMVLLM'
SET t.`vllm_model_id` = 'VLLM_OpenAIVLLM'
WHERE t.`vllm_model_id` = 'VLLM_ChatGLMVLLM' AND (COALESCE(JSON_UNQUOTE(JSON_EXTRACT(z.`config_json`, '$.api_key')), '') = '' OR JSON_UNQUOTE(JSON_EXTRACT(z.`config_json`, '$.api_key')) LIKE 'your-%' OR JSON_UNQUOTE(JSON_EXTRACT(z.`config_json`, '$.api_key')) LIKE '你的%');

-- LLM of the memory and intent options
UPDATE `ai_model_config` c JOIN `ai_model_config` z ON z.`id` = 'LLM_ChatGLMLLM'
SET c.`config_json` = JSON_SET(c.`config_json`, '$.llm', 'LLM_OpenAILLM')
WHERE c.`id` IN ('Intent_intent_llm', 'Memory_mem_local_short')
  AND JSON_UNQUOTE(JSON_EXTRACT(c.`config_json`, '$.llm')) = 'LLM_ChatGLMLLM' AND (COALESCE(JSON_UNQUOTE(JSON_EXTRACT(z.`config_json`, '$.api_key')), '') = '' OR JSON_UNQUOTE(JSON_EXTRACT(z.`config_json`, '$.api_key')) LIKE 'your-%' OR JSON_UNQUOTE(JSON_EXTRACT(z.`config_json`, '$.api_key')) LIKE '你的%');

-- Default models
UPDATE `ai_model_config` o JOIN `ai_model_config` z ON z.`id` = 'LLM_ChatGLMLLM'
SET o.`is_default` = 1, z.`is_default` = 0
WHERE o.`id` = 'LLM_OpenAILLM' AND z.`is_default` = 1 AND (COALESCE(JSON_UNQUOTE(JSON_EXTRACT(z.`config_json`, '$.api_key')), '') = '' OR JSON_UNQUOTE(JSON_EXTRACT(z.`config_json`, '$.api_key')) LIKE 'your-%' OR JSON_UNQUOTE(JSON_EXTRACT(z.`config_json`, '$.api_key')) LIKE '你的%');
UPDATE `ai_model_config` o JOIN `ai_model_config` z ON z.`id` = 'VLLM_ChatGLMVLLM'
SET o.`is_default` = 1, z.`is_default` = 0
WHERE o.`id` = 'VLLM_OpenAIVLLM' AND z.`is_default` = 1 AND (COALESCE(JSON_UNQUOTE(JSON_EXTRACT(z.`config_json`, '$.api_key')), '') = '' OR JSON_UNQUOTE(JSON_EXTRACT(z.`config_json`, '$.api_key')) LIKE 'your-%' OR JSON_UNQUOTE(JSON_EXTRACT(z.`config_json`, '$.api_key')) LIKE '你的%');

UPDATE `ai_model_config` SET `remark` = CONCAT('OpenAI shuts down tts-1, tts-1-hd, and gpt-4o-mini-tts on January 6, 2027. After that, this service does not work.
', COALESCE(`remark`, '')) WHERE `id` = 'TTS_OpenAITTS';
UPDATE `ai_model_config` SET `remark` = CONCAT('OpenAI shuts down gpt-4o-transcribe and gpt-4o-mini-transcribe on February 26, 2027.
', COALESCE(`remark`, '')) WHERE `id` = 'ASR_OpenaiASR';
