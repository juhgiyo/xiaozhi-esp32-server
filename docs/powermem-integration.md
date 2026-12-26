# PowerMem Memory Component Integration Guide

## Introduction

[PowerMem](https://www.powermem.ai/) is an open source agent memory component from OceanBase. It uses a local LLM for memory summarization and intelligent retrieval, providing efficient memory management for AI agents.

Cost: PowerMem itself is free and open source. The actual cost depends on the LLM and database you choose:
- SQLite + a free LLM (such as Zhipu glm-4-flash) = **completely free**
- A cloud LLM or cloud database = charged by the corresponding service

> 💡 **Performance tip**: PowerMem performs best with OceanBase. SQLite is recommended only when resources are limited.

- **GitHub**: https://github.com/oceanbase/powermem
- **Website**: https://www.powermem.ai/
- **Examples**: https://github.com/oceanbase/powermem/tree/main/examples

## Features

- **Local summarization**: Summarizes and extracts memories locally through an LLM
- **User profiles**: Automatically extracts user information (name, occupation, interests, etc.) through `UserMemory` and keeps the user profile up to date
- **Intelligent forgetting**: Automatically "forgets" outdated noise based on the Ebbinghaus forgetting curve
- **Multiple storage backends**: Supports OceanBase (recommended, best performance), SeekDB (recommended, all-in-one storage for AI applications), PostgreSQL, and SQLite (lightweight alternative)
- **Multiple LLMs**: Supports Qwen, Zhipu (glm-4-flash is free), OpenAI, and more
- **Intelligent retrieval**: Semantic retrieval based on vector search
- **Private deployment**: Fully supports local private deployment
- **Asynchronous operation**: Efficient asynchronous memory management

## Installation

PowerMem is already included in the project dependencies. To install it manually:

```bash
pip install powermem
```

## Configuration

### Basic configuration

Configure PowerMem in `config.yaml`:

```yaml
selected_module:
  Memory: powermem

Memory:
  powermem:
    type: powermem
    # Whether to enable user profiles
    # User profiles support: oceanbase, seekdb, sqlite (powermem 0.3.0+)
    enable_user_profile: true
    
    # ========== LLM configuration ==========
    llm:
      provider: openai  # Options: qwen, openai, zhipu, etc.
      config:
        api_key: your-llm-api-key
        model: qwen-plus
        # openai_base_url: https://api.openai.com/v1  # Optional, custom service address
    
    # ========== Embedding configuration ==========
    embedder:
      provider: openai  # Options: qwen, openai, etc.
      config:
        api_key: your-embedding-api-key
        model: text-embedding-v4
        openai_base_url: https://dashscope.aliyuncs.com/compatible-mode/v1
        # embedding_dims: 1024  # Vector dimensions, required if not 1536
    
    # ========== Database configuration ==========
    vector_store:
      provider: sqlite  # Options: oceanbase (recommended), seekdb (recommended), postgres, sqlite (lightweight)
      config: {}  # SQLite needs no extra configuration
```

### Configuration parameters

#### LLM configuration

| Parameter | Description | Options |
|------|------|--------|
| `llm.provider` | LLM provider | `qwen`, `openai`, `zhipu`, etc. |
| `llm.config.api_key` | API key | - |
| `llm.config.model` | Model name | Depends on the provider |
| `llm.config.openai_base_url` | Custom service address (optional) | - |

#### Embedding configuration

| Parameter | Description | Options |
|------|------|--------|
| `embedder.provider` | Embedding model provider | `qwen`, `openai`, etc. |
| `embedder.config.api_key` | API key | - |
| `embedder.config.model` | Model name | Depends on the provider |
| `embedder.config.openai_base_url` | Custom service address (optional) | - |

#### Database configuration

| Parameter | Description | Options |
|------|------|--------|
| `vector_store.provider` | Storage backend type | `oceanbase` (recommended), `seekdb` (recommended), `postgres`, `sqlite` (lightweight) |
| `vector_store.config` | Database connection settings | Depends on the provider |

### Memory modes

PowerMem supports two memory modes:

| Mode | Configuration | Function | Storage requirements |
|------|------|------|----------|
| **Basic memory** | `enable_user_profile: false` | Stores and retrieves conversation memories | All databases supported |
| **User profiles** | `enable_user_profile: true` | Memory + automatic user profile extraction | oceanbase, seekdb, sqlite |

> 📌 **Version note**: In PowerMem 0.3.0+, user profiles support three storage backends: OceanBase, SeekDB, and SQLite.

### Using Qwen (recommended)

1. Register an account on the [Alibaba Cloud Bailian platform](https://bailian.console.aliyun.com/)
2. Get an API key on the [API Key management](https://bailian.console.aliyun.com/?apiKey=1#/api-key) page
3. Configure it as follows:

```yaml
Memory:
  powermem:
    type: powermem
    enable_user_profile: true
    llm:
      provider: qwen
      config:
        api_key: sk-xxxxxxxxxxxxxxxx
        model: qwen-plus
    embedder:
      provider: openai
      config:
        api_key: sk-xxxxxxxxxxxxxxxx
        model: text-embedding-v4
        openai_base_url: https://dashscope.aliyuncs.com/compatible-mode/v1
    vector_store:
      provider: sqlite
      config: {}
```

### Using a free Zhipu LLM (completely free)

Zhipu offers the free glm-4-flash model. Combined with SQLite, it is completely free to use:

1. Register an account on the [Zhipu AI open platform](https://bigmodel.cn/)
2. Get an API key on the [API Keys](https://bigmodel.cn/usercenter/proj-mgmt/apikeys) page
3. Configure it as follows:

```yaml
Memory:
  powermem:
    type: powermem
    enable_user_profile: true
    llm:
      provider: openai  # Use openai-compatible mode
      config:
        api_key: xxxxxxxxxxxxxxxx.xxxxxxxxxxxxxxxx
        model: glm-4-flash
        openai_base_url: https://open.bigmodel.cn/api/paas/v4/
    embedder:
      provider: openai
      config:
        api_key: xxxxxxxxxxxxxxxx.xxxxxxxxxxxxxxxx
        model: embedding-3
        openai_base_url: https://open.bigmodel.cn/api/paas/v4/
    vector_store:
      provider: sqlite
      config: {}
```

### Using OpenAI

```yaml
Memory:
  powermem:
    type: powermem
    enable_user_profile: true
    llm:
      provider: openai
      config:
        api_key: sk-xxxxxxxxxxxxxxxx
        model: gpt-4o-mini
        openai_base_url: https://api.openai.com/v1
    embedder:
      provider: openai
      config:
        api_key: sk-xxxxxxxxxxxxxxxx
        model: text-embedding-3-small
        openai_base_url: https://api.openai.com/v1
    vector_store:
      provider: sqlite
      config: {}
```

### Using OceanBase (best performance)

OceanBase is the best match for PowerMem and delivers the best performance:

1. Deploy an OceanBase database (open source local deployment or a cloud service)
   - Open source deployment: https://github.com/oceanbase/oceanbase
   - Cloud service: https://www.oceanbase.com/
2. Configure it as follows:

```yaml
Memory:
  powermem:
    type: powermem
    enable_user_profile: true
    llm:
      provider: qwen
      config:
        api_key: sk-xxxxxxxxxxxxxxxx
        model: qwen-plus
    embedder:
      provider: openai
      config:
        api_key: sk-xxxxxxxxxxxxxxxx
        model: text-embedding-v4
        openai_base_url: https://dashscope.aliyuncs.com/compatible-mode/v1
    vector_store:
      provider: oceanbase
      config:
        host: 127.0.0.1
        port: 2881
        user: root@test
        password: your_password
        db_name: powermem
        collection_name: memories  # Default
        embedding_model_dims: 1536  # Embedding vector dimensions, required
```

## Memory isolation between devices

PowerMem automatically uses the device ID (`device_id`) as the `user_id` to isolate memories. This means:

- Each device has its own memory space
- Memories of different devices are completely isolated
- Multiple conversations on the same device can share memory context

## User profiles (UserMemory)

PowerMem provides a `UserMemory` class that automatically extracts user profile information from conversations.

> 📌 **Version note**: In PowerMem 0.3.0+, user profiles support three storage backends: OceanBase, SeekDB, and SQLite.

### Enabling user profiles

Set `enable_user_profile: true` in the configuration:

```yaml
Memory:
  powermem:
    type: powermem
    enable_user_profile: true  # Enable user profiles
    llm:
      provider: qwen
      config:
        api_key: sk-xxxxxxxxxxxxxxxx
        model: qwen-plus
    embedder:
      provider: openai
      config:
        api_key: sk-xxxxxxxxxxxxxxxx
        model: text-embedding-v4
        openai_base_url: https://dashscope.aliyuncs.com/compatible-mode/v1
    vector_store:
      provider: sqlite  # User profiles support: oceanbase, seekdb, sqlite
      config: {}
```

### User profile capabilities

| Capability | Description |
|------|------|
| **Information extraction** | Automatically extracts name, age, occupation, interests, etc. from conversations |
| **Continuous updates** | Keeps refining the user profile as conversations continue |
| **Profile retrieval** | Combines user profiles with memory search to improve relevance |
| **Intelligent forgetting** | Fades out outdated information based on the Ebbinghaus forgetting curve |

### How it works

With user profiles enabled, Xiaozhi automatically returns the following when querying memory:
1. **User profile**: Basic information about the user, interests, etc.
2. **Relevant memories**: Past memories related to the current conversation

> ✅ **Version note**: In PowerMem 0.3.0+, user profiles support three storage backends: OceanBase, SeekDB, and SQLite.

## Comparison with other memory components

| Feature | PowerMem | mem0ai | mem_local_short |
|------|----------|--------|-----------------|
| How it works | Local summarization | Cloud API | Local summarization |
| Storage location | Local/cloud DB | Cloud | Local YAML |
| Cost | Depends on LLM and DB | 1,000 free calls/month | Completely free |
| Intelligent retrieval | ✅ Vector search | ✅ Vector search | ❌ Returns everything |
| User profiles | ✅ UserMemory | ❌ | ❌ |
| Intelligent forgetting | ✅ Forgetting curve | ❌ | ❌ |
| Private deployment | ✅ Supported | ❌ Cloud only | ✅ Supported |
| Database support | OceanBase (recommended)/SeekDB/PostgreSQL/SQLite | - | YAML file |

## FAQ

### 1. API key error

If you see an `API key is required` error, check:
- Whether `llm_api_key` and `embedding_api_key` are entered correctly
- Whether the API key is valid

### 2. Model does not exist

If you see an error that the model does not exist, confirm:
- Whether the `llm_model` and `embedding_model` names are correct
- Whether the corresponding model service is activated

### 3. Connection timeout

If the connection times out, try:
- Checking your network connection
- Configuring `llm_base_url` and `embedding_base_url` if you use a proxy

## Testing

You can test whether PowerMem works in a virtual environment:

```bash
# Activate the virtual environment
source .venv/bin/activate

# Test importing PowerMem
python -c "from powermem import AsyncMemory; print('PowerMem imported successfully')"

# Test importing UserMemory (user profiles)
python -c "from powermem import UserMemory; print('UserMemory imported successfully')"
```

## More resources

- [PowerMem documentation](https://www.powermem.ai/)
- [PowerMem GitHub repository](https://github.com/oceanbase/powermem)
- [PowerMem examples](https://github.com/oceanbase/powermem/tree/main/examples)
- [OceanBase website](https://www.oceanbase.com/)
- [OceanBase GitHub](https://github.com/oceanbase/oceanbase)
- [SeekDB GitHub](https://github.com/oceanbase/seekdb) (AI-native search database)
- [Alibaba Cloud Bailian platform](https://bailian.console.aliyun.com/)
