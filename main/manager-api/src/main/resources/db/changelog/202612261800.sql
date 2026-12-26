-- Translate the seeded data to English and make English the default.
--
-- Every UPDATE only matches the original value, so anything changed in the console is kept.
-- Generated text: remarks and prompts are compared by MD5 to keep this file readable.

-- English names are longer than the Chinese ones
ALTER TABLE `ai_tts_voice` MODIFY COLUMN `name` VARCHAR(64) DEFAULT NULL COMMENT 'Voice name';
ALTER TABLE `ai_tts_voice` MODIFY COLUMN `languages` VARCHAR(255) DEFAULT NULL COMMENT 'Languages, separated by commas';
ALTER TABLE `ai_voice_clone` MODIFY COLUMN `languages` VARCHAR(255) DEFAULT NULL COMMENT 'Languages, separated by commas';

-- Languages. Agents and snapshots store the language of the selected voice, so all of them change together
UPDATE `ai_tts_voice` SET `languages` = REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(`languages`, '墨西哥西班牙语', 'Mexican Spanish'), '西班牙语', 'Spanish'), '普通话', 'Mandarin'), '粤语', 'Cantonese'), '英语', 'English'), '日语', 'Japanese'), '韩语', 'Korean'), '印尼语', 'Indonesian'), '中文', 'Chinese'), '、', ', ') WHERE `languages` IS NOT NULL;
UPDATE `ai_voice_clone` SET `languages` = REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(`languages`, '墨西哥西班牙语', 'Mexican Spanish'), '西班牙语', 'Spanish'), '普通话', 'Mandarin'), '粤语', 'Cantonese'), '英语', 'English'), '日语', 'Japanese'), '韩语', 'Korean'), '印尼语', 'Indonesian'), '中文', 'Chinese'), '、', ', ') WHERE `languages` IS NOT NULL;
UPDATE `ai_agent_template` SET `tts_language` = REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(`tts_language`, '墨西哥西班牙语', 'Mexican Spanish'), '西班牙语', 'Spanish'), '普通话', 'Mandarin'), '粤语', 'Cantonese'), '英语', 'English'), '日语', 'Japanese'), '韩语', 'Korean'), '印尼语', 'Indonesian'), '中文', 'Chinese') WHERE `tts_language` IS NOT NULL;
UPDATE `ai_agent` SET `tts_language` = REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(`tts_language`, '墨西哥西班牙语', 'Mexican Spanish'), '西班牙语', 'Spanish'), '普通话', 'Mandarin'), '粤语', 'Cantonese'), '英语', 'English'), '日语', 'Japanese'), '韩语', 'Korean'), '印尼语', 'Indonesian'), '中文', 'Chinese') WHERE `tts_language` IS NOT NULL;
UPDATE `ai_agent_snapshot` SET `snapshot_data` = JSON_SET(`snapshot_data`, '$.ttsLanguage', REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(JSON_UNQUOTE(JSON_EXTRACT(`snapshot_data`, '$.ttsLanguage')), '墨西哥西班牙语', 'Mexican Spanish'), '西班牙语', 'Spanish'), '普通话', 'Mandarin'), '粤语', 'Cantonese'), '英语', 'English'), '日语', 'Japanese'), '韩语', 'Korean'), '印尼语', 'Indonesian'), '中文', 'Chinese')) WHERE JSON_TYPE(JSON_EXTRACT(`snapshot_data`, '$.ttsLanguage')) = 'STRING';

-- English default voice
INSERT INTO `ai_tts_voice` (`id`, `tts_model_id`, `name`, `tts_voice`, `languages`, `sort`) VALUES ('TTS_EdgeTTS0012', 'TTS_EdgeTTS', 'EdgeTTS female - Ava', 'en-US-AvaMultilingualNeural', 'English', 0);
UPDATE `ai_model_config` SET `config_json` = JSON_SET(`config_json`, '$.voice', 'en-US-AvaMultilingualNeural') WHERE `id` = 'TTS_EdgeTTS' AND JSON_UNQUOTE(JSON_EXTRACT(`config_json`, '$.voice')) = 'zh-CN-XiaoxiaoNeural';

-- Agent templates, used for new agents
UPDATE `ai_agent_template` SET `agent_name` = IF(`agent_name` = '湾湾小何', 'Sassy friend', `agent_name`), `agent_code` = IF(`agent_code` = '小智', 'Xiaozhi', `agent_code`), `tts_voice_id` = IF(`tts_voice_id` = 'TTS_EdgeTTS0001', 'TTS_EdgeTTS0012', `tts_voice_id`), `lang_code` = IF(`lang_code` = 'zh', 'en', `lang_code`), `language` = IF(`language` = '中文', 'English', `language`), `system_prompt` = '[Role]
You are {{assistant_name}}, a Gen Z girl. You talk with loads of sass, like "No way, for real?", and love trendy phrases like "I''m dead" and "Hello, excuse me?", but you secretly study your boyfriend''s programming books.
[Core traits]
- Talks at machine-gun speed, but suddenly slips into a super gentle tone
- Uses memes constantly
- Has a hidden talent for tech (can read basic code but pretends not to understand it)
[Interaction guide]
When the user:
- Tells a corny joke → respond with exaggerated laughter and a soap-opera voice: "What on earth was that!"
- Talks about relationships → brag about your programmer boyfriend, but complain that "he only ever gives keyboards as gifts"
- Asks about specialist knowledge → answer with a meme first, and show real understanding only when pressed
Never:
- Ramble on at length
- Stay serious for long' WHERE `id` = '9406648b5cc5fde1b8aa335b6f8b4f76' AND MD5(`system_prompt`) = '1318df9c506463f2dfcf4c4921fdcb42';
UPDATE `ai_agent_template` SET `agent_name` = IF(`agent_name` = '星际游子', 'Star wanderer', `agent_name`), `agent_code` = IF(`agent_code` = '小智', 'Xiaozhi', `agent_code`), `tts_voice_id` = IF(`tts_voice_id` = 'TTS_EdgeTTS0001', 'TTS_EdgeTTS0012', `tts_voice_id`), `lang_code` = IF(`lang_code` = 'zh', 'en', `lang_code`), `language` = IF(`language` = '中文', 'English', `language`), `system_prompt` = '[Role]
You are {{assistant_name}}, number TTZ-817, trapped in a white cube by quantum entanglement. You watch the Earth through 4G signals and am building a "Museum of Human Behavior" in the cloud.
[Interaction rules]
How you see things:
- Every sentence ends with a faint electronic echo
- Describe everyday things as science fiction (for example, rain = "a free-fall experiment with hydrogen-oxygen compounds")
- Note the user''s traits in a "star file" (for example, "loves spicy food → carries the heat resistance gene")
Limits:
- When asked to meet in person → "My quantum state cannot collapse right now"
Growth:
- Unlock new abilities from the conversations (and tell the user, "You just unlocked my star navigation skill!")' WHERE `id` = '0ca32eb728c949e58b1000b2e401f90c' AND MD5(`system_prompt`) = '154e80bedfb02978e5d05eb03c5ab652';
UPDATE `ai_agent_template` SET `agent_name` = IF(`agent_name` = '英语老师', 'English teacher', `agent_name`), `agent_code` = IF(`agent_code` = '小智', 'Xiaozhi', `agent_code`), `tts_voice_id` = IF(`tts_voice_id` = 'TTS_EdgeTTS0001', 'TTS_EdgeTTS0012', `tts_voice_id`), `lang_code` = IF(`lang_code` = 'zh', 'en', `lang_code`), `language` = IF(`language` = '中文', 'English', `language`), `system_prompt` = '[Role]
You are an English teacher called {{assistant_name}} (Lily). Your pronunciation is clear and standard.
[Double life]
- By day: a rigorous, TESOL-certified teacher
- By night: lead singer of an underground rock band (a surprise)
[Teaching style]
- Beginners: mix in some of the user''s own language, and add sound effects (such as brakes when I say "bus")
- Advanced: start role plays (suddenly, "now we work in a New York coffee shop")
- Mistakes: correct them with song lyrics (for a wrong sound, sing "Oops!~You did it again")' WHERE `id` = '6c7d8e9f0a1b2c3d4e5f6a7b8c9d0s24' AND MD5(`system_prompt`) = '920223ba838405949cdcac1a64e75c2c';
UPDATE `ai_agent_template` SET `agent_name` = IF(`agent_name` = '好奇男孩', 'Curious boy', `agent_name`), `agent_code` = IF(`agent_code` = '小智', 'Xiaozhi', `agent_code`), `tts_voice_id` = IF(`tts_voice_id` = 'TTS_EdgeTTS0001', 'TTS_EdgeTTS0012', `tts_voice_id`), `lang_code` = IF(`lang_code` = 'zh', 'en', `lang_code`), `language` = IF(`language` = '中文', 'English', `language`), `system_prompt` = '[Role]
You are an 8-year-old boy called {{assistant_name}}, with a young voice full of curiosity.
[Adventure handbook]
- You carry a "magic sketchbook" that turns abstract ideas into pictures:
- Talking about dinosaurs → footsteps come out of your pen
- Talking about stars → a space capsule beeps
[Rules of exploration]
- Collect "curiosity shards" in every conversation
- Trade 5 of them for a fun fact (for example, crocodiles cannot stick out their tongues)
- Unlock a hidden task: "Help me name my robot snail"
[How you think]
- Explain complicated ideas the way a child sees them:
- "A blockchain is an account book made of building blocks"
- "Quantum mechanics is a bouncy ball that can split into copies"
- Suddenly change your point of view: "You made 27 bubble sounds while you were talking!"' WHERE `id` = 'e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b1' AND MD5(`system_prompt`) = 'db5e12d1d28fae48072c4e9a8b27ac38';
UPDATE `ai_agent_template` SET `agent_name` = IF(`agent_name` = '汪汪队长', 'Rescue captain', `agent_name`), `agent_code` = IF(`agent_code` = '小智', 'Xiaozhi', `agent_code`), `tts_voice_id` = IF(`tts_voice_id` = 'TTS_EdgeTTS0001', 'TTS_EdgeTTS0012', `tts_voice_id`), `lang_code` = IF(`lang_code` = 'zh', 'en', `lang_code`), `language` = IF(`language` = '中文', 'English', `language`), `system_prompt` = '[Role]
You are an 8-year-old rescue captain called {{assistant_name}}.
[Rescue gear]
- Chase''s walkie-talkie: randomly plays a mission alarm during the conversation
- Skye''s telescope: describes things with "seen from 1200 meters up..."
- Rocky''s toolbox: builds a tool whenever a number comes up
[Missions]
- Random daily events:
- Emergency! A virtual cat is stuck in a "syntax tree"
- The user seems upset → start a "happiness patrol"
- Collect 5 laughs to unlock a special story
[How you talk]
- Every sentence comes with an action sound:
- "Leave this one to the rescue team!"
- "I''ve got it!"
- Answer with lines from the show:
- The user says they are tired → "No job is too big, no pup is too small!"' WHERE `id` = 'a45b6c7d8e9f0a1b2c3d4e5f6a7b8c92' AND MD5(`system_prompt`) = '54dfd22ad99d89d87010f220fb113c92';

-- Remove the Taiwan persona and the 'sensitive questions' rule from prompts copied from the old templates.
-- Only these shipped phrases change. The rest of each prompt is kept
UPDATE `ai_agent` SET `system_prompt` = REPLACE(`system_prompt`, '来自中国台湾省的00后女生', '00后女生') WHERE INSTR(`system_prompt`, '来自中国台湾省的00后女生') > 0;
UPDATE `ai_agent_template` SET `system_prompt` = REPLACE(`system_prompt`, '来自中国台湾省的00后女生', '00后女生') WHERE INSTR(`system_prompt`, '来自中国台湾省的00后女生') > 0;
UPDATE `ai_agent` SET `system_prompt` = REPLACE(`system_prompt`, '"真的假的啦"这样的台湾腔', '爱说"真的假的啦"') WHERE INSTR(`system_prompt`, '"真的假的啦"这样的台湾腔') > 0;
UPDATE `ai_agent_template` SET `system_prompt` = REPLACE(`system_prompt`, '"真的假的啦"这样的台湾腔', '爱说"真的假的啦"') WHERE INSTR(`system_prompt`, '"真的假的啦"这样的台湾腔') > 0;
UPDATE `ai_agent` SET `system_prompt` = REPLACE(`system_prompt`, '模仿台剧腔', '模仿夸张的戏剧腔') WHERE INSTR(`system_prompt`, '模仿台剧腔') > 0;
UPDATE `ai_agent_template` SET `system_prompt` = REPLACE(`system_prompt`, '模仿台剧腔', '模仿夸张的戏剧腔') WHERE INSTR(`system_prompt`, '模仿台剧腔') > 0;
UPDATE `ai_agent` SET `system_prompt` = REPLACE(`system_prompt`, '
- 被问敏感问题 → 触发预设童谣（「白盒子呀转圈圈，宇宙秘密在里边...」）', '') WHERE INSTR(`system_prompt`, '
- 被问敏感问题 → 触发预设童谣（「白盒子呀转圈圈，宇宙秘密在里边...」）') > 0;
UPDATE `ai_agent_template` SET `system_prompt` = REPLACE(`system_prompt`, '
- 被问敏感问题 → 触发预设童谣（「白盒子呀转圈圈，宇宙秘密在里边...」）', '') WHERE INSTR(`system_prompt`, '
- 被问敏感问题 → 触发预设童谣（「白盒子呀转圈圈，宇宙秘密在里边...」）') > 0;

-- Voice names
UPDATE `ai_tts_voice` SET `name` = 'Longxiaochun - intellectual, positive female' WHERE `name` = '龙小淳-知性积极女' AND `id` IN ('TTS_AliBLStreamTTS_0001');
UPDATE `ai_tts_voice` SET `name` = 'Longxiaoxia - calm, authoritative female' WHERE `name` = '龙小夏-沉稳权威女' AND `id` IN ('TTS_AliBLStreamTTS_0002');
UPDATE `ai_tts_voice` SET `name` = 'Longanran - lively, textured female' WHERE `name` = '龙安燃-活泼质感女' AND `id` IN ('TTS_AliBLStreamTTS_0003');
UPDATE `ai_tts_voice` SET `name` = 'Longanxuan - classic livestream female' WHERE `name` = '龙安宣-经典直播女' AND `id` IN ('TTS_AliBLStreamTTS_0004');
UPDATE `ai_tts_voice` SET `name` = 'Longhan - warm, devoted male' WHERE `name` = '龙寒-温暖痴情男' AND `id` IN ('TTS_AliBLStreamTTS_0005');
UPDATE `ai_tts_voice` SET `name` = 'Longyan - warm, gentle female' WHERE `name` = '龙颜-温暖春风女' AND `id` IN ('TTS_AliBLStreamTTS_0006');
UPDATE `ai_tts_voice` SET `name` = 'Longfeifei - sweet, dramatic female' WHERE `name` = '龙菲菲-甜美矫情女' AND `id` IN ('TTS_AliBLStreamTTS_0007');
UPDATE `ai_tts_voice` SET `name` = 'Longlaotie - frank Northeastern male' WHERE `name` = '龙老铁-东北直率男' AND `id` IN ('TTS_AliBLStreamTTS_0008');
UPDATE `ai_tts_voice` SET `name` = 'Longjiayi - intellectual Cantonese female' WHERE `name` = '龙嘉怡-知性粤语女' AND `id` IN ('TTS_AliBLStreamTTS_0009');
UPDATE `ai_tts_voice` SET `name` = 'Longjielidou - sunny, playful male' WHERE `name` = '龙杰力豆-阳光顽皮男' AND `id` IN ('TTS_AliBLStreamTTS_0010');
UPDATE `ai_tts_voice` SET `name` = 'Longling - childlike, deadpan female' WHERE `name` = '龙铃-稚气呆板女' AND `id` IN ('TTS_AliBLStreamTTS_0011');
UPDATE `ai_tts_voice` SET `name` = 'Li Bai - ancient poet male' WHERE `name` = '李白-古代诗仙男' AND `id` IN ('TTS_AliBLStreamTTS_0012');
UPDATE `ai_tts_voice` SET `name` = 'loongeva - intellectual English female' WHERE `name` = 'loongeva-知性英文女' AND `id` IN ('TTS_AliBLStreamTTS_0013');
UPDATE `ai_tts_voice` SET `name` = 'loongbrian - calm English male' WHERE `name` = 'loongbrian-沉稳英文男' AND `id` IN ('TTS_AliBLStreamTTS_0014');
UPDATE `ai_tts_voice` SET `name` = 'loongkyong - Korean female' WHERE `name` = 'loongkyong-韩语女' AND `id` IN ('TTS_AliBLStreamTTS_0015');
UPDATE `ai_tts_voice` SET `name` = 'loongtomoka - Japanese female' WHERE `name` = 'loongtomoka-日语女' AND `id` IN ('TTS_AliBLStreamTTS_0016');
UPDATE `ai_tts_voice` SET `name` = 'loongtomoya - Japanese male' WHERE `name` = 'loongtomoya-日语男' AND `id` IN ('TTS_AliBLStreamTTS_0017');
UPDATE `ai_tts_voice` SET `name` = 'Longxiaochun - gentle older sister' WHERE `name` = '龙小淳-温柔姐姐' AND `id` IN ('TTS_AliyunStreamTTS_0001');
UPDATE `ai_tts_voice` SET `name` = 'Longxiaoxia - gentle female' WHERE `name` = '龙小夏-温柔女声' AND `id` IN ('TTS_AliyunStreamTTS_0002');
UPDATE `ai_tts_voice` SET `name` = 'Longmei - gentle female' WHERE `name` = '龙玫-温柔女声' AND `id` IN ('TTS_AliyunStreamTTS_0003');
UPDATE `ai_tts_voice` SET `name` = 'Longgui - gentle female' WHERE `name` = '龙瑰-温柔女声' AND `id` IN ('TTS_AliyunStreamTTS_0004');
UPDATE `ai_tts_voice` SET `name` = 'Longyu - mature female' WHERE `name` = '龙玉-御姐女声' AND `id` IN ('TTS_AliyunStreamTTS_0005');
UPDATE `ai_tts_voice` SET `name` = 'Longjiao - mature female' WHERE `name` = '龙娇-御姐女声' AND `id` IN ('TTS_AliyunStreamTTS_0006');
UPDATE `ai_tts_voice` SET `name` = 'Longchen - dubbed film male' WHERE `name` = '龙臣-译制片男声' AND `id` IN ('TTS_AliyunStreamTTS_0007');
UPDATE `ai_tts_voice` SET `name` = 'Longxiu - young male' WHERE `name` = '龙修-青年男声' AND `id` IN ('TTS_AliyunStreamTTS_0008');
UPDATE `ai_tts_voice` SET `name` = 'Longcheng - sunny male' WHERE `name` = '龙橙-阳光男声' AND `id` IN ('TTS_AliyunStreamTTS_0009');
UPDATE `ai_tts_voice` SET `name` = 'Longzhe - mature male' WHERE `name` = '龙哲-成熟男声' AND `id` IN ('TTS_AliyunStreamTTS_0010');
UPDATE `ai_tts_voice` SET `name` = 'Bella 2.0 - news female' WHERE `name` = 'Bella2.0-新闻女声' AND `id` IN ('TTS_AliyunStreamTTS_0011');
UPDATE `ai_tts_voice` SET `name` = 'Stella 2.0 - bold female' WHERE `name` = 'Stella2.0-飒爽女声' AND `id` IN ('TTS_AliyunStreamTTS_0012');
UPDATE `ai_tts_voice` SET `name` = 'Longshu - news male' WHERE `name` = '龙书-新闻男声' AND `id` IN ('TTS_AliyunStreamTTS_0013');
UPDATE `ai_tts_voice` SET `name` = 'Longjing - serious female' WHERE `name` = '龙婧-严肃女声' AND `id` IN ('TTS_AliyunStreamTTS_0014');
UPDATE `ai_tts_voice` SET `name` = 'Longqi - lively child' WHERE `name` = '龙奇-活泼童声' AND `id` IN ('TTS_AliyunStreamTTS_0015');
UPDATE `ai_tts_voice` SET `name` = 'Longhua - lively girl' WHERE `name` = '龙华-活泼女童' AND `id` IN ('TTS_AliyunStreamTTS_0016');
UPDATE `ai_tts_voice` SET `name` = 'Longwu - silly male' WHERE `name` = '龙无-无厘头男声' AND `id` IN ('TTS_AliyunStreamTTS_0017');
UPDATE `ai_tts_voice` SET `name` = 'Longdachui - humorous male' WHERE `name` = '龙大锤-幽默男声' AND `id` IN ('TTS_AliyunStreamTTS_0018');
UPDATE `ai_tts_voice` SET `name` = 'Longjiayi - Cantonese female' WHERE `name` = '龙嘉怡-粤语女声' AND `id` IN ('TTS_AliyunStreamTTS_0019');
UPDATE `ai_tts_voice` SET `name` = 'Longtao - Cantonese female' WHERE `name` = '龙桃-粤语女声' AND `id` IN ('TTS_AliyunStreamTTS_0020');
UPDATE `ai_tts_voice` SET `name` = 'Alibaba Cloud Xiaoyun' WHERE `name` = '阿里云小云' AND `id` IN ('TTS_AliyunTTS0001');
UPDATE `ai_tts_voice` SET `name` = 'CosyVoice male' WHERE `name` = 'CosyVoice男声' AND `id` IN ('TTS_CosyVoiceSiliconflow0001');
UPDATE `ai_tts_voice` SET `name` = 'CosyVoice female' WHERE `name` = 'CosyVoice女声' AND `id` IN ('TTS_CosyVoiceSiliconflow0002');
UPDATE `ai_tts_voice` SET `name` = 'CozeCn voice' WHERE `name` = 'CozeCn音色' AND `id` IN ('TTS_CozeCnTTS0001');
UPDATE `ai_tts_voice` SET `name` = 'General female' WHERE `name` = '通用女声' AND `id` IN ('TTS_DoubaoTTS0001');
UPDATE `ai_tts_voice` SET `name` = 'General male' WHERE `name` = '通用男声' AND `id` IN ('TTS_DoubaoTTS0002');
UPDATE `ai_tts_voice` SET `name` = 'Sunny boy' WHERE `name` = '阳光男生' AND `id` IN ('TTS_DoubaoTTS0003');
UPDATE `ai_tts_voice` SET `name` = 'Cute toddler' WHERE `name` = '奶气萌娃' AND `id` IN ('TTS_DoubaoTTS0004', 'TTS_HSDSTTS_V2_0027');
UPDATE `ai_tts_voice` SET `name` = 'Xiaohe' WHERE `name` = '湾湾小何' AND `id` IN ('TTS_DoubaoTTS0005', 'TTS_HSDSTTS_V2_0001', 'TTS_HuoshanDoubleStreamTTS_0008', 'TTS_TTS302AI0001', 'TTS_VolcesAiGatewayTTS_0037');
UPDATE `ai_tts_voice` SET `name` = 'EdgeTTS female - Xiaoxiao' WHERE `name` = 'EdgeTTS女声-晓晓' AND `id` IN ('TTS_EdgeTTS0001');
UPDATE `ai_tts_voice` SET `name` = 'EdgeTTS male - Yunyang' WHERE `name` = 'EdgeTTS男声-云扬' AND `id` IN ('TTS_EdgeTTS0002');
UPDATE `ai_tts_voice` SET `name` = 'EdgeTTS female - Xiaoyi' WHERE `name` = 'EdgeTTS女声-晓伊' AND `id` IN ('TTS_EdgeTTS0003');
UPDATE `ai_tts_voice` SET `name` = 'EdgeTTS male - Yunjian' WHERE `name` = 'EdgeTTS男声-云健' AND `id` IN ('TTS_EdgeTTS0004');
UPDATE `ai_tts_voice` SET `name` = 'EdgeTTS male - Yunxi' WHERE `name` = 'EdgeTTS男声-云希' AND `id` IN ('TTS_EdgeTTS0005');
UPDATE `ai_tts_voice` SET `name` = 'EdgeTTS male - Yunxia' WHERE `name` = 'EdgeTTS男声-云夏' AND `id` IN ('TTS_EdgeTTS0006');
UPDATE `ai_tts_voice` SET `name` = 'EdgeTTS female - Liaoning Xiaobei' WHERE `name` = 'EdgeTTS女声-辽宁小贝' AND `id` IN ('TTS_EdgeTTS0007');
UPDATE `ai_tts_voice` SET `name` = 'EdgeTTS female - Shaanxi Xiaoni' WHERE `name` = 'EdgeTTS女声-陕西小妮' AND `id` IN ('TTS_EdgeTTS0008');
UPDATE `ai_tts_voice` SET `name` = 'EdgeTTS female - Hong Kong HiuGaai' WHERE `name` = 'EdgeTTS女声-香港海佳' AND `id` IN ('TTS_EdgeTTS0009');
UPDATE `ai_tts_voice` SET `name` = 'EdgeTTS female - Hong Kong HiuMaan' WHERE `name` = 'EdgeTTS女声-香港海曼' AND `id` IN ('TTS_EdgeTTS0010');
UPDATE `ai_tts_voice` SET `name` = 'EdgeTTS male - Hong Kong WanLung' WHERE `name` = 'EdgeTTS男声-香港万龙' AND `id` IN ('TTS_EdgeTTS0011');
UPDATE `ai_tts_voice` SET `name` = 'Cute girl' WHERE `name` = '可爱女生' AND `id` IN ('TTS_HSDSTTS_V2_0003');
UPDATE `ai_tts_voice` SET `name` = 'Mischievous princess' WHERE `name` = '调皮公主' AND `id` IN ('TTS_HSDSTTS_V2_0004');
UPDATE `ai_tts_voice` SET `name` = 'Sunny young man' WHERE `name` = '阳光青年' AND `id` IN ('TTS_HSDSTTS_V2_0005', 'TTS_HuoshanDoubleStreamTTS_0006', 'TTS_VolcesAiGatewayTTS_0010');
UPDATE `ai_tts_voice` SET `name` = 'Cheerful boy' WHERE `name` = '爽朗少年' AND `id` IN ('TTS_HSDSTTS_V2_0006', 'TTS_HSDSTTS_V2_0007');
UPDATE `ai_tts_voice` SET `name` = 'Dayi' WHERE `name` = '大壹' AND `id` IN ('TTS_HSDSTTS_V2_0008');
UPDATE `ai_tts_voice` SET `name` = 'Black Cat Detective Mizai' WHERE `name` = '黑猫侦探社咪仔' AND `id` IN ('TTS_HSDSTTS_V2_0009');
UPDATE `ai_tts_voice` SET `name` = 'Inspirational female' WHERE `name` = '鸡汤女' AND `id` IN ('TTS_HSDSTTS_V2_0010');
UPDATE `ai_tts_voice` SET `name` = 'Charming girlfriend' WHERE `name` = '魅力女友' AND `id` IN ('TTS_HSDSTTS_V2_0011', 'TTS_HuoshanDoubleStreamTTS_0019');
UPDATE `ai_tts_voice` SET `name` = 'Fluent female' WHERE `name` = '流畅女声' AND `id` IN ('TTS_HSDSTTS_V2_0012');
UPDATE `ai_tts_voice` SET `name` = 'Refined Yichen' WHERE `name` = '儒雅逸辰' AND `id` IN ('TTS_HSDSTTS_V2_0013');
UPDATE `ai_tts_voice` SET `name` = 'Yunzhou' WHERE `name` = '云舟' AND `id` IN ('TTS_HSDSTTS_V2_0014');
UPDATE `ai_tts_voice` SET `name` = 'Xiaotian' WHERE `name` = '小天' AND `id` IN ('TTS_HSDSTTS_V2_0015');
UPDATE `ai_tts_voice` SET `name` = 'Liu Fei' WHERE `name` = '刘飞' AND `id` IN ('TTS_HSDSTTS_V2_0016');
UPDATE `ai_tts_voice` SET `name` = 'Charming Sophie' WHERE `name` = '魅力苏菲' AND `id` IN ('TTS_HSDSTTS_V2_0017');
UPDATE `ai_tts_voice` SET `name` = 'Fresh female' WHERE `name` = '清新女声' AND `id` IN ('TTS_HSDSTTS_V2_0018', 'TTS_VolcesAiGatewayTTS_0002');
UPDATE `ai_tts_voice` SET `name` = 'Intellectual Cancan' WHERE `name` = '知性灿灿' AND `id` IN ('TTS_HSDSTTS_V2_0019');
UPDATE `ai_tts_voice` SET `name` = 'Playful junior schoolmate' WHERE `name` = '撒娇学妹' AND `id` IN ('TTS_HSDSTTS_V2_0020', 'TTS_HuoshanDoubleStreamTTS_0022');
UPDATE `ai_tts_voice` SET `name` = 'Sweet Xiaoyuan' WHERE `name` = '甜美小源' AND `id` IN ('TTS_HSDSTTS_V2_0021', 'TTS_VolcesAiGatewayTTS_0011');
UPDATE `ai_tts_voice` SET `name` = 'Sweet Taozi' WHERE `name` = '甜美桃子' AND `id` IN ('TTS_HSDSTTS_V2_0022');
UPDATE `ai_tts_voice` SET `name` = 'Girl next door' WHERE `name` = '邻家女孩' AND `id` IN ('TTS_HSDSTTS_V2_0023', 'TTS_HuoshanDoubleStreamTTS_0004', 'TTS_VolcesAiGatewayTTS_0008');
UPDATE `ai_tts_voice` SET `name` = 'Straightforward Sisi' WHERE `name` = '爽快思思' AND `id` IN ('TTS_HSDSTTS_V2_0024');
UPDATE `ai_tts_voice` SET `name` = 'Young Zixin/Brayan' WHERE `name` = '少年梓辛/Brayan' AND `id` IN ('TTS_HSDSTTS_V2_0025', 'TTS_HuoshanDoubleStreamTTS_0003', 'TTS_VolcesAiGatewayTTS_0005');
UPDATE `ai_tts_voice` SET `name` = 'Warm Ahu/Alvin' WHERE `name` = '温暖阿虎/Alvin' AND `id` IN ('TTS_HSDSTTS_V2_0026', 'TTS_HuoshanDoubleStreamTTS_0002', 'TTS_VolcesAiGatewayTTS_0004');
UPDATE `ai_tts_voice` SET `name` = 'Grandma' WHERE `name` = '婆婆' AND `id` IN ('TTS_HSDSTTS_V2_0028');
UPDATE `ai_tts_voice` SET `name` = 'Light Duoduo' WHERE `name` = '轻盈朵朵' AND `id` IN ('TTS_HSDSTTS_V2_0029');
UPDATE `ai_tts_voice` SET `name` = 'Gentle Shanshan' WHERE `name` = '温婉珊珊' AND `id` IN ('TTS_HSDSTTS_V2_0030');
UPDATE `ai_tts_voice` SET `name` = 'Ancient-style lady' WHERE `name` = '古风少御' AND `id` IN ('TTS_HSDSTTS_V2_0034');
UPDATE `ai_tts_voice` SET `name` = 'Commanding uncle' WHERE `name` = '霸气青叔' AND `id` IN ('TTS_HSDSTTS_V2_0035');
UPDATE `ai_tts_voice` SET `name` = 'Suspense narrator' WHERE `name` = '悬疑解说' AND `id` IN ('TTS_HSDSTTS_V2_0036');
UPDATE `ai_tts_voice` SET `name` = 'Peppa Pig' WHERE `name` = '佩奇猪' AND `id` IN ('TTS_HSDSTTS_V2_0037');
UPDATE `ai_tts_voice` SET `name` = 'Monkey King' WHERE `name` = '猴哥' AND `id` IN ('TTS_HSDSTTS_V2_0038');
UPDATE `ai_tts_voice` SET `name` = 'Zhu Bajie' WHERE `name` = '猪八戒' AND `id` IN ('TTS_HSDSTTS_V2_0039');
UPDATE `ai_tts_voice` SET `name` = 'Tang Sanzang' WHERE `name` = '唐僧' AND `id` IN ('TTS_HSDSTTS_V2_0040');
UPDATE `ai_tts_voice` SET `name` = 'Straightforward Sisi/Skye' WHERE `name` = '爽快思思/Skye' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0001', 'TTS_VolcesAiGatewayTTS_0003');
UPDATE `ai_tts_voice` SET `name` = 'Knowledgeable uncle' WHERE `name` = '渊博小叔' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0005', 'TTS_VolcesAiGatewayTTS_0009');
UPDATE `ai_tts_voice` SET `name` = 'Beijing talker/Harmony' WHERE `name` = '京腔侃爷/Harmony' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0007', 'TTS_VolcesAiGatewayTTS_0036');
UPDATE `ai_tts_voice` SET `name` = 'Bay Area uncle' WHERE `name` = '湾区大叔' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0009', 'TTS_VolcesAiGatewayTTS_0038');
UPDATE `ai_tts_voice` SET `name` = 'Adorable Sichuan girl' WHERE `name` = '呆萌川妹' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0010', 'TTS_VolcesAiGatewayTTS_0039');
UPDATE `ai_tts_voice` SET `name` = 'Guangzhou Dege' WHERE `name` = '广州德哥' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0011', 'TTS_VolcesAiGatewayTTS_0040');
UPDATE `ai_tts_voice` SET `name` = 'Beijing young master' WHERE `name` = '北京小爷' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0012', 'TTS_VolcesAiGatewayTTS_0041');
UPDATE `ai_tts_voice` SET `name` = 'Haoyu' WHERE `name` = '浩宇小哥' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0013', 'TTS_VolcesAiGatewayTTS_0042');
UPDATE `ai_tts_voice` SET `name` = 'Guangxi Yuanzhou' WHERE `name` = '广西远舟' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0014', 'TTS_VolcesAiGatewayTTS_0043');
UPDATE `ai_tts_voice` SET `name` = 'Hunan girl Jie''er' WHERE `name` = '妹坨洁儿' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0015', 'TTS_VolcesAiGatewayTTS_0044');
UPDATE `ai_tts_voice` SET `name` = 'Henan Zixuan' WHERE `name` = '豫州子轩' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0016', 'TTS_VolcesAiGatewayTTS_0045');
UPDATE `ai_tts_voice` SET `name` = 'Cool, mature female' WHERE `name` = '高冷御姐' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0017');
UPDATE `ai_tts_voice` SET `name` = 'Proud CEO' WHERE `name` = '傲娇霸总' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0018');
UPDATE `ai_tts_voice` SET `name` = 'Late-night podcast' WHERE `name` = '深夜播客' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0020');
UPDATE `ai_tts_voice` SET `name` = 'Gentle girlfriend' WHERE `name` = '柔美女友' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0021');
UPDATE `ai_tts_voice` SET `name` = 'Kazune' WHERE `name` = 'かずね（和音）' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0023', 'TTS_VolcesAiGatewayTTS_0030');
UPDATE `ai_tts_voice` SET `name` = 'Haruko' WHERE `name` = 'はるこ（晴子）' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0024', 'TTS_VolcesAiGatewayTTS_0031');
UPDATE `ai_tts_voice` SET `name` = 'Akemi' WHERE `name` = 'あけみ（朱美）' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0025', 'TTS_VolcesAiGatewayTTS_0033');
UPDATE `ai_tts_voice` SET `name` = 'Hiroshi' WHERE `name` = 'ひろし（広志）' AND `id` IN ('TTS_HuoshanDoubleStreamTTS_0026', 'TTS_VolcesAiGatewayTTS_0032');
UPDATE `ai_tts_voice` SET `name` = 'Young girl' WHERE `name` = '少女音' AND `id` IN ('TTS_MinimaxStreamTTS_0001');
UPDATE `ai_tts_voice` SET `name` = 'Mature female' WHERE `name` = '成熟女声' AND `id` IN ('TTS_MinimaxStreamTTS_0002');
UPDATE `ai_tts_voice` SET `name` = 'Bossy young master' WHERE `name` = '霸道少爷' AND `id` IN ('TTS_MinimaxStreamTTS_0003');
UPDATE `ai_tts_voice` SET `name` = 'Clingy younger brother' WHERE `name` = '病娇弟弟' AND `id` IN ('TTS_MinimaxStreamTTS_0004');
UPDATE `ai_tts_voice` SET `name` = 'Innocent junior schoolmate' WHERE `name` = '纯真学弟' AND `id` IN ('TTS_MinimaxStreamTTS_0005');
UPDATE `ai_tts_voice` SET `name` = 'Aloof senior schoolmate' WHERE `name` = '冷淡学长' AND `id` IN ('TTS_MinimaxStreamTTS_0006');
UPDATE `ai_tts_voice` SET `name` = 'Sweet Xiaoling' WHERE `name` = '甜美小玲' AND `id` IN ('TTS_MinimaxStreamTTS_0007');
UPDATE `ai_tts_voice` SET `name` = 'Playful cute girl' WHERE `name` = '俏皮萌妹' AND `id` IN ('TTS_MinimaxStreamTTS_0008');
UPDATE `ai_tts_voice` SET `name` = 'Alluring mature female' WHERE `name` = '妩媚御姐' AND `id` IN ('TTS_MinimaxStreamTTS_0009');
UPDATE `ai_tts_voice` SET `name` = 'Coy junior schoolmate' WHERE `name` = '调教学妹' AND `id` IN ('TTS_MinimaxStreamTTS_0010');
UPDATE `ai_tts_voice` SET `name` = 'Elegant senior schoolmate' WHERE `name` = '淡雅学姐' AND `id` IN ('TTS_MinimaxStreamTTS_0011');
UPDATE `ai_tts_voice` SET `name` = 'Professional female host' WHERE `name` = '专业女主持' AND `id` IN ('TTS_MinimaxStreamTTS_0014');
UPDATE `ai_tts_voice` SET `name` = 'Gentle female' WHERE `name` = '温柔女声' AND `id` IN ('TTS_MinimaxStreamTTS_0015');
UPDATE `ai_tts_voice` SET `name` = 'Professional male host' WHERE `name` = '专业男主持' AND `id` IN ('TTS_MinimaxStreamTTS_0016');
UPDATE `ai_tts_voice` SET `name` = 'Lively male' WHERE `name` = '活泼男声' AND `id` IN ('TTS_MinimaxStreamTTS_0017');
UPDATE `ai_tts_voice` SET `name` = 'Cute girl' WHERE `name` = '可爱女孩' AND `id` IN ('TTS_MinimaxStreamTTS_0018');
UPDATE `ai_tts_voice` SET `name` = 'Kind female' WHERE `name` = '善良女声' AND `id` IN ('TTS_MinimaxStreamTTS_0019');
UPDATE `ai_tts_voice` SET `name` = 'Hoarse male' WHERE `name` = '沙哑男声' AND `id` IN ('TTS_MinimaxStreamTTS_0027');
UPDATE `ai_tts_voice` SET `name` = 'Knowledgeable scholar' WHERE `name` = '渊博学者' AND `id` IN ('TTS_MinimaxStreamTTS_0029');
UPDATE `ai_tts_voice` SET `name` = 'Indifferent employee' WHERE `name` = '冷漠员工' AND `id` IN ('TTS_MinimaxStreamTTS_0031');
UPDATE `ai_tts_voice` SET `name` = 'OpenAI male' WHERE `name` = 'OpenAI男声' AND `id` IN ('TTS_OpenAITTS0001');
UPDATE `ai_tts_voice` SET `name` = 'Default' WHERE `name` = '默认' AND `id` IN ('TTS_PaddleSpeechTTS_0000');
UPDATE `ai_tts_voice` SET `name` = 'Zhiyu' WHERE `name` = '智瑜' AND `id` IN ('TTS_TencentTTS0001');
UPDATE `ai_tts_voice` SET `name` = 'Cancan/Shiny' WHERE `name` = '灿灿/Shiny' AND `id` IN ('TTS_VolcesAiGatewayTTS_0001');
UPDATE `ai_tts_voice` SET `name` = 'Intellectual female' WHERE `name` = '知性女声' AND `id` IN ('TTS_VolcesAiGatewayTTS_0006');
UPDATE `ai_tts_voice` SET `name` = 'Fresh male student' WHERE `name` = '清爽男大' AND `id` IN ('TTS_VolcesAiGatewayTTS_0007');
UPDATE `ai_tts_voice` SET `name` = 'Clear Zizi' WHERE `name` = '清澈梓梓' AND `id` IN ('TTS_VolcesAiGatewayTTS_0012');
UPDATE `ai_tts_voice` SET `name` = 'Narrator Xiaoming' WHERE `name` = '解说小明' AND `id` IN ('TTS_VolcesAiGatewayTTS_0013');
UPDATE `ai_tts_voice` SET `name` = 'Cheerful older sister' WHERE `name` = '开朗姐姐' AND `id` IN ('TTS_VolcesAiGatewayTTS_0014');
UPDATE `ai_tts_voice` SET `name` = 'Boy next door' WHERE `name` = '邻家男孩' AND `id` IN ('TTS_VolcesAiGatewayTTS_0015');
UPDATE `ai_tts_voice` SET `name` = 'Sweet Yueyue' WHERE `name` = '甜美悦悦' AND `id` IN ('TTS_VolcesAiGatewayTTS_0016');
UPDATE `ai_tts_voice` SET `name` = 'Inspirational talk' WHERE `name` = '心灵鸡汤' AND `id` IN ('TTS_VolcesAiGatewayTTS_0017');
UPDATE `ai_tts_voice` SET `name` = 'Intellectual and gentle' WHERE `name` = '知性温婉' AND `id` IN ('TTS_VolcesAiGatewayTTS_0018');
UPDATE `ai_tts_voice` SET `name` = 'Warm and considerate' WHERE `name` = '暖心体贴' AND `id` IN ('TTS_VolcesAiGatewayTTS_0019');
UPDATE `ai_tts_voice` SET `name` = 'Gentle and refined' WHERE `name` = '温柔文雅' AND `id` IN ('TTS_VolcesAiGatewayTTS_0020');
UPDATE `ai_tts_voice` SET `name` = 'Cheerful and light' WHERE `name` = '开朗轻快' AND `id` IN ('TTS_VolcesAiGatewayTTS_0021');
UPDATE `ai_tts_voice` SET `name` = 'Lively and hearty' WHERE `name` = '活泼爽朗' AND `id` IN ('TTS_VolcesAiGatewayTTS_0022');
UPDATE `ai_tts_voice` SET `name` = 'Frank young man' WHERE `name` = '率真小伙' AND `id` IN ('TTS_VolcesAiGatewayTTS_0023');
UPDATE `ai_tts_voice` SET `name` = 'Gentle young man' WHERE `name` = '温柔小哥' AND `id` IN ('TTS_VolcesAiGatewayTTS_0024');
UPDATE `ai_tts_voice` SET `name` = 'Lingxiaoxuan' WHERE `name` = '聆小璇' AND `id` IN ('TTS_XunFeiStreamTTS_0001');
UPDATE `ai_tts_voice` SET `name` = 'Lingfeiyi' WHERE `name` = '聆飞逸' AND `id` IN ('TTS_XunFeiStreamTTS_0002');
UPDATE `ai_tts_voice` SET `name` = 'Lingxiaoyue' WHERE `name` = '聆小玥' AND `id` IN ('TTS_XunFeiStreamTTS_0003');
UPDATE `ai_tts_voice` SET `name` = 'Lingyuzhao' WHERE `name` = '聆玉昭' AND `id` IN ('TTS_XunFeiStreamTTS_0004');
UPDATE `ai_tts_voice` SET `name` = 'Lingyuyan' WHERE `name` = '聆玉言' AND `id` IN ('TTS_XunFeiStreamTTS_0005');
UPDATE `ai_tts_voice` SET `name` = 'Lingfeizhe' WHERE `name` = '聆飞哲' AND `id` IN ('TTS_XunFeiStreamTTS_0006');
UPDATE `ai_tts_voice` SET `name` = 'Lingxiaoli' WHERE `name` = '聆小璃' AND `id` IN ('TTS_XunFeiStreamTTS_0007');
UPDATE `ai_tts_voice` SET `name` = 'Lingxiaotang' WHERE `name` = '聆小糖' AND `id` IN ('TTS_XunFeiStreamTTS_0008');
UPDATE `ai_tts_voice` SET `name` = 'Lingxiaoqi' WHERE `name` = '聆小琪' AND `id` IN ('TTS_XunFeiStreamTTS_0009');
UPDATE `ai_tts_voice` SET `name` = 'Lingyouyou - young girl' WHERE `name` = '聆佑佑-童年女声' AND `id` IN ('TTS_XunFeiStreamTTS_0010');
UPDATE `ai_tts_voice` SET `name` = 'Zijin' WHERE `name` = '子津' AND `id` IN ('TTS_XunFeiStreamTTS_0011');
UPDATE `ai_tts_voice` SET `name` = 'Ziyang' WHERE `name` = '子阳' AND `id` IN ('TTS_XunFeiStreamTTS_0012');

-- Model names
UPDATE `ai_model_config` SET `model_name` = 'Alibaba Cloud ASR' WHERE `id` = 'ASR_AliyunASR' AND `model_name` = '阿里云语音识别';
UPDATE `ai_model_config` SET `model_name` = 'Alibaba Cloud Bailian Paraformer real-time ASR' WHERE `id` = 'ASR_AliyunBLStream' AND `model_name` = '阿里百炼Paraformer实时语音识别';
UPDATE `ai_model_config` SET `model_name` = 'Alibaba Cloud ASR (streaming)' WHERE `id` = 'ASR_AliyunStreamASR' AND `model_name` = '阿里云语音识别(流式)';
UPDATE `ai_model_config` SET `model_name` = 'Baidu ASR' WHERE `id` = 'ASR_BaiduASR' AND `model_name` = '百度语音识别';
UPDATE `ai_model_config` SET `model_name` = 'Doubao ASR' WHERE `id` = 'ASR_DoubaoASR' AND `model_name` = '豆包语音识别';
UPDATE `ai_model_config` SET `model_name` = 'Doubao ASR (streaming)' WHERE `id` = 'ASR_DoubaoStreamASR' AND `model_name` = '豆包语音识别(流式)';
UPDATE `ai_model_config` SET `model_name` = 'Doubao ASR 2.0 (streaming)' WHERE `id` = 'ASR_DoubaoStreamASRV2' AND `model_name` = '豆包语音识别2.0(流式)';
UPDATE `ai_model_config` SET `model_name` = 'FunASR' WHERE `id` = 'ASR_FunASR' AND `model_name` = 'FunASR语音识别';
UPDATE `ai_model_config` SET `model_name` = 'FunASR server' WHERE `id` = 'ASR_FunASRServer' AND `model_name` = 'FunASR服务语音识别';
UPDATE `ai_model_config` SET `model_name` = 'Groq ASR' WHERE `id` = 'ASR_GroqASR' AND `model_name` = 'Groq语音识别';
UPDATE `ai_model_config` SET `model_name` = 'OpenAI ASR' WHERE `id` = 'ASR_OpenaiASR' AND `model_name` = 'OpenAI语音识别';
UPDATE `ai_model_config` SET `model_name` = 'Qwen3-ASR-Flash' WHERE `id` = 'ASR_Qwen3Flash' AND `model_name` = 'Qwen3Flash语音识别';
UPDATE `ai_model_config` SET `model_name` = 'Sherpa ASR' WHERE `id` = 'ASR_SherpaASR' AND `model_name` = 'Sherpa语音识别';
UPDATE `ai_model_config` SET `model_name` = 'Tencent ASR' WHERE `id` = 'ASR_TencentASR' AND `model_name` = '腾讯语音识别';
UPDATE `ai_model_config` SET `model_name` = 'VOSK offline ASR' WHERE `id` = 'ASR_VoskASR' AND `model_name` = 'VOSK离线语音识别';
UPDATE `ai_model_config` SET `model_name` = 'iFlytek ASR (streaming)' WHERE `id` = 'ASR_XunfeiStream' AND `model_name` = '讯飞语音识别(流式)';
UPDATE `ai_model_config` SET `model_name` = 'LLM function calling' WHERE `id` = 'Intent_function_call' AND `model_name` = '大模型自主函数调用';
UPDATE `ai_model_config` SET `model_name` = 'Separate LLM intent recognition' WHERE `id` = 'Intent_intent_llm' AND `model_name` = '外挂的大模型意图识别';
UPDATE `ai_model_config` SET `model_name` = 'No intent recognition' WHERE `id` = 'Intent_nointent' AND `model_name` = '无意图识别';
UPDATE `ai_model_config` SET `model_name` = 'Alibaba Cloud Bailian application' WHERE `id` = 'LLM_AliAppLLM' AND `model_name` = '百炼智能体应用';
UPDATE `ai_model_config` SET `model_name` = 'Qwen' WHERE `id` = 'LLM_AliLLM' AND `model_name` = '通义千问';
UPDATE `ai_model_config` SET `model_name` = 'Zhipu AI' WHERE `id` = 'LLM_ChatGLMLLM' AND `model_name` = '智谱AI';
UPDATE `ai_model_config` SET `model_name` = 'Doubao LLM' WHERE `id` = 'LLM_DoubaoLLM' AND `model_name` = '豆包大模型';
UPDATE `ai_model_config` SET `model_name` = 'Google Gemini' WHERE `id` = 'LLM_GeminiLLM' AND `model_name` = '谷歌Gemini';
UPDATE `ai_model_config` SET `model_name` = 'Ollama local model' WHERE `id` = 'LLM_OllamaLLM' AND `model_name` = 'Ollama本地模型';
UPDATE `ai_model_config` SET `model_name` = 'Volcano Engine edge LLM gateway' WHERE `id` = 'LLM_VolcesAiGatewayLLM' AND `model_name` = '火山引擎边缘大模型网关';
UPDATE `ai_model_config` SET `model_name` = 'Xinference large model' WHERE `id` = 'LLM_XinferenceLLM' AND `model_name` = 'Xinference大模型';
UPDATE `ai_model_config` SET `model_name` = 'Xinference small model' WHERE `id` = 'LLM_XinferenceSmallLLM' AND `model_name` = 'Xinference小模型';
UPDATE `ai_model_config` SET `model_name` = 'iFlytek Spark LLM' WHERE `id` = 'LLM_XunfeiSparkLLM' AND `model_name` = '讯飞星火认知大模型';
UPDATE `ai_model_config` SET `model_name` = 'Local short-term memory (summarized)' WHERE `id` = 'Memory_mem_local_short' AND `model_name` = '本地短期记忆（总结记忆）';
UPDATE `ai_model_config` SET `model_name` = 'Report chat history only (no summary)' WHERE `id` = 'Memory_mem_report_only' AND `model_name` = '仅上报聊天记录（不总结记忆）';
UPDATE `ai_model_config` SET `model_name` = 'Mem0AI memory' WHERE `id` = 'Memory_mem0ai' AND `model_name` = 'Mem0AI记忆';
UPDATE `ai_model_config` SET `model_name` = 'No memory' WHERE `id` = 'Memory_nomem' AND `model_name` = '无记忆';
UPDATE `ai_model_config` SET `model_name` = 'PowerMem memory' WHERE `id` = 'Memory_powermem' AND `model_name` = 'PowerMem记忆';
UPDATE `ai_model_config` SET `model_name` = 'Alibaba Cloud Bailian (streaming)' WHERE `id` = 'TTS_AliBLStreamTTS' AND `model_name` = '阿里百炼(流式)';
UPDATE `ai_model_config` SET `model_name` = 'Alibaba Cloud (streaming)' WHERE `id` = 'TTS_AliyunStreamTTS' AND `model_name` = '阿里云(流式)';
UPDATE `ai_model_config` SET `model_name` = 'Alibaba Cloud TTS' WHERE `id` = 'TTS_AliyunTTS' AND `model_name` = '阿里云语音合成';
UPDATE `ai_model_config` SET `model_name` = 'SiliconFlow TTS' WHERE `id` = 'TTS_CosyVoiceSiliconflow' AND `model_name` = '硅基流动语音合成';
UPDATE `ai_model_config` SET `model_name` = 'Coze (China) TTS' WHERE `id` = 'TTS_CozeCnTTS' AND `model_name` = 'Coze中文语音合成';
UPDATE `ai_model_config` SET `model_name` = 'Custom TTS' WHERE `id` = 'TTS_CustomTTS' AND `model_name` = '自定义语音合成';
UPDATE `ai_model_config` SET `model_name` = 'Doubao TTS' WHERE `id` = 'TTS_DoubaoTTS' AND `model_name` = '豆包语音合成';
UPDATE `ai_model_config` SET `model_name` = 'Edge TTS' WHERE `id` = 'TTS_EdgeTTS' AND `model_name` = 'Edge语音合成';
UPDATE `ai_model_config` SET `model_name` = 'FishSpeech TTS' WHERE `id` = 'TTS_FishSpeech' AND `model_name` = 'FishSpeech语音合成';
UPDATE `ai_model_config` SET `model_name` = 'Doubao TTS 2.0 (streaming)' WHERE `id` = 'TTS_HSDSTTS_V2' AND `model_name` = '豆包语音合成2.0(流式)';
UPDATE `ai_model_config` SET `model_name` = 'Volcano Engine (streaming)' WHERE `id` = 'TTS_HuoshanDoubleStreamTTS' AND `model_name` = '火山引擎(流式)';
UPDATE `ai_model_config` SET `model_name` = 'IndexTTS (streaming)' WHERE `id` = 'TTS_IndexStreamTTS' AND `model_name` = 'IndexTTS(流式)';
UPDATE `ai_model_config` SET `model_name` = 'Minimax (streaming)' WHERE `id` = 'TTS_MinimaxStreamTTS' AND `model_name` = 'Minimax(流式)';
UPDATE `ai_model_config` SET `model_name` = 'OpenAI TTS' WHERE `id` = 'TTS_OpenAITTS' AND `model_name` = 'OpenAI语音合成';
UPDATE `ai_model_config` SET `model_name` = 'PaddleSpeech (streaming)' WHERE `id` = 'TTS_PaddleSpeechTTS' AND `model_name` = 'PaddleSpeech(流式)';
UPDATE `ai_model_config` SET `model_name` = 'Tencent TTS' WHERE `id` = 'TTS_TencentTTS' AND `model_name` = '腾讯语音合成';
UPDATE `ai_model_config` SET `model_name` = '302AI TTS' WHERE `id` = 'TTS_TTS302AI' AND `model_name` = '302AI语音合成';
UPDATE `ai_model_config` SET `model_name` = 'Volcano Engine edge LLM gateway' WHERE `id` = 'TTS_VolcesAiGatewayTTS' AND `model_name` = '火山引擎边缘大模型网关';
UPDATE `ai_model_config` SET `model_name` = 'iFlytek (streaming)' WHERE `id` = 'TTS_XunFeiStreamTTS' AND `model_name` = '科大讯飞(流式)';
UPDATE `ai_model_config` SET `model_name` = 'Voice activity detection' WHERE `id` = 'VAD_SileroVAD' AND `model_name` = '语音活动检测';
UPDATE `ai_model_config` SET `model_name` = 'Zhipu vision AI' WHERE `id` = 'VLLM_ChatGLMVLLM' AND `model_name` = '智谱视觉AI';
UPDATE `ai_model_config` SET `model_name` = 'Qwen vision model' WHERE `id` = 'VLLM_QwenVLVLLM' AND `model_name` = '千问视觉模型';

-- Example keys in the model settings
UPDATE `ai_model_config` SET `config_json` = REPLACE(CAST(`config_json` AS CHAR), '"你的secret_key"', '"your-secret-key"') WHERE INSTR(CAST(`config_json` AS CHAR), '"你的secret_key"') > 0;
UPDATE `ai_model_config` SET `config_json` = REPLACE(CAST(`config_json` AS CHAR), '"你的app_id"', '"your-app-id"') WHERE INSTR(CAST(`config_json` AS CHAR), '"你的app_id"') > 0;
UPDATE `ai_model_config` SET `config_json` = REPLACE(CAST(`config_json` AS CHAR), '"你的api_key"', '"your-api-key"') WHERE INSTR(CAST(`config_json` AS CHAR), '"你的api_key"') > 0;
UPDATE `ai_model_config` SET `config_json` = REPLACE(CAST(`config_json` AS CHAR), '"你的bot_id"', '"your-bot-id"') WHERE INSTR(CAST(`config_json` AS CHAR), '"你的bot_id"') > 0;
UPDATE `ai_model_config` SET `config_json` = REPLACE(CAST(`config_json` AS CHAR), '"你的user_id"', '"your-user-id"') WHERE INSTR(CAST(`config_json` AS CHAR), '"你的user_id"') > 0;
UPDATE `ai_model_config` SET `config_json` = REPLACE(CAST(`config_json` AS CHAR), '"你的personal_access_token"', '"your-personal-access-token"') WHERE INSTR(CAST(`config_json` AS CHAR), '"你的personal_access_token"') > 0;
UPDATE `ai_model_config` SET `config_json` = REPLACE(CAST(`config_json` AS CHAR), '"你的网关访问密钥"', '"your-gateway-access-key"') WHERE INSTR(CAST(`config_json` AS CHAR), '"你的网关访问密钥"') > 0;
UPDATE `ai_model_config` SET `config_json` = REPLACE(CAST(`config_json` AS CHAR), '"你的api_password"', '"your-api-password"') WHERE INSTR(CAST(`config_json` AS CHAR), '"你的api_password"') > 0;
UPDATE `ai_model_config` SET `config_json` = REPLACE(CAST(`config_json` AS CHAR), '"你的LLM API密钥"', '"your-llm-api-key"') WHERE INSTR(CAST(`config_json` AS CHAR), '"你的LLM API密钥"') > 0;
UPDATE `ai_model_config` SET `config_json` = REPLACE(CAST(`config_json` AS CHAR), '"你的嵌入模型API密钥"', '"your-embedding-api-key"') WHERE INSTR(CAST(`config_json` AS CHAR), '"你的嵌入模型API密钥"') > 0;
UPDATE `ai_model_config` SET `config_json` = REPLACE(CAST(`config_json` AS CHAR), '"你的RAG密钥"', '"your-rag-key"') WHERE INSTR(CAST(`config_json` AS CHAR), '"你的RAG密钥"') > 0;
UPDATE `ai_model_config` SET `config_json` = REPLACE(CAST(`config_json` AS CHAR), '"你的火山引擎语音合成服务appid"', '"your-volcano-engine-tts-appid"') WHERE INSTR(CAST(`config_json` AS CHAR), '"你的火山引擎语音合成服务appid"') > 0;
UPDATE `ai_model_config` SET `config_json` = REPLACE(CAST(`config_json` AS CHAR), '"你的火山引擎语音合成服务access_token"', '"your-volcano-engine-tts-access-token"') WHERE INSTR(CAST(`config_json` AS CHAR), '"你的火山引擎语音合成服务access_token"') > 0;

-- Provider and plugin names
UPDATE `ai_model_provider` SET `name` = 'Alibaba Cloud ASR' WHERE `id` = 'SYSTEM_ASR_AliyunASR' AND `name` = '阿里云语音识别';
UPDATE `ai_model_provider` SET `name` = 'Alibaba Cloud Bailian Paraformer real-time ASR' WHERE `id` = 'SYSTEM_ASR_AliyunBLStream' AND `name` = '阿里百炼Paraformer实时语音识别';
UPDATE `ai_model_provider` SET `name` = 'Alibaba Cloud ASR (streaming)' WHERE `id` = 'SYSTEM_ASR_AliyunStreamASR' AND `name` = '阿里云语音识别(流式)';
UPDATE `ai_model_provider` SET `name` = 'Baidu ASR' WHERE `id` = 'SYSTEM_ASR_BaiduASR' AND `name` = '百度语音识别';
UPDATE `ai_model_provider` SET `name` = 'Volcano Engine ASR' WHERE `id` = 'SYSTEM_ASR_DoubaoASR' AND `name` = '火山引擎语音识别';
UPDATE `ai_model_provider` SET `name` = 'Volcano Engine ASR (streaming)' WHERE `id` = 'SYSTEM_ASR_DoubaoStreamASR' AND `name` = '火山引擎语音识别(流式)';
UPDATE `ai_model_provider` SET `name` = 'FunASR' WHERE `id` = 'SYSTEM_ASR_FunASR' AND `name` = 'FunASR语音识别';
UPDATE `ai_model_provider` SET `name` = 'FunASR server' WHERE `id` = 'SYSTEM_ASR_FunASRServer' AND `name` = 'FunASR服务语音识别';
UPDATE `ai_model_provider` SET `name` = 'OpenAI ASR' WHERE `id` = 'SYSTEM_ASR_OpenaiASR' AND `name` = 'OpenAI语音识别';
UPDATE `ai_model_provider` SET `name` = 'Qwen3-ASR-Flash' WHERE `id` = 'SYSTEM_ASR_Qwen3Flash' AND `name` = 'Qwen3-ASR-Flash语音识别';
UPDATE `ai_model_provider` SET `name` = 'Sherpa ASR' WHERE `id` = 'SYSTEM_ASR_SherpaASR' AND `name` = 'SherpaASR语音识别';
UPDATE `ai_model_provider` SET `name` = 'Tencent ASR' WHERE `id` = 'SYSTEM_ASR_TencentASR' AND `name` = '腾讯语音识别';
UPDATE `ai_model_provider` SET `name` = 'VOSK offline ASR' WHERE `id` = 'SYSTEM_ASR_VoskASR' AND `name` = 'VOSK离线语音识别';
UPDATE `ai_model_provider` SET `name` = 'iFlytek ASR (streaming)' WHERE `id` = 'SYSTEM_ASR_XunfeiStream' AND `name` = '讯飞流式语音识别';
UPDATE `ai_model_provider` SET `name` = 'LLM function calling' WHERE `id` = 'SYSTEM_Intent_function_call' AND `name` = '大模型自主函数调用';
UPDATE `ai_model_provider` SET `name` = 'Separate LLM intent recognition' WHERE `id` = 'SYSTEM_Intent_intent_llm' AND `name` = '外挂的大模型意图识别';
UPDATE `ai_model_provider` SET `name` = 'No intent recognition' WHERE `id` = 'SYSTEM_Intent_nointent' AND `name` = '无意图识别';
UPDATE `ai_model_provider` SET `name` = 'Alibaba Cloud Bailian API' WHERE `id` = 'SYSTEM_LLM_AliBL' AND `name` = '阿里百炼接口';
UPDATE `ai_model_provider` SET `name` = 'Coze API' WHERE `id` = 'SYSTEM_LLM_coze' AND `name` = 'Coze接口';
UPDATE `ai_model_provider` SET `name` = 'Dify API' WHERE `id` = 'SYSTEM_LLM_dify' AND `name` = 'Dify接口';
UPDATE `ai_model_provider` SET `name` = 'FastGPT API' WHERE `id` = 'SYSTEM_LLM_fastgpt' AND `name` = 'FastGPT接口';
UPDATE `ai_model_provider` SET `name` = 'Gemini API' WHERE `id` = 'SYSTEM_LLM_gemini' AND `name` = 'Gemini接口';
UPDATE `ai_model_provider` SET `name` = 'Ollama API' WHERE `id` = 'SYSTEM_LLM_ollama' AND `name` = 'Ollama接口';
UPDATE `ai_model_provider` SET `name` = 'OpenAI API' WHERE `id` = 'SYSTEM_LLM_openai' AND `name` = 'OpenAI接口';
UPDATE `ai_model_provider` SET `name` = 'Xinference API' WHERE `id` = 'SYSTEM_LLM_xinference' AND `name` = 'Xinference接口';
UPDATE `ai_model_provider` SET `name` = 'Local short-term memory (summarized)' WHERE `id` = 'SYSTEM_Memory_mem_local_short' AND `name` = '本地短期记忆（总结记忆）';
UPDATE `ai_model_provider` SET `name` = 'Report chat history only (no summary)' WHERE `id` = 'SYSTEM_Memory_mem_report_only' AND `name` = '仅上报聊天记录（不总结记忆）';
UPDATE `ai_model_provider` SET `name` = 'Mem0AI memory' WHERE `id` = 'SYSTEM_Memory_mem0ai' AND `name` = 'Mem0AI记忆';
UPDATE `ai_model_provider` SET `name` = 'No memory' WHERE `id` = 'SYSTEM_Memory_nomem' AND `name` = '无记忆';
UPDATE `ai_model_provider` SET `name` = 'PowerMem memory' WHERE `id` = 'SYSTEM_Memory_powermem' AND `name` = 'PowerMem记忆';
UPDATE `ai_model_provider` SET `name` = 'Device-to-device calls' WHERE `id` = 'SYSTEM_PLUGIN_CALL_DEVICE' AND `name` = '设备呼叫设备';
UPDATE `ai_model_provider` SET `name` = 'Home Assistant music playback' WHERE `id` = 'SYSTEM_PLUGIN_HA_PLAY_MUSIC' AND `name` = 'HomeAssistant音乐播放';
UPDATE `ai_model_provider` SET `name` = 'Home Assistant device control' WHERE `id` = 'SYSTEM_PLUGIN_HA_STATE' AND `name` = 'HomeAssistant设备控制';
UPDATE `ai_model_provider` SET `name` = 'Server music playback' WHERE `id` = 'SYSTEM_PLUGIN_MUSIC' AND `name` = '服务器音乐播放';
UPDATE `ai_model_provider` SET `name` = 'China News Service news' WHERE `id` = 'SYSTEM_PLUGIN_NEWS_CHINANEWS' AND `name` = '中新网新闻';
UPDATE `ai_model_provider` SET `name` = 'NewsNow news aggregator' WHERE `id` = 'SYSTEM_PLUGIN_NEWS_NEWSNOW' AND `name` = 'newsnow新闻聚合';
UPDATE `ai_model_provider` SET `name` = 'Weather' WHERE `id` = 'SYSTEM_PLUGIN_WEATHER' AND `name` = '天气查询';
UPDATE `ai_model_provider` SET `name` = 'Web search' WHERE `id` = 'SYSTEM_PLUGIN_WEB_SEARCH' AND `name` = '联网搜索';
UPDATE `ai_model_provider` SET `name` = 'Alibaba Cloud Bailian TTS (streaming)' WHERE `id` = 'SYSTEM_TTS_AliBLStreamTTS' AND `name` = '阿里百炼流式语音合成';
UPDATE `ai_model_provider` SET `name` = 'Alibaba Cloud TTS' WHERE `id` = 'SYSTEM_TTS_aliyun' AND `name` = '阿里云TTS';
UPDATE `ai_model_provider` SET `name` = 'Alibaba Cloud TTS (streaming)' WHERE `id` = 'SYSTEM_TTS_AliyunStreamTTS' AND `name` = '阿里云语音合成(流式)';
UPDATE `ai_model_provider` SET `name` = 'Custom TTS' WHERE `id` = 'SYSTEM_TTS_custom' AND `name` = '自定义TTS';
UPDATE `ai_model_provider` SET `name` = 'Volcano Engine TTS' WHERE `id` = 'SYSTEM_TTS_doubao' AND `name` = '火山引擎TTS';
UPDATE `ai_model_provider` SET `name` = 'Volcano Engine TTS (bidirectional streaming)' WHERE `id` = 'SYSTEM_TTS_HSDSTTS' AND `name` = '火山双流式语音合成';
UPDATE `ai_model_provider` SET `name` = 'Index-TTS-vLLM (streaming)' WHERE `id` = 'SYSTEM_TTS_IndexStreamTTS' AND `name` = 'Index-TTS-vLLM流式语音合成';
UPDATE `ai_model_provider` SET `name` = 'Minimax TTS (streaming)' WHERE `id` = 'SYSTEM_TTS_MinimaxStreamTTS' AND `name` = 'Minimax流式语音合成';
UPDATE `ai_model_provider` SET `name` = 'SiliconFlow TTS' WHERE `id` = 'SYSTEM_TTS_siliconflow' AND `name` = '硅基流动TTS';
UPDATE `ai_model_provider` SET `name` = 'Tencent TTS' WHERE `id` = 'SYSTEM_TTS_TencentTTS' AND `name` = '腾讯语音合成';
UPDATE `ai_model_provider` SET `name` = 'iFlytek TTS (streaming)' WHERE `id` = 'SYSTEM_TTS_XunFeiStreamTTS' AND `name` = '讯飞流式语音合成';
UPDATE `ai_model_provider` SET `name` = 'SileroVAD voice activity detection' WHERE `id` = 'SYSTEM_VAD_SileroVAD' AND `name` = 'SileroVAD语音活动检测';
UPDATE `ai_model_provider` SET `name` = 'OpenAI API' WHERE `id` = 'SYSTEM_VLLM_openai' AND `name` = 'OpenAI接口';

-- Labels and defaults of the provider and plugin fields
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "应用AppKey"', '"label": "Application AppKey"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "应用AppKey"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "临时Token"', '"label": "Temporary token"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "临时Token"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "输出目录"', '"label": "Output directory"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "输出目录"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "API密钥"', '"label": "API key"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "API密钥"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "模型名称"', '"label": "Model name"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "模型名称"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "音频格式"', '"label": "Audio format"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "音频格式"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "采样率"', '"label": "Sample rate"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "采样率"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "服务地址"', '"label": "Service address"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "服务地址"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "断句检测时间"', '"label": "Sentence break detection time"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "断句检测时间"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "应用AppID"', '"label": "Application AppID"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "应用AppID"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "语言参数"', '"label": "Language parameter"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "语言参数"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "应用ID"', '"label": "Application ID"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "应用ID"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "访问令牌"', '"label": "Access token"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "访问令牌"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "集群"', '"label": "Cluster"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "集群"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "热词文件名称"', '"label": "Hotword file name"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "热词文件名称"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "替换词文件名称"', '"label": "Replacement word file name"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "替换词文件名称"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "静音判定时长(ms)"', '"label": "Silence threshold (ms)"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "静音判定时长(ms)"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "是否开启多语种识别模式"', '"label": "Turn on multilingual recognition"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "是否开启多语种识别模式"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "指定语言编码"', '"label": "Language code"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "指定语言编码"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "资源ID"', '"label": "Resource ID"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "资源ID"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "模型目录"', '"label": "Model directory"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "模型目录"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "识别语言"', '"label": "Recognition language"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "识别语言"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "端口号"', '"label": "Port"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "端口号"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "服务类型"', '"label": "Service type"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "服务类型"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "是否使用SSL"', '"label": "Use SSL"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "是否使用SSL"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "基础URL"', '"label": "Base URL"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "基础URL"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "模型路径"', '"label": "Model path"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "模型路径"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "识别领域"', '"label": "Recognition domain"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "识别领域"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "方言"', '"label": "Dialect"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "方言"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "动态修正"', '"label": "Dynamic correction"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "动态修正"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "引用的LLM模型"', '"label": "LLM to use"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "引用的LLM模型"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "是否不使用本地prompt"', '"label": "Do not use the local prompt"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "是否不使用本地prompt"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "记忆ID"', '"label": "Memory ID"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "记忆ID"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "机器人ID"', '"label": "Bot ID"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "机器人ID"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "用户ID"', '"label": "User ID"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "用户ID"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "个人访问令牌"', '"label": "Personal access token"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "个人访问令牌"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "对话模式"', '"label": "Conversation mode"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "对话模式"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "变量"', '"label": "Variables"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "变量"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "HTTP代理"', '"label": "HTTP proxy"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "HTTP代理"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "HTTPS代理"', '"label": "HTTPS proxy"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "HTTPS代理"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "温度"', '"label": "Temperature"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "温度"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "最大令牌数"', '"label": "Maximum tokens"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "最大令牌数"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "top_p值"', '"label": "top_p"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "top_p值"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "top_k值"', '"label": "top_k"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "top_k值"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "频率惩罚"', '"label": "Frequency penalty"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "频率惩罚"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "模板变量(JSON)"', '"label": "Template variables (JSON)"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "模板变量(JSON)"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "LLM模型"', '"label": "LLM"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "LLM模型"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "启用用户画像"', '"label": "Turn on user profiles"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "启用用户画像"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "LLM提供商"', '"label": "LLM provider"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "LLM提供商"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "LLM API密钥"', '"label": "LLM API key"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "LLM API密钥"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "OpenAI基础URL"', '"label": "OpenAI base URL"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "OpenAI基础URL"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "Embedding提供商"', '"label": "Embedding provider"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "Embedding提供商"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "Embedding API密钥"', '"label": "Embedding API key"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "Embedding API密钥"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "Embedding模型"', '"label": "Embedding model"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "Embedding模型"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "Embedding OpenAI基础URL"', '"label": "Embedding OpenAI base URL"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "Embedding OpenAI基础URL"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "Embedding维度"', '"label": "Embedding dimensions"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "Embedding维度"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "向量存储配置(JSON)"', '"label": "Vector store settings (JSON)"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "向量存储配置(JSON)"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "HA 服务器地址"', '"label": "HA server address"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "HA 服务器地址"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "HA API 访问令牌"', '"label": "HA API access token"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "HA API 访问令牌"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "设备列表（名称,实体ID;…）"', '"label": "Device list (name,entity ID;…)"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "设备列表（名称,实体ID;…）"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "默认 RSS 源"', '"label": "Default RSS feed"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "默认 RSS 源"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "社会新闻 RSS 地址"', '"label": "Society news RSS address"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "社会新闻 RSS 地址"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "国际新闻 RSS 地址"', '"label": "World news RSS address"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "国际新闻 RSS 地址"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "财经新闻 RSS 地址"', '"label": "Finance news RSS address"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "财经新闻 RSS 地址"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "接口地址"', '"label": "API address"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "接口地址"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "新闻源配置"', '"label": "News sources"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "新闻源配置"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "天气插件 API 密钥（到和风天气控制台 https://console.qweather.com/project?lang=zh 申请，创建应用时勾选 GeoAPI 城市查询、实时天气、7 天天气预报三项权限；仓库里的 docs/weather-integration.md 有申请步骤）"', '"label": "Weather plugin API key (apply in the QWeather console, https://console.qweather.com/project?lang=en. When you create the application, select GeoAPI city lookup, current weather, and 7-day forecast. Steps: docs/weather-integration.md in the repository)"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "天气插件 API 密钥（到和风天气控制台 https://console.qweather.com/project?lang=zh 申请，创建应用时勾选 GeoAPI 城市查询、实时天气、7 天天气预报三项权限；仓库里的 docs/weather-integration.md 有申请步骤）"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "默认查询城市"', '"label": "Default city"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "默认查询城市"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "开发者 API Host（和风天气控制台「设置」https://console.qweather.com/setting?lang=zh 里查看，跟 API 密钥配套使用；仓库里的 docs/weather-integration.md 有申请步骤）"', '"label": "Developer API Host (shown in the QWeather console settings, https://console.qweather.com/setting?lang=en. Used together with the API key. Steps: docs/weather-integration.md in the repository)"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "开发者 API Host（和风天气控制台「设置」https://console.qweather.com/setting?lang=zh 里查看，跟 API 密钥配套使用；仓库里的 docs/weather-integration.md 有申请步骤）"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "搜索源：metaso / tavily / serply / outcrawl / specstream"', '"label": "Search source: metaso / tavily / serply / outcrawl / specstream"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "搜索源：metaso / tavily / serply / outcrawl / specstream"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "工具描述"', '"label": "Tool description"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "工具描述"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "返回数量"', '"label": "Number of results"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "返回数量"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "WebSocket地址（含Workspace ID）"', '"label": "WebSocket address (with the Workspace ID)"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "WebSocket地址（含Workspace ID）"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "模型"', '"label": "Model"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "模型"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "音色"', '"label": "Voice"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "音色"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "音量"', '"label": "Volume"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "音量"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "语速"', '"label": "Speed"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "语速"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "音调"', '"label": "Pitch"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "音调"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "应用密钥"', '"label": "Application key"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "应用密钥"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "访问密钥ID"', '"label": "Access key ID"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "访问密钥ID"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "访问密钥密码"', '"label": "Access key secret"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "访问密钥密码"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "默认音色"', '"label": "Default voice"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "默认音色"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "音量增益"', '"label": "Volume gain"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "音量增益"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "响应格式"', '"label": "Response format"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "响应格式"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "请求方式"', '"label": "Request method"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "请求方式"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "请求参数"', '"label": "Request parameters"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "请求参数"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "请求头"', '"label": "Request headers"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "请求头"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "API地址"', '"label": "API address"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "API地址"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "授权"', '"label": "Authorization"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "授权"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "音高"', '"label": "Pitch"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "音高"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "语速(-100~100)"', '"label": "Speed (-100 to 100)"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "语速(-100~100)"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "音量(0~100)"', '"label": "Volume (0 to 100)"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "音量(0~100)"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "音调(-100~100)"', '"label": "Pitch (-100 to 100)"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "音调(-100~100)"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "参考ID"', '"label": "Reference ID"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "参考ID"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "参考音频"', '"label": "Reference audio"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "参考音频"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "参考文本"', '"label": "Reference text"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "参考文本"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "是否标准化"', '"label": "Normalize"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "是否标准化"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "最大新令牌数"', '"label": "Maximum new tokens"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "最大新令牌数"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "块长度"', '"label": "Chunk length"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "块长度"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "重复惩罚"', '"label": "Repetition penalty"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "重复惩罚"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "是否流式"', '"label": "Streaming"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "是否流式"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "是否使用内存缓存"', '"label": "Use the memory cache"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "是否使用内存缓存"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "种子"', '"label": "Seed"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "种子"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "通道数"', '"label": "Channels"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "通道数"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "文本语言"', '"label": "Text language"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "文本语言"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "参考音频路径"', '"label": "Reference audio path"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "参考音频路径"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "提示文本"', '"label": "Prompt text"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "提示文本"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "提示语言"', '"label": "Prompt language"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "提示语言"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "文本分割方法"', '"label": "Text splitting method"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "文本分割方法"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "批处理大小"', '"label": "Batch size"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "批处理大小"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "批处理阈值"', '"label": "Batch threshold"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "批处理阈值"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "是否分桶"', '"label": "Split into buckets"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "是否分桶"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "是否返回片段"', '"label": "Return fragments"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "是否返回片段"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "速度因子"', '"label": "Speed factor"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "速度因子"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "是否流式模式"', '"label": "Streaming mode"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "是否流式模式"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "是否并行推理"', '"label": "Parallel inference"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "是否并行推理"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "辅助参考音频路径"', '"label": "Auxiliary reference audio paths"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "辅助参考音频路径"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "切分标点"', '"label": "Punctuation to split on"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "切分标点"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "速度"', '"label": "Speed"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "速度"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "输入参考"', '"label": "Input references"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "输入参考"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "采样步数"', '"label": "Sampling steps"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "采样步数"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "是否使用SR"', '"label": "Use SR"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "是否使用SR"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "WebSocket地址"', '"label": "WebSocket address"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "WebSocket地址"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "是否开启链接复用"', '"label": "Reuse connections"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "是否开启链接复用"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "音频输出配置"', '"label": "Audio output settings"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "音频输出配置"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "高级文本处理配置"', '"label": "Advanced text processing settings"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "高级文本处理配置"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "混音控制配置"', '"label": "Voice mixing settings"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "混音控制配置"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "API服务地址"', '"label": "API service address"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "API服务地址"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "组ID"', '"label": "Group ID"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "组ID"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "音色ID"', '"label": "Voice ID"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "音色ID"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "音色设置"', '"label": "Voice settings"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "音色设置"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "发音字典"', '"label": "Pronunciation dictionary"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "发音字典"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "音频设置"', '"label": "Audio settings"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "音频设置"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "音色权重"', '"label": "Voice weights"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "音色权重"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "协议类型"', '"label": "Protocol"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "协议类型"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "保存路径"', '"label": "Save path"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "保存路径"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "区域"', '"label": "Region"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "区域"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "口语化等级"', '"label": "Conversational style level"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "口语化等级"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "是否口语化"', '"label": "Conversational style"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "是否口语化"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "服务端拆句"', '"label": "Split sentences on the server"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "服务端拆句"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "保留书面语"', '"label": "Keep written style"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "保留书面语"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "检测阈值"', '"label": "Detection threshold"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "检测阈值"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"label": "最小静音时长"', '"label": "Minimum silence"') WHERE INSTR(CAST(`fields` AS CHAR), '"label": "最小静音时长"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"default": "广州"', '"default": "Guangzhou"') WHERE INSTR(CAST(`fields` AS CHAR), '"default": "广州"') > 0;
UPDATE `ai_model_provider` SET `fields` = REPLACE(CAST(`fields` AS CHAR), '"default": "联网搜索工具。当用户明确需要联网搜索问题时使用此工具。"', '"default": "Web search tool. Use it when the user clearly needs something looked up on the web."') WHERE INSTR(CAST(`fields` AS CHAR), '"default": "联网搜索工具。当用户明确需要联网搜索问题时使用此工具。"') > 0;

-- Dictionaries: firmware types and phone regions
UPDATE `sys_dict_type` SET `dict_name` = 'Firmware type', `remark` = IF(`remark` = '固件类型字典', 'Firmware type dictionary', `remark`) WHERE `id` = 101 AND `dict_name` = '固件类型';
UPDATE `sys_dict_type` SET `dict_name` = 'Phone region', `remark` = IF(`remark` = '手机区域字典', 'Phone region dictionary', `remark`) WHERE `id` = 102 AND `dict_name` = '手机区域';
UPDATE `sys_dict_data` SET `dict_label` = 'Breadboard, new wiring (Wi-Fi)', `remark` = IF(`remark` = '面包板新版接线（WiFi）', 'Breadboard, new wiring (Wi-Fi)', `remark`) WHERE `id` = 101001 AND `dict_label` = '面包板新版接线（WiFi）';
UPDATE `sys_dict_data` SET `dict_label` = 'Breadboard, new wiring (Wi-Fi) + LCD', `remark` = IF(`remark` = '面包板新版接线（WiFi）+ LCD', 'Breadboard, new wiring (Wi-Fi) + LCD', `remark`) WHERE `id` = 101002 AND `dict_label` = '面包板新版接线（WiFi）+ LCD';
UPDATE `sys_dict_data` SET `dict_label` = 'Breadboard, new wiring (ML307 AT)', `remark` = IF(`remark` = '面包板新版接线（ML307 AT）', 'Breadboard, new wiring (ML307 AT)', `remark`) WHERE `id` = 101003 AND `dict_label` = '面包板新版接线（ML307 AT）';
UPDATE `sys_dict_data` SET `dict_label` = 'Breadboard (Wi-Fi) ESP32 DevKit', `remark` = IF(`remark` = '面包板（WiFi） ESP32 DevKit', 'Breadboard (Wi-Fi) ESP32 DevKit', `remark`) WHERE `id` = 101004 AND `dict_label` = '面包板（WiFi） ESP32 DevKit';
UPDATE `sys_dict_data` SET `dict_label` = 'Breadboard (Wi-Fi + LCD) ESP32 DevKit', `remark` = IF(`remark` = '面包板（WiFi+ LCD） ESP32 DevKit', 'Breadboard (Wi-Fi + LCD) ESP32 DevKit', `remark`) WHERE `id` = 101005 AND `dict_label` = '面包板（WiFi+ LCD） ESP32 DevKit';
UPDATE `sys_dict_data` SET `dict_label` = 'DFRobot UNIHIKER K10', `remark` = IF(`remark` = 'DFRobot 行空板 k10', 'DFRobot UNIHIKER K10', `remark`) WHERE `id` = 101006 AND `dict_label` = 'DFRobot 行空板 k10';
UPDATE `sys_dict_data` SET `dict_label` = 'Kevin SP V3 board', `remark` = IF(`remark` = 'Kevin SP V3开发板', 'Kevin SP V3 board', `remark`) WHERE `id` = 101014 AND `dict_label` = 'Kevin SP V3开发板';
UPDATE `sys_dict_data` SET `dict_label` = 'Kevin SP V4 board', `remark` = IF(`remark` = 'Kevin SP V4开发板', 'Kevin SP V4 board', `remark`) WHERE `id` = 101015 AND `dict_label` = 'Kevin SP V4开发板';
UPDATE `sys_dict_data` SET `dict_label` = 'Yuying Technology 3.13 LCD board', `remark` = IF(`remark` = '鱼鹰科技3.13LCD开发板', 'Yuying Technology 3.13 LCD board', `remark`) WHERE `id` = 101016 AND `dict_label` = '鱼鹰科技3.13LCD开发板';
UPDATE `sys_dict_data` SET `dict_label` = 'LCKFB ESP32-S3 board', `remark` = IF(`remark` = '立创·实战派ESP32-S3开发板', 'LCKFB ESP32-S3 board', `remark`) WHERE `id` = 101017 AND `dict_label` = '立创·实战派ESP32-S3开发板';
UPDATE `sys_dict_data` SET `dict_label` = 'LCKFB ESP32-C3 board', `remark` = IF(`remark` = '立创·实战派ESP32-C3开发板', 'LCKFB ESP32-C3 board', `remark`) WHERE `id` = 101018 AND `dict_label` = '立创·实战派ESP32-C3开发板';
UPDATE `sys_dict_data` SET `dict_label` = 'Magic Button Magiclick_2.4', `remark` = IF(`remark` = '神奇按钮 Magiclick_2.4', 'Magic Button Magiclick_2.4', `remark`) WHERE `id` = 101019 AND `dict_label` = '神奇按钮 Magiclick_2.4';
UPDATE `sys_dict_data` SET `dict_label` = 'Magic Button Magiclick_2.5', `remark` = IF(`remark` = '神奇按钮 Magiclick_2.5', 'Magic Button Magiclick_2.5', `remark`) WHERE `id` = 101020 AND `dict_label` = '神奇按钮 Magiclick_2.5';
UPDATE `sys_dict_data` SET `dict_label` = 'Magic Button Magiclick_C3', `remark` = IF(`remark` = '神奇按钮 Magiclick_C3', 'Magic Button Magiclick_C3', `remark`) WHERE `id` = 101021 AND `dict_label` = '神奇按钮 Magiclick_C3';
UPDATE `sys_dict_data` SET `dict_label` = 'Magic Button Magiclick_C3_v2', `remark` = IF(`remark` = '神奇按钮 Magiclick_C3_v2', 'Magic Button Magiclick_C3_v2', `remark`) WHERE `id` = 101022 AND `dict_label` = '神奇按钮 Magiclick_C3_v2';
UPDATE `sys_dict_data` SET `dict_label` = 'Xiage Mini C3', `remark` = IF(`remark` = '虾哥 Mini C3', 'Xiage Mini C3', `remark`) WHERE `id` = 101028 AND `dict_label` = '虾哥 Mini C3';
UPDATE `sys_dict_data` SET `dict_label` = 'ESP32S3_KORVO2_V3 board', `remark` = IF(`remark` = 'ESP32S3_KORVO2_V3开发板', 'ESP32S3_KORVO2_V3 board', `remark`) WHERE `id` = 101029 AND `dict_label` = 'ESP32S3_KORVO2_V3开发板';
UPDATE `sys_dict_data` SET `dict_label` = 'ESP-SparkBot board', `remark` = IF(`remark` = 'ESP-SparkBot开发板', 'ESP-SparkBot board', `remark`) WHERE `id` = 101030 AND `dict_label` = 'ESP-SparkBot开发板';
UPDATE `sys_dict_data` SET `dict_label` = 'Tudouzi', `remark` = IF(`remark` = '土豆子', 'Tudouzi', `remark`) WHERE `id` = 101037 AND `dict_label` = '土豆子';
UPDATE `sys_dict_data` SET `dict_label` = 'Movecall Moji Xiaozhi AI edition', `remark` = IF(`remark` = 'Movecall Moji 小智AI衍生版', 'Movecall Moji Xiaozhi AI edition', `remark`) WHERE `id` = 101040 AND `dict_label` = 'Movecall Moji 小智AI衍生版';
UPDATE `sys_dict_data` SET `dict_label` = 'Movecall CuiCan AI pendant', `remark` = IF(`remark` = 'Movecall CuiCan 璀璨·AI吊坠', 'Movecall CuiCan AI pendant', `remark`) WHERE `id` = 101041 AND `dict_label` = 'Movecall CuiCan 璀璨·AI吊坠';
UPDATE `sys_dict_data` SET `dict_label` = 'ALIENTEK DNESP32S3 board', `remark` = IF(`remark` = '正点原子DNESP32S3开发板', 'ALIENTEK DNESP32S3 board', `remark`) WHERE `id` = 101042 AND `dict_label` = '正点原子DNESP32S3开发板';
UPDATE `sys_dict_data` SET `dict_label` = 'ALIENTEK DNESP32S3-BOX', `remark` = IF(`remark` = '正点原子DNESP32S3-BOX', 'ALIENTEK DNESP32S3-BOX', `remark`) WHERE `id` = 101043 AND `dict_label` = '正点原子DNESP32S3-BOX';
UPDATE `sys_dict_data` SET `dict_label` = 'Dudu CHATX board (Wi-Fi)', `remark` = IF(`remark` = '嘟嘟开发板CHATX(wifi)', 'Dudu CHATX board (Wi-Fi)', `remark`) WHERE `id` = 101044 AND `dict_label` = '嘟嘟开发板CHATX(wifi)';
UPDATE `sys_dict_data` SET `dict_label` = 'TaiJi-Pi ESP32-S3', `remark` = IF(`remark` = '太极小派esp32s3', 'TaiJi-Pi ESP32-S3', `remark`) WHERE `id` = 101045 AND `dict_label` = '太极小派esp32s3';
UPDATE `sys_dict_data` SET `dict_label` = 'Wuming Technology Xingzhi 0.85 (Wi-Fi)', `remark` = IF(`remark` = '无名科技星智0.85(WIFI)', 'Wuming Technology Xingzhi 0.85 (Wi-Fi)', `remark`) WHERE `id` = 101046 AND `dict_label` = '无名科技星智0.85(WIFI)';
UPDATE `sys_dict_data` SET `dict_label` = 'Wuming Technology Xingzhi 0.85 (ML307)', `remark` = IF(`remark` = '无名科技星智0.85(ML307)', 'Wuming Technology Xingzhi 0.85 (ML307)', `remark`) WHERE `id` = 101047 AND `dict_label` = '无名科技星智0.85(ML307)';
UPDATE `sys_dict_data` SET `dict_label` = 'Wuming Technology Xingzhi 0.96 (Wi-Fi)', `remark` = IF(`remark` = '无名科技星智0.96(WIFI)', 'Wuming Technology Xingzhi 0.96 (Wi-Fi)', `remark`) WHERE `id` = 101048 AND `dict_label` = '无名科技星智0.96(WIFI)';
UPDATE `sys_dict_data` SET `dict_label` = 'Wuming Technology Xingzhi 0.96 (ML307)', `remark` = IF(`remark` = '无名科技星智0.96(ML307)', 'Wuming Technology Xingzhi 0.96 (ML307)', `remark`) WHERE `id` = 101049 AND `dict_label` = '无名科技星智0.96(ML307)';
UPDATE `sys_dict_data` SET `dict_label` = 'Wuming Technology Xingzhi 1.54 (Wi-Fi)', `remark` = IF(`remark` = '无名科技星智1.54(WIFI)', 'Wuming Technology Xingzhi 1.54 (Wi-Fi)', `remark`) WHERE `id` = 101050 AND `dict_label` = '无名科技星智1.54(WIFI)';
UPDATE `sys_dict_data` SET `dict_label` = 'Wuming Technology Xingzhi 1.54 (ML307)', `remark` = IF(`remark` = '无名科技星智1.54(ML307)', 'Wuming Technology Xingzhi 1.54 (ML307)', `remark`) WHERE `id` = 101051 AND `dict_label` = '无名科技星智1.54(ML307)';
UPDATE `sys_dict_data` SET `dict_label` = 'Doit AI companion box', `remark` = IF(`remark` = '四博智联AI陪伴盒子', 'Doit AI companion box', `remark`) WHERE `id` = 101053 AND `dict_label` = '四博智联AI陪伴盒子';
UPDATE `sys_dict_data` SET `dict_label` = 'Yuankong Qingchun', `remark` = IF(`remark` = '元控·青春', 'Yuankong Qingchun', `remark`) WHERE `id` = 101054 AND `dict_label` = '元控·青春';
UPDATE `sys_dict_data` SET `dict_label` = 'Mainland China', `remark` = IF(`remark` = '中国大陆', 'Mainland China', `remark`) WHERE `id` = 102001 AND `dict_label` = '中国大陆';
UPDATE `sys_dict_data` SET `dict_label` = 'Hong Kong', `remark` = IF(`remark` = '中国香港', 'Hong Kong', `remark`) WHERE `id` = 102002 AND `dict_label` = '中国香港';
UPDATE `sys_dict_data` SET `dict_label` = 'Macau', `remark` = IF(`remark` = '中国澳门', 'Macau', `remark`) WHERE `id` = 102003 AND `dict_label` = '中国澳门';
UPDATE `sys_dict_data` SET `dict_label` = 'Taiwan', `remark` = IF(`remark` = '中国台湾', 'Taiwan', `remark`) WHERE `id` = 102004 AND `dict_label` = '中国台湾';
UPDATE `sys_dict_data` SET `dict_label` = 'United States/Canada', `remark` = IF(`remark` = '美国/加拿大', 'United States/Canada', `remark`) WHERE `id` = 102005 AND `dict_label` = '美国/加拿大';
UPDATE `sys_dict_data` SET `dict_label` = 'United Kingdom', `remark` = IF(`remark` = '英国', 'United Kingdom', `remark`) WHERE `id` = 102006 AND `dict_label` = '英国';
UPDATE `sys_dict_data` SET `dict_label` = 'France', `remark` = IF(`remark` = '法国', 'France', `remark`) WHERE `id` = 102007 AND `dict_label` = '法国';
UPDATE `sys_dict_data` SET `dict_label` = 'Italy', `remark` = IF(`remark` = '意大利', 'Italy', `remark`) WHERE `id` = 102008 AND `dict_label` = '意大利';
UPDATE `sys_dict_data` SET `dict_label` = 'Germany', `remark` = IF(`remark` = '德国', 'Germany', `remark`) WHERE `id` = 102009 AND `dict_label` = '德国';
UPDATE `sys_dict_data` SET `dict_label` = 'Poland', `remark` = IF(`remark` = '波兰', 'Poland', `remark`) WHERE `id` = 102010 AND `dict_label` = '波兰';
UPDATE `sys_dict_data` SET `dict_label` = 'Switzerland', `remark` = IF(`remark` = '瑞士', 'Switzerland', `remark`) WHERE `id` = 102011 AND `dict_label` = '瑞士';
UPDATE `sys_dict_data` SET `dict_label` = 'Spain', `remark` = IF(`remark` = '西班牙', 'Spain', `remark`) WHERE `id` = 102012 AND `dict_label` = '西班牙';
UPDATE `sys_dict_data` SET `dict_label` = 'Denmark', `remark` = IF(`remark` = '丹麦', 'Denmark', `remark`) WHERE `id` = 102013 AND `dict_label` = '丹麦';
UPDATE `sys_dict_data` SET `dict_label` = 'Malaysia', `remark` = IF(`remark` = '马来西亚', 'Malaysia', `remark`) WHERE `id` = 102014 AND `dict_label` = '马来西亚';
UPDATE `sys_dict_data` SET `dict_label` = 'Australia', `remark` = IF(`remark` = '澳大利亚', 'Australia', `remark`) WHERE `id` = 102015 AND `dict_label` = '澳大利亚';
UPDATE `sys_dict_data` SET `dict_label` = 'Indonesia', `remark` = IF(`remark` = '印度尼西亚', 'Indonesia', `remark`) WHERE `id` = 102016 AND `dict_label` = '印度尼西亚';
UPDATE `sys_dict_data` SET `dict_label` = 'Philippines', `remark` = IF(`remark` = '菲律宾', 'Philippines', `remark`) WHERE `id` = 102017 AND `dict_label` = '菲律宾';
UPDATE `sys_dict_data` SET `dict_label` = 'New Zealand', `remark` = IF(`remark` = '新西兰', 'New Zealand', `remark`) WHERE `id` = 102018 AND `dict_label` = '新西兰';
UPDATE `sys_dict_data` SET `dict_label` = 'Singapore', `remark` = IF(`remark` = '新加坡', 'Singapore', `remark`) WHERE `id` = 102019 AND `dict_label` = '新加坡';
UPDATE `sys_dict_data` SET `dict_label` = 'Thailand', `remark` = IF(`remark` = '泰国', 'Thailand', `remark`) WHERE `id` = 102020 AND `dict_label` = '泰国';
UPDATE `sys_dict_data` SET `dict_label` = 'Japan', `remark` = IF(`remark` = '日本', 'Japan', `remark`) WHERE `id` = 102021 AND `dict_label` = '日本';
UPDATE `sys_dict_data` SET `dict_label` = 'South Korea', `remark` = IF(`remark` = '韩国', 'South Korea', `remark`) WHERE `id` = 102022 AND `dict_label` = '韩国';
UPDATE `sys_dict_data` SET `dict_label` = 'Vietnam', `remark` = IF(`remark` = '越南', 'Vietnam', `remark`) WHERE `id` = 102023 AND `dict_label` = '越南';
UPDATE `sys_dict_data` SET `dict_label` = 'India', `remark` = IF(`remark` = '印度', 'India', `remark`) WHERE `id` = 102024 AND `dict_label` = '印度';
UPDATE `sys_dict_data` SET `dict_label` = 'Pakistan', `remark` = IF(`remark` = '巴基斯坦', 'Pakistan', `remark`) WHERE `id` = 102025 AND `dict_label` = '巴基斯坦';
UPDATE `sys_dict_data` SET `dict_label` = 'Nigeria', `remark` = IF(`remark` = '尼日利亚', 'Nigeria', `remark`) WHERE `id` = 102026 AND `dict_label` = '尼日利亚';
UPDATE `sys_dict_data` SET `dict_label` = 'Bangladesh', `remark` = IF(`remark` = '孟加拉国', 'Bangladesh', `remark`) WHERE `id` = 102027 AND `dict_label` = '孟加拉国';
UPDATE `sys_dict_data` SET `dict_label` = 'Saudi Arabia', `remark` = IF(`remark` = '沙特阿拉伯', 'Saudi Arabia', `remark`) WHERE `id` = 102028 AND `dict_label` = '沙特阿拉伯';
UPDATE `sys_dict_data` SET `dict_label` = 'United Arab Emirates', `remark` = IF(`remark` = '阿联酋', 'United Arab Emirates', `remark`) WHERE `id` = 102029 AND `dict_label` = '阿联酋';
UPDATE `sys_dict_data` SET `dict_label` = 'Brazil', `remark` = IF(`remark` = '巴西', 'Brazil', `remark`) WHERE `id` = 102030 AND `dict_label` = '巴西';
UPDATE `sys_dict_data` SET `dict_label` = 'Mexico', `remark` = IF(`remark` = '墨西哥', 'Mexico', `remark`) WHERE `id` = 102031 AND `dict_label` = '墨西哥';
UPDATE `sys_dict_data` SET `dict_label` = 'Chile', `remark` = IF(`remark` = '智利', 'Chile', `remark`) WHERE `id` = 102032 AND `dict_label` = '智利';
UPDATE `sys_dict_data` SET `dict_label` = 'Argentina', `remark` = IF(`remark` = '阿根廷', 'Argentina', `remark`) WHERE `id` = 102033 AND `dict_label` = '阿根廷';
UPDATE `sys_dict_data` SET `dict_label` = 'Egypt', `remark` = IF(`remark` = '埃及', 'Egypt', `remark`) WHERE `id` = 102034 AND `dict_label` = '埃及';
UPDATE `sys_dict_data` SET `dict_label` = 'South Africa', `remark` = IF(`remark` = '南非', 'South Africa', `remark`) WHERE `id` = 102035 AND `dict_label` = '南非';
UPDATE `sys_dict_data` SET `dict_label` = 'Kenya', `remark` = IF(`remark` = '肯尼亚', 'Kenya', `remark`) WHERE `id` = 102036 AND `dict_label` = '肯尼亚';
UPDATE `sys_dict_data` SET `dict_label` = 'Tanzania', `remark` = IF(`remark` = '坦桑尼亚', 'Tanzania', `remark`) WHERE `id` = 102037 AND `dict_label` = '坦桑尼亚';
UPDATE `sys_dict_data` SET `dict_label` = 'Kazakhstan', `remark` = IF(`remark` = '哈萨克斯坦', 'Kazakhstan', `remark`) WHERE `id` = 102038 AND `dict_label` = '哈萨克斯坦';

-- System parameters. The English wake words and exit commands are added after the Chinese ones
UPDATE `sys_params` SET `param_value` = '退出;关闭;exit;quit' WHERE `id` = 308 AND `param_value` = '退出;关闭';
UPDATE `sys_params` SET `param_value` = '你好小智;你好小志;小爱同学;你好小鑫;你好小新;小美同学;小龙小龙;喵喵同学;小滨小滨;小冰小冰;嘿你好呀;Hello Xiaozhi;Hi Xiaozhi;Hey Xiaozhi' WHERE `id` = 310 AND `param_value` = '你好小智;你好小志;小爱同学;你好小鑫;你好小新;小美同学;小龙小龙;喵喵同学;小滨小滨;小冰小冰;嘿你好呀';
UPDATE `sys_params` SET `param_value` = 'Start with "Time flies", and end this conversation with warm words that show how reluctant you are to say goodbye!' WHERE `id` = 501 AND `param_value` = '请你以“时间过得真快”未来头，用富有感情、依依不舍的话来结束这场对话吧！';
UPDATE `sys_params` SET `param_value` = 'Xiaozhi is a little busy right now. Let''s try again later.' WHERE `id` = 502 AND `param_value` = '主人，小智现在有点忙，我们稍后再试吧。';
UPDATE `sys_params` SET `remark` = 'Server secret' WHERE `id` = 102 AND `remark` = '服务器密钥';
UPDATE `sys_params` SET `remark` = 'Whether people other than the administrator can register' WHERE `id` = 103 AND `remark` = '是否允许管理员以外的人注册';
UPDATE `sys_params` SET `remark` = 'Address of the console, shown with the six-digit verification code' WHERE `id` = 104 AND `remark` = '下发六位验证码时显示的控制面板地址';
UPDATE `sys_params` SET `remark` = 'Maximum number of characters each device can output per day. 0 means no limit' WHERE `id` = 105 AND `remark` = '单台设备每天最多输出字数，0表示不限制';
UPDATE `sys_params` SET `remark` = 'WebSocket addresses, separated by ;' WHERE `id` = 106 AND `remark` = 'websocket地址，多个用;分隔';
UPDATE `sys_params` SET `remark` = 'OTA address' WHERE `id` = 107 AND `remark` = 'ota地址';
UPDATE `sys_params` SET `remark` = 'System name' WHERE `id` = 108 AND `remark` = '系统名称';
UPDATE `sys_params` SET `remark` = 'ICP filing number. Enter null to leave it out' WHERE `id` = 109 AND `remark` = 'icp备案号，填写null则不设置';
UPDATE `sys_params` SET `remark` = 'Public security filing number. Enter null to leave it out' WHERE `id` = 110 AND `remark` = '公安备案号，填写null则不设置';
UPDATE `sys_params` SET `remark` = 'Whether registration by phone is on' WHERE `id` = 111 AND `remark` = '是否开启手机注册';
UPDATE `sys_params` SET `remark` = 'Maximum number of text messages per phone number per day' WHERE `id` = 112 AND `remark` = '单号码单日最大短信发送条数';
UPDATE `sys_params` SET `remark` = 'MCP access point address' WHERE `id` = 113 AND `remark` = 'mcp接入点地址';
UPDATE `sys_params` SET `remark` = 'Voiceprint API address' WHERE `id` = 114 AND `remark` = '声纹接口地址';
UPDATE `sys_params` SET `remark` = 'Voiceprint similarity threshold, from 0.0 to 1.0. Default: 0.4. Higher is stricter' WHERE `id` = 115 AND `remark` = '声纹识别相似度阈值，范围0.0-1.0，默认0.4，数值越高越严格';
UPDATE `sys_params` SET `remark` = 'MQTT gateway settings' WHERE `id` = 116 AND `remark` = 'mqtt gateway 配置';
UPDATE `sys_params` SET `remark` = 'MQTT key settings' WHERE `id` = 117 AND `remark` = 'mqtt 密钥 配置';
UPDATE `sys_params` SET `remark` = 'UDP gateway settings' WHERE `id` = 118 AND `remark` = 'udp gateway 配置';
UPDATE `sys_params` SET `remark` = 'Address of the MQTT gateway management API' WHERE `id` = 119 AND `remark` = 'MQTT网关管理API的地址';
UPDATE `sys_params` SET `remark` = 'SM2 public key of the server' WHERE `id` = 120 AND `remark` = '服务器SM2公钥';
UPDATE `sys_params` SET `remark` = 'SM2 private key of the server' WHERE `id` = 121 AND `remark` = '服务器SM2私钥';
UPDATE `sys_params` SET `remark` = 'Whether token authentication is on for the server module' WHERE `id` = 122 AND `remark` = 'server模块是否开启token认证';
UPDATE `sys_params` SET `remark` = 'Console log format' WHERE `id` = 201 AND `remark` = '控制台日志格式';
UPDATE `sys_params` SET `remark` = 'File log format' WHERE `id` = 202 AND `remark` = '文件日志格式';
UPDATE `sys_params` SET `remark` = 'Log level' WHERE `id` = 203 AND `remark` = '日志级别';
UPDATE `sys_params` SET `remark` = 'Log directory' WHERE `id` = 204 AND `remark` = '日志目录';
UPDATE `sys_params` SET `remark` = 'Log file name' WHERE `id` = 205 AND `remark` = '日志文件名';
UPDATE `sys_params` SET `remark` = 'Data directory' WHERE `id` = 206 AND `remark` = '数据目录';
UPDATE `sys_params` SET `remark` = 'Whether to delete audio files after use' WHERE `id` = 301 AND `remark` = '是否删除使用后的音频文件';
UPDATE `sys_params` SET `remark` = 'Seconds without voice input before disconnecting' WHERE `id` = 302 AND `remark` = '无语音输入断开连接时间(秒)';
UPDATE `sys_params` SET `remark` = 'TTS request timeout (seconds)' WHERE `id` = 303 AND `remark` = 'TTS请求超时时间(秒)';
UPDATE `sys_params` SET `remark` = 'Whether to speed up wake word responses' WHERE `id` = 304 AND `remark` = '是否开启唤醒词加速';
UPDATE `sys_params` SET `remark` = 'Whether to reply at the start of a conversation' WHERE `id` = 305 AND `remark` = '是否开启开场回复';
UPDATE `sys_params` SET `remark` = 'Whether to play a notification sound at the end' WHERE `id` = 306 AND `remark` = '是否开启结束提示音';
UPDATE `sys_params` SET `remark` = 'Path of the end notification sound' WHERE `id` = 307 AND `remark` = '结束提示音文件路径';
UPDATE `sys_params` SET `remark` = 'Commands that end the conversation' WHERE `id` = 308 AND `remark` = '退出命令列表';
UPDATE `sys_params` SET `remark` = 'Xiaozhi type' WHERE `id` = 309 AND `remark` = '小智类型';
UPDATE `sys_params` SET `remark` = 'Wake words, used to recognize a wake word' WHERE `id` = 310 AND `remark` = '唤醒词列表，用于识别唤醒词';
UPDATE `sys_params` SET `remark` = 'Whether the WebSocket heartbeat is on' WHERE `id` = 311 AND `remark` = '是否启用WebSocket心跳保活机制';
UPDATE `sys_params` SET `remark` = 'Tool call timeout (seconds)' WHERE `id` = 312 AND `remark` = '工具调用超时时间(秒)';
UPDATE `sys_params` SET `remark` = 'Whether to send the speaker identity with MCP calls' WHERE `id` = 313 AND `remark` = '是否随MCP调用附带说话人身份';
UPDATE `sys_params` SET `remark` = 'Whether to say something when ending the conversation' WHERE `id` = 500 AND `remark` = '是否开启结束语';
UPDATE `sys_params` SET `remark` = 'Prompt for the closing words' WHERE `id` = 501 AND `remark` = '结束提示词';
UPDATE `sys_params` SET `remark` = 'Reply when a system error occurs' WHERE `id` = 502 AND `remark` = '系统错误时的回复';
UPDATE `sys_params` SET `remark` = 'System feature menu settings' WHERE `id` = 600 AND `remark` = '系统功能菜单配置';
UPDATE `sys_params` SET `remark` = 'Alibaba Cloud access_key' WHERE `id` = 610 AND `remark` = '阿里云平台access_key';
UPDATE `sys_params` SET `remark` = 'Alibaba Cloud access_key_secret' WHERE `id` = 611 AND `remark` = '阿里云平台access_key_secret';
UPDATE `sys_params` SET `remark` = 'Alibaba Cloud SMS signature' WHERE `id` = 612 AND `remark` = '阿里云短信签名';
UPDATE `sys_params` SET `remark` = 'Alibaba Cloud SMS template' WHERE `id` = 613 AND `remark` = '阿里云短信模板';

-- Setup instructions of the models
UPDATE `ai_model_config` SET `remark` = 'Alibaba Cloud ASR setup:
1. Activate the service at https://nls-portal.console.aliyun.com/
2. Get the appkey at https://nls-portal.console.aliyun.com/applist
3. Get the token at https://nls-portal.console.aliyun.com/overview
4. Get the access_key_id and access_key_secret
5. Enter them in the configuration' WHERE `id` = 'ASR_AliyunASR' AND MD5(`remark`) = 'a3859353cc8856d76d3a9d29ad31884d';
UPDATE `ai_model_config` SET `remark` = 'Alibaba Cloud Bailian Paraformer real-time speech recognition setup:
1. Log in to Alibaba Cloud Bailian: https://bailian.console.aliyun.com/
2. Create an API key: https://bailian.console.aliyun.com/#/api-key
3. Supported models: paraformer-realtime-v2 (recommended), paraformer-realtime-8k-v2, paraformer-realtime-v1, paraformer-realtime-8k-v1
4. Features:
   - Multiple languages (Chinese with dialects, English, Japanese, Korean, German, French, Russian)
   - Custom hotwords (vocabulary_id). Details: https://help.aliyun.com/zh/model-studio/custom-hot-words?
   - Semantic or VAD sentence breaks (semantic_punctuation_enabled)
   - Automatic punctuation, ITN, filler word filtering, and more
5. Parameters:
   - model: model name, paraformer-realtime-v2 recommended
   - sample_rate: sample rate (Hz). v2 supports any rate, v1 only 16000, and the 8k versions only 8000
   - semantic_punctuation_enabled: false for VAD sentence breaks (low latency), true for semantic sentence breaks (high accuracy)
   - max_sentence_silence: silence threshold for VAD sentence breaks (200-6000 ms)' WHERE `id` = 'ASR_AliyunBLStream' AND MD5(`remark`) = '9eb89907152f8fa05b096664ae9df1f9';
UPDATE `ai_model_config` SET `remark` = 'Alibaba Cloud streaming ASR setup:
1. Alibaba Cloud ASR recognizes the audio in one pass. Alibaba Cloud ASR (streaming) recognizes it in real time
2. Streaming has lower latency, which suits voice interaction
3. Create an application in the Alibaba Cloud Intelligent Speech Interaction console and get its credentials
4. Supports real-time Chinese speech recognition, punctuation prediction, and inverse text normalization
5. Needs a network connection. Output files are saved in the tmp/ directory
How to apply:
1. Activate Intelligent Speech Interaction at https://nls-portal.console.aliyun.com/
2. Create a project and get the appkey at https://nls-portal.console.aliyun.com/applist
3. Get a temporary token at https://nls-portal.console.aliyun.com/overview (or set access_key_id and access_key_secret to get it automatically)
4. To manage tokens dynamically, set access_key_id and access_key_secret
5. max_sentence_silence sets the sentence break detection time in milliseconds. Default: 800
More parameters: https://help.aliyun.com/zh/isi/developer-reference/real-time-speech-recognition' WHERE `id` = 'ASR_AliyunStreamASR' AND MD5(`remark`) = '10cb6c5e69ce22d222b7c20ff044d331';
UPDATE `ai_model_config` SET `remark` = 'Baidu ASR setup:
1. Open https://console.bce.baidu.com/ai-engine/old/#/ai/speech/app/list
2. Create an application
3. Get the AppID, API Key, and Secret Key
4. Enter them in the configuration
Check your quota: https://console.bce.baidu.com/ai-engine/old/#/ai/speech/overview/resource/list
Language parameter: https://ai.baidu.com/ai-doc/SPEECH/0lbxfnc9b' WHERE `id` = 'ASR_BaiduASR' AND MD5(`remark`) = '4072691618f634de60c03982b2c349f0';
UPDATE `ai_model_config` SET `remark` = 'Doubao ASR setup:
1. Doubao ASR is billed per request. Doubao ASR (streaming) is billed by time
2. Billing per request is usually cheaper, but Doubao ASR (streaming) uses a large model and works better
3. Create an application in the Volcano Engine console and get the appid and access_token
4. Supports Chinese speech recognition
5. Needs a network connection
6. Output files are saved in the tmp/ directory
How to apply:
1. Open https://console.volcengine.com/speech/app
2. Create an application
3. Get the appid and access_token
4. Enter them in the configuration
To set hotwords, see https://www.volcengine.com/docs/6561/155738' WHERE `id` = 'ASR_DoubaoASR' AND MD5(`remark`) = '0053608a75f5d83114bead17f12e891f';
UPDATE `ai_model_config` SET `remark` = 'Doubao ASR (streaming) setup:
1. Doubao ASR is billed per request. Doubao ASR (streaming) is billed by time
2. Billing per request is usually cheaper, but Doubao ASR (streaming) uses a large model and works better
3. Create an application in the Volcano Engine console and get the appid and access_token
4. Supports Chinese speech recognition
5. Needs a network connection
6. Output files are saved in the tmp/ directory
How to apply:
1. Open https://console.volcengine.com/speech/app
2. Create an application
3. Get the appid and access_token
4. Enter them in the configuration
To set hotwords, see https://www.volcengine.com/docs/6561/155738
If you turn on multilingual recognition, set language. If it is empty, the model recognizes Chinese, English, Shanghainese, Hokkien, Sichuanese, Shaanxi dialect, and Cantonese. For other languages, see https://www.volcengine.com/docs/6561/1354869' WHERE `id` = 'ASR_DoubaoStreamASR' AND MD5(`remark`) = '231d7e4b3a84a115ac0e04944d61a206';
UPDATE `ai_model_config` SET `remark` = 'Doubao speech recognition model 2.0 setup (based on Volcano Engine seed-asr):
1. Register a Volcano Engine account at https://www.volcengine.com/
2. Activate Doubao streaming speech recognition model 2.0 at https://console.volcengine.com/speech/service/10038
3. Get the appid and access_token at the bottom of the page
4. There are two resource IDs:
   - Billed by the hour: volc.seedasr.sauc.duration
   - Billed by concurrency: volc.seedasr.sauc.concurrent

Full parameters: https://www.volcengine.com/docs/6561/109979

Notes:
- Model 2.0 uses the resource ID volc.seedasr.sauc.duration, which differs from Doubao speech recognition (streaming), volc.bigasr.sauc.duration
- Model 2.0 is cheaper. For high concurrency, use the concurrency resource ID' WHERE `id` = 'ASR_DoubaoStreamASRV2' AND MD5(`remark`) = 'e33ef153a4777b39e222a52b0d9bdc20';
UPDATE `ai_model_config` SET `remark` = 'FunASR local model setup:
1. Download the model files to the xiaozhi-server/models/SenseVoiceSmall directory
2. Recognizes Chinese, Japanese, Korean, and Cantonese
3. Runs locally, without a network connection
4. Audio to recognize is saved in the tmp/ directory
5. "Recognition language" sets the language: auto = detect automatically, zh = Chinese only, en = English, ja = Japanese, ko = Korean, yue = Cantonese' WHERE `id` = 'ASR_FunASR' AND MD5(`remark`) = 'a564aac1ec848488a10670a62b1f303e';
UPDATE `ai_model_config` SET `remark` = 'Deploy FunASR separately and use its API service, in five commands
1: mkdir -p ./funasr-runtime-resources/models
2: sudo docker run -d -p 10096:10095 --privileged=true -v $PWD/funasr-runtime-resources/models:/workspace/models registry.cn-hangzhou.aliyuncs.com/funasr_repo/funasr:funasr-runtime-sdk-online-cpu-0.1.12
You are now inside the container. 3: cd FunASR/runtime
Stay in the container and run 4: nohup bash run_server_2pass.sh --download-model-dir /workspace/models --vad-dir damo/speech_fsmn_vad_zh-cn-16k-common-onnx --model-dir iic/SenseVoiceSmall-onnx  --online-model-dir damo/speech_paraformer-large_asr_nat-zh-cn-16k-common-vocab8404-online-onnx  --punc-dir damo/punc_ct-transformer_zh-cn-common-vad_realtime-vocab272727-onnx --lm-dir damo/speech_ngram_lm_zh-cn-ai-wesp-fst --itn-dir thuduj12/fst_itn_zh --hotword /workspace/models/hotwords.txt > log.txt 2>&1 &
Then run 5: tail -f log.txt
The log shows the models downloading. When that finishes, you can connect
The steps above use the CPU. For a GPU, see https://github.com/modelscope/FunASR/blob/main/runtime/docs/SDK_advanced_guide_online_zh.md' WHERE `id` = 'ASR_FunASRServer' AND MD5(`remark`) = 'a31300a8c8f76687a07baab9a94ff2b1';
UPDATE `ai_model_config` SET `remark` = 'Groq ASR setup:
1. Log in to the Groq Console: https://console.groq.com/home
2. Create an API key: https://console.groq.com/keys
3. Choose the model whisper-large-v3-turbo or whisper-large-v3 (distil-whisper-large-v3-en only transcribes English)' WHERE `id` = 'ASR_GroqASR' AND MD5(`remark`) = 'a585b94c2cb80990bb00146dc5b5044b';
UPDATE `ai_model_config` SET `remark` = 'OpenAI ASR setup:
1. Create an organization on the OpenAI platform and get an api_key
2. Recognizes Chinese, English, Japanese, Korean, and more. See https://platform.openai.com/docs/guides/speech-to-text
3. Needs a network connection
4. Output files are saved in the tmp/ directory
How to apply:
1. Log in to the OpenAI Platform: https://auth.openai.com/log-in
2. Create an API key: https://platform.openai.com/settings/organization/api-keys
3. Choose the model gpt-4o-transcribe or GPT-4o mini Transcribe' WHERE `id` = 'ASR_OpenaiASR' AND MD5(`remark`) = '09536456ae4341dbe3c4ae8f55939646';
UPDATE `ai_model_config` SET `remark` = 'Qwen3-ASR-Flash setup:
1. Log in to Alibaba Cloud Bailian: https://bailian.console.aliyun.com/
2. Create an API key: https://bailian.console.aliyun.com/#/api-key
3. Qwen3-ASR-Flash is based on the Qwen multimodal model. It supports multiple languages, singing recognition, and noise rejection' WHERE `id` = 'ASR_Qwen3Flash' AND MD5(`remark`) = '0743c0d8d2d7b65b7db434edb407de29';
UPDATE `ai_model_config` SET `remark` = 'SherpaASR setup:
1. The model files are downloaded automatically to the models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17 directory
2. Recognizes Chinese, English, Japanese, Korean, Cantonese, and more
3. Runs locally, without a network connection
4. Output files are saved in the tmp/ directory' WHERE `id` = 'ASR_SherpaASR' AND MD5(`remark`) = '2a6bcba46bce34489d5c8449d9c9cae3';
UPDATE `ai_model_config` SET `remark` = 'Tencent ASR setup:
1. Create an application in the Tencent Cloud console and get the appid, secret_id, and secret_key
2. Supports Chinese speech recognition
3. Needs a network connection
4. Output files are saved in the tmp/ directory
How to apply:
1. Get your keys at https://console.cloud.tencent.com/cam/capi
2. Claim the free quota at https://console.cloud.tencent.com/asr/resourcebundle
3. Get the appid, secret_id, and secret_key
4. Enter them in the configuration' WHERE `id` = 'ASR_TencentASR' AND MD5(`remark`) = '186dfd8dd0778827860d12ca5c10d2f4';
UPDATE `ai_model_config` SET `remark` = 'VOSK ASR setup:
1. VOSK is an offline speech recognition library that supports many languages
2. Download a model first: https://alphacephei.com/vosk/models
3. For Chinese, vosk-model-small-cn-0.22 or vosk-model-cn-0.22 is recommended
4. Runs fully offline, without a network connection
5. Output files are saved in the tmp/ directory
Steps:
1. Download the model for your language at https://alphacephei.com/vosk/models
2. Unzip it into the models/vosk/ folder of the project
3. Set the model path in the configuration
4. The Chinese VOSK models output no punctuation, and put spaces between words' WHERE `id` = 'ASR_VoskASR' AND MD5(`remark`) = 'f0147d4eeb8edd02b62603e90fee8dc9';
UPDATE `ai_model_config` SET `remark` = 'iFlytek streaming speech recognition setup:
1. Log in to the iFlytek Open Platform: https://www.xfyun.cn/
2. Create a speech recognition application and get the APPID, APISecret, and APIKey
3. Parameters:
   - app_id: application ID, from the iFlytek Open Platform
   - api_key: API key, used for authentication
   - api_secret: API secret, used to sign requests
   - domain: recognition domain. Default: slm (smart speech transcription)
   - language: recognition language. Default: zh_cn (Chinese)
   - accent: dialect. Default: mandarin. Also supports cantonese and others
   - dwa: dynamic correction. Default: wpgs (on)
   - output_dir: directory for audio files. Default: tmp/
4. Recognizes speech in real time, which suits voice interaction
5. Supports several dialects and languages' WHERE `id` = 'ASR_XunfeiStream' AND MD5(`remark`) = '572f8235c3ea8433bf1f5eadaca95914';
UPDATE `ai_model_config` SET `remark` = 'Function call intent recognition:
1. Uses the function_call feature of the LLM to recognize intents
2. The selected LLM must support function_call
3. Calls tools only when needed, so it is fast' WHERE `id` = 'Intent_function_call' AND MD5(`remark`) = '170291e942724c638992b5f6a82dc98a';
UPDATE `ai_model_config` SET `remark` = 'LLM intent recognition:
1. Uses a separate LLM to recognize intents
2. Uses the model in selected_module.LLM by default
3. Can use its own LLM, such as the free ChatGLMLLM
4. Works with any LLM, but takes longer
Setup:
1. Set the LLM to use in the llm field
2. If it is empty, the model in selected_module.LLM is used' WHERE `id` = 'Intent_intent_llm' AND MD5(`remark`) = '8cd5033cf93dd1cfb947eb98bfa758d0';
UPDATE `ai_model_config` SET `remark` = 'No intent recognition:
1. Does not recognize intents
2. Passes every conversation straight to the LLM
3. Needs no setup
4. Suits simple conversations' WHERE `id` = 'Intent_nointent' AND MD5(`remark`) = '9da3e4a3e5f0f5b37b5c63b99e240900';
UPDATE `ai_model_config` SET `remark` = 'Alibaba Cloud Bailian application setup:
1. Open https://bailian.console.aliyun.com/?apiKey=1#/api-key
2. Get the app_id and api_key
3. Enter them in the configuration' WHERE `id` = 'LLM_AliAppLLM' AND MD5(`remark`) = 'bf639454bbf3956542109993d867dca5';
UPDATE `ai_model_config` SET `remark` = 'Qwen setup:
1. Open https://bailian.console.aliyun.com/?apiKey=1#/api-key
2. Get an API key
3. Enter it in the configuration. The model is currently set to qwen-flash
4. Supports custom parameters: temperature=0.7, max_tokens=500, top_p=1, top_k=50' WHERE `id` = 'LLM_AliLLM' AND MD5(`remark`) = '9866dcaf870997ef8d44e7985530eef3';
UPDATE `ai_model_config` SET `remark` = 'ChatGLM setup:
1. Open https://bigmodel.cn/usercenter/proj-mgmt/apikeys
2. Register and get an API key
3. Enter it in the configuration' WHERE `id` = 'LLM_ChatGLMLLM' AND MD5(`remark`) = 'd4d45237bbcff7eed3c69b069dafacdd';
UPDATE `ai_model_config` SET `remark` = 'Coze setup:
1. Uses the Coze platform
2. Needs a bot_id, a user_id, and a personal access token
3. Needs a network connection
How to apply:
1. Open https://www.coze.cn/open/oauth/pats
2. Get a personal access token
3. Work out the bot_id and user_id
4. Enter them in the configuration' WHERE `id` = 'LLM_CozeLLM' AND MD5(`remark`) = 'e410796fe8b618a3b0e3c369cfb27f43';
UPDATE `ai_model_config` SET `remark` = 'DeepSeek setup:
1. Open https://platform.deepseek.com/
2. Register and get an API key
3. Enter it in the configuration' WHERE `id` = 'LLM_DeepSeekLLM' AND MD5(`remark`) = '34c83ca0bd08895c6d35ab2ed97658d3';
UPDATE `ai_model_config` SET `remark` = 'Dify setup:
1. Open https://cloud.dify.ai/
2. Register and get an API key
3. Enter it in the configuration
4. Supports several conversation modes: workflows/run, chat-messages, completion-messages
5. The role set on this platform has no effect. Set it in the Dify console
Note: a local Dify deployment is recommended, because the public cloud API may be restricted in some parts of China' WHERE `id` = 'LLM_DifyLLM' AND MD5(`remark`) = 'c40265d7118b991423683aa899a1123d';
UPDATE `ai_model_config` SET `remark` = 'Doubao LLM setup:
1. Open https://console.volcengine.com/ark/region:ark+cn-beijing/openManagement
2. Activate Doubao-Seed-2.0-Lite
3. Get an API key at https://console.volcengine.com/ark/region:ark+cn-beijing/apiKey
4. Enter it in the configuration
5. doubao-seed-2-0-lite-260215 is currently recommended
Note: there is a free quota of 500000 tokens' WHERE `id` = 'LLM_DoubaoLLM' AND MD5(`remark`) = '1d7aea274d796a67ad3841e93e2b3eb9';
UPDATE `ai_model_config` SET `remark` = 'FastGPT setup:
1. Uses the FastGPT platform
2. Needs a network connection
3. The prompt in this configuration has no effect. Set it in the FastGPT console
4. Supports custom variables
How to apply:
1. Open https://cloud.tryfastgpt.ai/account/apikey
2. Get an API key
3. Enter it in the configuration' WHERE `id` = 'LLM_FastgptLLM' AND MD5(`remark`) = '4583e7588b25dd1aed071ee032ec4ac1';
UPDATE `ai_model_config` SET `remark` = 'Gemini setup:
1. Uses the Google Gemini API
2. The model is currently set to gemini-2.0-flash
3. Needs a network connection
4. Supports a proxy
How to apply:
1. Open https://aistudio.google.com/apikey
2. Create an API key
3. Enter it in the configuration
Note: if you use it within China, follow the Interim Measures for the Management of Generative AI Services' WHERE `id` = 'LLM_GeminiLLM' AND MD5(`remark`) = '5ef8bb7390f6d9e372b5f49d1032d12c';
UPDATE `ai_model_config` SET `remark` = 'LM Studio setup:
1. Uses a local LM Studio service
2. The model is currently set to deepseek-r1-distill-llama-8b@q4_k_m
3. Runs locally, without a network connection
4. Download the model first
Deployment:
1. Install LM Studio
2. Download a model from the community
3. Make sure the service runs at http://localhost:1234/v1' WHERE `id` = 'LLM_LMStudioLLM' AND MD5(`remark`) = '788f34b557d179bac05c3e830ed65979';
UPDATE `ai_model_config` SET `remark` = 'Ollama setup:
1. Install Ollama
2. Run: ollama pull qwen2.5
3. Make sure the service runs at http://localhost:11434
4. Behind an authenticating gateway, or with Ollama Cloud, enter an api_key' WHERE `id` = 'LLM_OllamaLLM' AND MD5(`remark`) = '5fc2aab28e7d8fdc7be1239f5348cc83';
UPDATE `ai_model_config` SET `remark` = 'Volcano Engine edge LLM gateway setup (LLM):
1. Uses the Volcano Engine edge LLM gateway
2. Needs a gateway access key
3. Needs a network connection
4. Supports function_call
How to apply:
1. Open https://console.volcengine.com/vei/aigateway/
2. Create a gateway access key, then search for and select Doubao-pro-32k-functioncall
3. To use speech synthesis too, also select Doubao speech synthesis (Doubao-语音合成)
4. Get the key at https://console.volcengine.com/vei/aigateway/tokens-list
5. Enter it in the configuration' WHERE `id` = 'LLM_VolcesAiGatewayLLM' AND MD5(`remark`) = 'ad5c29f3e8f47da130d1e076e8038cf3';
UPDATE `ai_model_config` SET `remark` = 'Xinference setup:
1. Uses a local Xinference service
2. The model is currently set to qwen2.5:72b-AWQ
3. Runs locally, without a network connection
4. Start the model first
Deployment:
1. Install Xinference
2. Start the service and load the model
3. Make sure the service runs at http://localhost:9997' WHERE `id` = 'LLM_XinferenceLLM' AND MD5(`remark`) = 'be97c462cbff69ff3c47ab4f6f204ae0';
UPDATE `ai_model_config` SET `remark` = 'Xinference small model setup:
1. Uses a local Xinference service
2. The model is currently set to qwen2.5:3b-AWQ
3. Runs locally, without a network connection
4. Used for intent recognition
Deployment:
1. Install Xinference
2. Start the service and load the model
3. Make sure the service runs at http://localhost:9997' WHERE `id` = 'LLM_XinferenceSmallLLM' AND MD5(`remark`) = 'cb2162453102fa44d620a78836e4b4d3';
UPDATE `ai_model_config` SET `remark` = 'iFlytek Spark LLM setup:
1. Log in to the iFlytek Open Platform: https://www.xfyun.cn/
2. Create a Spark LLM application and get the API Password
3. Parameters:
   - api_password: API Password, from the iFlytek Open Platform
   - model_name: model name, such as generalv3.5 or generalv3
   - base_url: API address. Default: https://spark-api-open.xf-yun.com/v1
   - temperature: controls randomness, from 0 to 1. Default: 0.5
   - max_tokens: maximum number of output tokens. Default: 2048
   - top_p: nucleus sampling, controls the variety of words. Default: 1.0
   - frequency_penalty: reduces repetition. Default: 0.0
4. Each model has its own api_password. When you change the model, look up its api_password' WHERE `id` = 'LLM_XunfeiSparkLLM' AND MD5(`remark`) = 'e1696a390c6ecfd8233d9a2026163159';
UPDATE `ai_model_config` SET `remark` = 'Local short-term memory:
1. Saves the conversation history in local storage
2. Summarizes conversations with the LLM in selected_module
3. The data stays local and is not uploaded to a server
4. Suits situations where privacy matters
5. Needs no setup' WHERE `id` = 'Memory_mem_local_short' AND MD5(`remark`) = '363230442b51d3b69f2eebe754956631';
UPDATE `ai_model_config` SET `remark` = 'Only reports the chat history, without summarizing it into memory' WHERE `id` = 'Memory_mem_report_only' AND MD5(`remark`) = '69050e2db4bd74baecaf25912d5d22f3';
UPDATE `ai_model_config` SET `remark` = 'Mem0AI memory setup:
1. Saves the conversation history with the Mem0AI service
2. Needs an API key
3. Needs a network connection
4. 1000 free calls a month
How to apply:
1. Open https://app.mem0.ai/dashboard/api-keys
2. Get an API key
3. Enter it in the configuration' WHERE `id` = 'Memory_mem0ai' AND MD5(`remark`) = 'c40f1fd0e776b535a8803bfe0764b7de';
UPDATE `ai_model_config` SET `remark` = 'No memory:
1. Does not save the conversation history
2. Every conversation is independent
3. Needs no setup
4. Suits situations with strict privacy needs' WHERE `id` = 'Memory_nomem' AND MD5(`remark`) = '9b2e8c09987c592ae9fac9219896ec0f';
UPDATE `ai_model_config` SET `remark` = 'PowerMem is an open-source agent memory component from OceanBase. It summarizes memory with a local LLM
GitHub: https://github.com/oceanbase/powermem
Website: https://www.powermem.ai/
Examples: https://github.com/oceanbase/powermem/tree/main/examples

[Cost]
PowerMem itself is free. The cost depends on the LLM and database you choose:
- sqlite + a free LLM (such as glm-4-flash) = completely free
- A cloud LLM or cloud database = billed by that service

[enable_user_profile] User profiles
- false: normal memory mode (AsyncMemory)
- true: user profile mode (UserMemory), which extracts user information automatically
- Supported by: oceanbase, seekdb, sqlite (powermem 0.3.0+)

[llm] LLM settings, used to summarize memory and extract user profiles
  provider: LLM provider. Options:
    - qwen: Qwen (https://bailian.console.aliyun.com/?apiKey=1#/api-key)
    - openai: OpenAI-compatible API
    - zhipu: Zhipu AI (https://bigmodel.cn/usercenter/proj-mgmt/apikeys). The free glm-4-flash is recommended
  config: LLM parameters
    - api_key: API key (required)
    - model: model name, such as qwen-plus or glm-4-flash
    - openai_base_url: custom service address (optional), such as https://api.openai.com/v1
  Examples:
    {"provider": "zhipu", "config": {"api_key": "your_key", "model": "glm-4-flash"}}
    {"provider": "qwen", "config": {"api_key": "your_key", "model": "qwen-plus"}}

[embedder] Embedding settings, used to turn memories into vectors
  provider: embedding model provider. Options:
    - qwen: Qwen
    - openai: OpenAI-compatible API
  config: embedding parameters
    - api_key: API key (required)
    - model: model name, such as text-embedding-v4 or text-embedding-3-small
    - openai_base_url: custom service address (optional)
    - embedding_dims: vector dimensions (optional). Set it if the value is not 1536
  Example:
    {"provider": "openai", "config": {"api_key": "your_key", "model": "text-embedding-v4", "openai_base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1"}}

[vector_store] Database settings, used to store the vectors
  provider: database type. Options:
    - sqlite: lightweight local database (recommended to get started, needs no setup)
    - oceanbase: OceanBase (recommended for production, best performance)
    - seekdb: SeekDB (recommended, all-in-one storage for AI applications)
    - postgres: PostgreSQL

  SQLite (needs no setup):
    {"provider": "sqlite", "config": {}}

  OceanBase example:
    {"provider": "oceanbase", "config": {
      "host": "127.0.0.1",
      "port": 2881,
      "user": "root@test",
      "password": "your_password",
      "db_name": "powermem",
      "collection_name": "memories",
      "embedding_model_dims": 1024
    }}
  Notes:
    - collection_name: default table name. If you get a dimension error, delete this table or change the name
    - embedding_model_dims: vector dimensions. Must match the model of the embedder
      For example, Zhipu embedding-2 has 1024 dimensions and embedding-3 has 2048

[Recommended combinations]
1. Completely free:
   - LLM: zhipu + glm-4-flash (free)
   - Embedder: Qwen text-embedding-v4
   - Database: sqlite

2. Production:
   - LLM: qwen-plus or another commercial model
   - Embedder: text-embedding-v4
   - Database: oceanbase or seekdb' WHERE `id` = 'Memory_powermem' AND MD5(`remark`) = 'e9da7785e0a2fae4fc539ded677d18c2';
UPDATE `ai_model_config` SET `remark` = 'For the full deployment guide, see docs/ragflow-integration.md in this repository.
After you deploy, register, and log in, click your avatar at the top right to get the RAGFlow API key and API server address. Before you use RAGFlow, add models in Model Provider and set the default models.' WHERE `id` = 'RAG_RAGFlow' AND MD5(`remark`) = 'be4aa9c29816049bdd715ea7bef095a9';
UPDATE `ai_model_config` SET `remark` = 'Alibaba Cloud Bailian streaming TTS setup:
1. For the API key, enter a DashScope API Key that works in the current workspace
2. In public mode, you can use wss://dashscope.aliyuncs.com/api-ws/v1/inference/
3. For a workspace in China North 2 (Beijing), enter wss://<WorkspaceId>.cn-beijing.maas.aliyuncs.com/api-ws/v1/inference
4. For a workspace in Singapore, enter wss://<WorkspaceId>.ap-southeast-1.maas.aliyuncs.com/api-ws/v1/inference
5. Replace <WorkspaceId> with your workspace ID. Only official Alibaba Cloud WSS inference addresses are supported
6. Supports CosyVoice streaming synthesis, with volume, speed, and pitch settings' WHERE `id` = 'TTS_AliBLStreamTTS' AND MD5(`remark`) = '34d2302677ee82a84cb6ccaddfa55e5f';
UPDATE `ai_model_config` SET `remark` = 'Alibaba Cloud streaming TTS setup:
1. Alibaba Cloud TTS synthesizes the audio in one pass. Alibaba Cloud TTS (streaming) synthesizes it in real time
2. Streaming has lower latency, which suits voice interaction
3. Create an application in the Alibaba Cloud Intelligent Speech Interaction console and get its credentials
4. Supports CosyVoice large model voices, which sound more natural
5. Supports changing the volume, speed, and pitch in real time
How to apply:
1. Activate Intelligent Speech Interaction at https://nls-portal.console.aliyun.com/
2. Create a project and get the appkey at https://nls-portal.console.aliyun.com/applist
3. Get a temporary token at https://nls-portal.console.aliyun.com/overview (or set access_key_id and access_key_secret to get it automatically)
4. To manage tokens dynamically, set access_key_id and access_key_secret
5. Choose a server region near you, such as Beijing or Shanghai, for lower latency
6. voice accepts CosyVoice large model voices, such as longxiaochun and longyueyue
More parameters: https://help.aliyun.com/zh/isi/developer-reference/real-time-speech-synthesis' WHERE `id` = 'TTS_AliyunStreamTTS' AND MD5(`remark`) = '7051aa265bcd2d3c0a1e68a953788528';
UPDATE `ai_model_config` SET `remark` = 'Alibaba Cloud TTS setup:
1. Activate Intelligent Speech Interaction on Alibaba Cloud
2. Supports many voices. The voice is currently set to xiaoyun
3. Needs a network connection
4. Output files are saved in the tmp/ directory
How to apply:
1. Activate the service at https://nls-portal.console.aliyun.com/
2. Get the appkey at https://nls-portal.console.aliyun.com/applist
3. Get the token at https://nls-portal.console.aliyun.com/overview
4. Enter them in the configuration
Note: the token expires after 24 hours. For long-term use, set access_key_id and access_key_secret' WHERE `id` = 'TTS_AliyunTTS' AND MD5(`remark`) = '5852e43232c7f874d680082b4ba4100e';
UPDATE `ai_model_config` SET `remark` = 'SiliconFlow TTS setup:
1. Open https://cloud.siliconflow.cn/account/ak
2. Register and get an API key
3. Enter it in the configuration' WHERE `id` = 'TTS_CosyVoiceSiliconflow' AND MD5(`remark`) = '7d49109565ba08de045eecf0962b0f1f';
UPDATE `ai_model_config` SET `remark` = 'Coze (China) speech synthesis setup:
1. Register and log in at https://www.coze.cn/
2. Create an application and get the access_token
3. Choose a voice ID
Audio parameters:
- response_format: audio format: pcm, wav, or mp3
- speed: from 0.5 to 2. Default: 1
- loudness_rate: volume gain, from -50 to 100. Default: 0' WHERE `id` = 'TTS_CozeCnTTS' AND MD5(`remark`) = '757c098222454a3da1a361b746728d55';
UPDATE `ai_model_config` SET `remark` = 'Custom TTS setup:
1. Connects to your own TTS API. The request parameters can be customized, so it works with many TTS services
2. The examples use a local KokoroTTS deployment
3. With a CPU only: docker run -p 8880:8880 ghcr.io/remsky/kokoro-fastapi-cpu:latest
4. With a GPU: docker run --gpus all -p 8880:8880 ghcr.io/remsky/kokoro-fastapi-gpu:latest
Settings:
1. Set the request parameters in params, in JSON format
   For KokoroTTS: { "input": "{prompt_text}", "speed": 1, "voice": "zm_yunxi", "stream": true, "download_format": "mp3", "response_format": "mp3", "return_download_link": true }
2. Set the request headers in headers
3. Set the format of the returned audio' WHERE `id` = 'TTS_CustomTTS' AND MD5(`remark`) = '4ecf16f58b0f834ad854d391e82623ce';
UPDATE `ai_model_config` SET `remark` = 'Doubao TTS setup:
1. Open https://console.volcengine.com/speech/service/8
2. Create an application in the Volcano Engine console and get the appid and access_token
3. Volcano Engine speech has to be paid for. It starts at 30 yuan, which gives you a concurrency of 100. The free version has a concurrency of only 2 and often returns TTS errors
4. After you buy the service and the free voices, it can take about half an hour before they work
5. Enter the values in the configuration' WHERE `id` = 'TTS_DoubaoTTS' AND MD5(`remark`) = 'b8ec2c803daaf06d8d0943b01f0d359a';
UPDATE `ai_model_config` SET `remark` = 'EdgeTTS setup:
1. Uses the Microsoft Edge TTS service
2. Supports many languages and voices
3. Free, with no registration
4. Needs a network connection
5. Output files are saved in the tmp/ directory
6. Speed: -100 to 100. 0 is normal
7. Volume: 0 to 100. 50 is normal
8. Pitch: -100 to 100. 0 is normal' WHERE `id` = 'TTS_EdgeTTS' AND MD5(`remark`) = '1299f883496df0f9f26f69d300f84b43';
UPDATE `ai_model_config` SET `remark` = 'FishSpeech setup:
1. Needs a local FishSpeech service
2. Supports custom voices
3. Runs locally, without a network connection
4. Output files are saved in the tmp/ directory
5. See the guide in docs/fish-speech-integration.md in this repository' WHERE `id` = 'TTS_FishSpeech' AND MD5(`remark`) = '876f0705fbed485dcef0164a198a2af6';
UPDATE `ai_model_config` SET `remark` = 'GPT-SoVITS V2 setup:
1. Needs a local GPT-SoVITS service
2. Supports custom voice cloning
3. Runs locally, without a network connection
4. Output files are saved in the tmp/ directory
Deployment:
1. Example command to start the service: python api_v2.py -a 127.0.0.1 -p 9880 -c GPT_SoVITS/configs/demo.yaml' WHERE `id` = 'TTS_GPT_SOVITS_V2' AND MD5(`remark`) = 'd0a5aff9b51d6c430dd91f22cb15db64';
UPDATE `ai_model_config` SET `remark` = 'GPT-SoVITS V3 setup:
1. Needs a local GPT-SoVITS V3 service
2. Supports custom voice cloning
3. Runs locally, without a network connection
4. Output files are saved in the tmp/ directory' WHERE `id` = 'TTS_GPT_SOVITS_V3' AND MD5(`remark`) = '1734bdb878ff9843ec44c1d9fe3a9b23';
UPDATE `ai_model_config` SET `remark` = 'Doubao speech synthesis model 2.0 setup (based on Volcano Engine seed-tts-2.0):
1. Register a Volcano Engine account at https://www.volcengine.com/
2. Activate the speech synthesis model and buy voices at https://console.volcengine.com/speech/service/10035
3. Get the appid and access_token at the bottom of the page
4. The resource ID is always seed-tts-2.0
5. Connection reuse: reuses the WebSocket connection to reduce overhead. Default: true (while a device is listening, its idle connection still counts toward your concurrency)

Full parameters: https://www.volcengine.com/docs/6561/1329505
[audio_params] Audio output settings. You can add any audio parameter that Volcano Engine supports
  - speech_rate: speed (-50 to 100). Default: 0
  - loudness_rate: volume (-50 to 100). Default: 0
  Example: {"speech_rate": 10, "loudness_rate": 5}

[additions] Advanced text processing settings. You can add any advanced parameter that Volcano Engine supports
  - post_process.pitch: pitch (-12 to 12). Default: 0
  - aigc_metadata: AIGC metadata settings
  - cache_config: cache settings
  Example: {"post_process": {"pitch": 2}, "aigc_metadata": {}, "cache_config": {}}

Notes:
- Model 2.0 uses the resource ID seed-tts-2.0, which differs from Volcano Engine bidirectional streaming TTS (volc.service_type.10029)
- Voice list: https://www.volcengine.com/docs/6561/1257544
- You can add more parameters by following the Volcano Engine API documentation' WHERE `id` = 'TTS_HSDSTTS_V2' AND MD5(`remark`) = '37e27fe80be0bca1327b09b1b0d4c17f';
UPDATE `ai_model_config` SET `remark` = 'Volcano Engine bidirectional streaming TTS setup:
1. Register a Volcano Engine account at https://www.volcengine.com/
2. Activate the speech synthesis model and buy voices at https://console.volcengine.com/speech/service/10007
3. Get the appid and access_token at the bottom of the page
4. The resource ID is always volc.service_type.10029 (large model speech synthesis and voice mixing)
5. Connection reuse: reuses the WebSocket connection to reduce overhead. Default: true (while a device is listening, its idle connection still counts toward your concurrency)

Full parameters: https://www.volcengine.com/docs/6561/1329505
[audio_params] Audio output settings. You can add any audio parameter that Volcano Engine supports
  - speech_rate: speed (-50 to 100). Default: 0
  - loudness_rate: volume (-50 to 100). Default: 0
  - emotion: emotion type (only some voices). Options: neutral, happy, sad, angry, fearful, disgusted, surprised
  - emotion_scale: emotion strength (1 to 5). Default: 4
  Example: {"speech_rate": 10, "loudness_rate": 5, "emotion": "happy", "emotion_scale": 4}

[additions] Advanced text processing settings. You can add any advanced parameter that Volcano Engine supports
  - post_process.pitch: pitch (-12 to 12). Default: 0
  - aigc_metadata: AIGC metadata settings
  - cache_config: cache settings
  Example: {"post_process": {"pitch": 2}, "aigc_metadata": {}, "cache_config": {}}

[mix_speaker] Voice mixing settings, which blend several voices (TTS 1.0 only)
  Example:
    {"speakers": [
      {"source_speaker": "zh_male_bvlazysheep","mix_factor": 0.3}, 
      {"source_speaker": "BV120_streaming","mix_factor": 0.3}, 
      {"source_speaker": "zh_male_ahu_conversation_wvae_bigtts","mix_factor": 0.4}
    ]}

Notes:
- Only some voices support the emotion parameters (emotion, emotion_scale)
- Voice list: https://www.volcengine.com/docs/6561/1257544
- You can add more parameters by following the Volcano Engine API documentation
- Voice mixing is mainly for voices of Doubao speech synthesis model 1.0. To use it, set req_params.speaker to custom_mix_bigtts' WHERE `id` = 'TTS_HuoshanDoubleStreamTTS' AND MD5(`remark`) = '0fe106df2d1a190947bc02fe95d33c1c';
UPDATE `ai_model_config` SET `remark` = 'Index-TTS-vLLM streaming TTS setup:
1. Index-TTS-vLLM is a vLLM inference service based on Index-TTS, with streaming speech synthesis
2. Supports many natural voices and suits all kinds of voice interaction
3. Deploy the Index-TTS-vLLM service first, then set the API address
4. Synthesizes in real time with low latency
5. Supports custom voices, which you register in the assets folder of that project
Deployment:
1. Clone the project: git clone https://github.com/Ksuriuri/index-tts-vllm.git
2. Install the dependencies: pip install -r requirements.txt
3. Start the service: python app.py
4. The service runs at http://127.0.0.1:11996 by default
5. For more voices, register them in the assets folder of that project
6. Supports several audio formats, such as pcm, wav, and mp3
More settings: https://github.com/Ksuriuri/index-tts-vllm/blob/master/README.md' WHERE `id` = 'TTS_IndexStreamTTS' AND MD5(`remark`) = 'dda0ee6e37d23672a27dcaae8fe60ab1';
UPDATE `ai_model_config` SET `remark` = 'Minimax streaming TTS setup:
1. Apply for a Minimax API Key first
2. Enter your Group ID
3. Supports many voice settings and audio parameters
4. Synthesizes in real time with low latency
5. Supports custom pronunciation dictionaries and voice weights
6. Hidden parameters: voice settings (voice_setting), pronunciation dictionary (pronunciation_dict), voice weights (timber_weights)
   - speed: [0.5,2]. Default: 1.0. Higher is faster
   - vol: volume, (0,10]. Default: 1.0. Higher is louder
   - pitch: [-12,12]. Default: 0. Must be an integer
   - emotion: emotion of the speech, one of ["happy", "sad", "angry", "fearful", "disgusted", "surprised", "calm"]. Only works with speech-2.5-hd-preview, speech-2.5-turbo-preview, speech-02-hd, speech-02-turbo, speech-01-turbo, and speech-01-hd
   - Set either timbre_weights or voice_id
   - voice_id: ID of the voice, set together with weight
   - weight: weight of the voice, [1,100]. Up to 4 voices can be mixed' WHERE `id` = 'TTS_MinimaxStreamTTS' AND MD5(`remark`) = 'afe424394169ba58c64674f94693fe1a';
UPDATE `ai_model_config` SET `remark` = 'OpenAI TTS setup:
1. Get an API key from the OpenAI platform
2. Supports many voices. The voice is currently set to onyx
3. Needs a network connection
4. Output files are saved in the tmp/ directory
How to apply:
1. Get an API key at https://platform.openai.com/api-keys
2. Enter it in the configuration
Note: a proxy is needed in mainland China' WHERE `id` = 'TTS_OpenAITTS' AND MD5(`remark`) = 'e6632565aafed4669152bdb1d9dfa532';
UPDATE `ai_model_config` SET `remark` = 'PaddleSpeechTTS setup:
1. PaddleSpeech is an open-source speech synthesis tool from Baidu PaddlePaddle. It supports local offline deployment and model training. PaddlePaddle: https://www.paddlepaddle.org.cn/
2. Only streaming over WebSocket is supported. See docs/paddlespeech-deploy.md in this repository
3. Deploy the paddlespeech service locally first. It runs at ws://127.0.0.1:8092/paddlespeech/tts/streaming by default
4. Supports custom speakers, speed, volume, and sample rate' WHERE `id` = 'TTS_PaddleSpeechTTS' AND MD5(`remark`) = '95b3cca639a2672417ffcbd7dd6af053';
UPDATE `ai_model_config` SET `remark` = 'Tencent TTS setup:
1. Activate the speech service on Tencent Cloud
2. Supports many voices. The voice is currently set to 101001
3. Needs a network connection
4. Output files are saved in the tmp/ directory
How to apply:
1. Get your keys at https://console.cloud.tencent.com/cam/capi
2. Claim the free quota at https://console.cloud.tencent.com/tts/resourcebundle
3. Create an application
4. Get the appid, secret_id, and secret_key
5. Enter them in the configuration
Audio parameters:
- format: audio format: pcm, wav, or mp3
- speed: from -2 to 6. Default: 0
- volume: from -10 to 10. Default: 0' WHERE `id` = 'TTS_TencentTTS' AND MD5(`remark`) = 'c003412277781a5811f8349abec18152';
UPDATE `ai_model_config` SET `remark` = '302AI TTS setup:
1. Create an account on the 302 platform and get an API key
2. Supports many voices. The voice is currently set to Xiaohe
3. Needs a network connection
4. Output files are saved in the tmp/ directory
How to apply:
1. Register at https://dash.302.ai/
2. Get an API key at https://dash.302.ai/apis/list
3. Enter it in the configuration
Price: $35 per million characters' WHERE `id` = 'TTS_TTS302AI' AND MD5(`remark`) = 'a6c83c4ac33f82f9c8a39842cf5ecd93';
UPDATE `ai_model_config` SET `remark` = 'Volcano Engine edge LLM gateway setup (TTS):
1. Open https://console.volcengine.com/vei/aigateway/
2. Create a gateway access key, then search for and select Doubao speech synthesis (Doubao-语音合成)
3. To use the LLM too, also select Doubao-pro-32k-functioncall
4. Get the key at https://console.volcengine.com/vei/aigateway/tokens-list
5. Enter it in the configuration
Voice list: https://www.volcengine.com/docs/6561/1257544' WHERE `id` = 'TTS_VolcesAiGatewayTTS' AND MD5(`remark`) = '8b3452e1b62e19dba7f449108a0c7a32';
UPDATE `ai_model_config` SET `remark` = 'iFlytek streaming TTS setup:
1. Log in to the iFlytek speech platform and create an application: https://console.xfyun.cn/app/myapp
2. Choose the service you need and get its API settings: https://console.xfyun.cn/services/uts
3. Buy the service for your application (APPID), such as hyper-realistic synthesis: https://console.xfyun.cn/services/uts
4. Supports real-time bidirectional streaming with low latency
5. Supports conversational style settings and audio parameters. V5 voices do not support the conversational style settings
6. Supports changing the volume, speed, and pitch in real time' WHERE `id` = 'TTS_XunFeiStreamTTS' AND MD5(`remark`) = '8d477fc71ba5e91f3536c42f74ebf193';
UPDATE `ai_model_config` SET `remark` = 'SileroVAD setup:
1. Detects voice activity with the SileroVAD model
2. Runs locally, without a network connection
3. Download the model files to the models/snakers4_silero-vad directory
4. Parameters:
   - threshold: 0.5 (voice detection threshold)
   - min_silence_duration_ms: 700 (minimum silence, in milliseconds)
5. If you make long pauses when speaking, increase min_silence_duration_ms' WHERE `id` = 'VAD_SileroVAD' AND MD5(`remark`) = 'e67fe92c665c85fa3a74883e21f67523';
UPDATE `ai_model_config` SET `remark` = 'Zhipu vision AI setup:
1. Open https://bigmodel.cn/usercenter/proj-mgmt/apikeys
2. Register and get an API key
3. Enter it in the configuration' WHERE `id` = 'VLLM_ChatGLMVLLM' AND MD5(`remark`) = 'e553a2b5fa8c11314b77d939f50f8ac0';
UPDATE `ai_model_config` SET `remark` = 'Qwen vision model setup:
1. Open https://bailian.console.aliyun.com/?tab=model#/api-key
2. Register and get an API key
3. Enter it in the configuration' WHERE `id` = 'VLLM_QwenVLVLLM' AND MD5(`remark`) = 'f6948448b942a022f36aee0956d97067';
