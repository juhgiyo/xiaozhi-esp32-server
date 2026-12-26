# Web Search Plugin Guide

## Introduction

The `web_search` plugin searches the web in real time during a conversation and returns the results. It supports five search sources: Metaso, Tavily, Serply, Outcrawl, and SpecStream. Choose the one that suits you.

## Supported search sources

We currently support `Metaso`, `Tavily`, `Serply`, `Outcrawl`, and `SpecStream`.
- Tavily: 1,000 free searches per month.
- Metaso: Good-quality data sources from mainland China.
- Serply: Returns Google search results. 2,500 free searches on registration, then paid.
- Outcrawl: A web search API for AI agents, with 1,000 free credits per month.
- SpecStream: $10 credit on registration. Each result includes a source link and summary, plus the publication date when available. $5 per 1,000 searches (up to 10 results each).

## Getting an API key

### Option 1: Metaso

- Go to the [Metaso search API](https://metaso.cn/search-api/api-keys), register, and log in
- On the API key management page, click "Create new key" (`创建新的Key`)
- Copy the generated API key (prefixed with `mk-`), which you need for the configuration

### Option 2: Tavily

- Go to the [Tavily console](https://app.tavily.com/home), register, and log in
- Create an API key in the console
- Copy the generated API key (prefixed with `tvly-`), which you need for the configuration

### Option 3: Serply

- Go to [Serply](https://serply.io), register, and log in
- Create an API key in the console
- Copy the generated API key, which you need for the configuration
- For API details, see the [Serply documentation](https://serply.io/docs)

### Option 4: Outcrawl

- Go to [Outcrawl](https://outcrawl.ai), register, and log in
- Create an API key in the console
- Copy the generated API key, which you need for the configuration
- For API details, see the [Outcrawl documentation](https://outcrawl.ai/docs/search/overview)

### Option 5: SpecStream

- Go to [SpecStream](https://specstream.ai/signup?src=xiaozhi-esp32-server), register, and log in
- Create an API key on the Agents & API page of your workspace
- Copy the generated API key, which you need for the configuration
- For API details, see the [SpecStream documentation](https://specstream.ai/search-api)

## Configuration

### Method 1: Console deployment (recommended)

- Log in to the console
- Open the "Config Role" page of the agent you want to configure
- Click the "Edit Functions" button and find the "Web search" (`联网搜索`) plugin in the parameter configuration area on the right
- Select "Web search"
- Enter the search source (`metaso`, `tavily`, `serply`, `outcrawl`, or `specstream`) and the corresponding API key
- Save the configuration, then save the agent configuration

### Method 2: Single-module xiaozhi-server deployment

Configure it in `data/.config.yaml`:

- Enter the search source in `provider`. Options are `metaso`, `tavily`, `serply`, `outcrawl`, and `specstream`
- Enter your API key in `api_key`

```yaml
plugins:
  web_search:
    provider: "metaso"
    api_key: "your-api-key"
```

To customize the number of results and the tool description, also configure `max_results` and `description`:

```yaml
plugins:
  web_search:
    provider: "metaso"
    description: "Web search tool. Use this tool when the user explicitly needs to search the web for something."
    max_results: 5
    api_key: "your-api-key"
```

Also make sure `web_search` is enabled in the `functions` list:

```yaml
plugins:
  functions:
    - web_search
```

Restart the service for the configuration to take effect.
