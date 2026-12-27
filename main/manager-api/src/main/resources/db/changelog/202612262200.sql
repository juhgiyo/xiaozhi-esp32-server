-- Setting to turn off the built-in web search of OpenAI and use the search, weather, and news plugins instead.
-- Only used if the base URL is the one of OpenAI itself. Empty means on.
UPDATE `ai_model_provider`
SET `fields` = JSON_ARRAY_APPEND(COALESCE(`fields`, JSON_ARRAY()), '$',
    JSON_OBJECT('key', 'web_search', 'label', 'OpenAI web search (true or false, on if empty)', 'type', 'string'))
WHERE `id` = 'SYSTEM_LLM_openai'
  AND JSON_SEARCH(`fields`, 'one', 'web_search', NULL, '$[*].key') IS NULL;
