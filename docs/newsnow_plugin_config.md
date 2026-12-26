# get_news_from_newsnow Plugin News Source Configuration Guide

## Overview

The `get_news_from_newsnow` plugin supports configuring news sources dynamically through the web management interface, with no code changes required. You can configure different news sources for each agent in the console.

## Configuration methods

### 1. Through the web management interface (recommended)

1. Log in to the console
2. Open the "Role Configuration" page
3. Choose the agent to configure
4. Click the "Edit Functions" button
5. In the parameter configuration area on the right, find the "newsnow news aggregation" (`newsnow新闻聚合`) plugin
6. In the news source configuration field (`新闻源配置`), enter the Chinese names separated by semicolons

### 2. Through the configuration file

Configure it in `config.yaml`:

```yaml
plugins:
  get_news_from_newsnow:
    url: "https://newsnow.busiyi.world/api/s?id="
    news_sources: "澎湃新闻;百度热搜;财联社;微博;抖音"
```

## News source format

News sources are given as Chinese names separated by semicolons. The plugin matches on the Chinese name, so enter it exactly as shown. The format is:

```
Chinese name 1;Chinese name 2;Chinese name 3
```

### Example

```
澎湃新闻;百度热搜;财联社;微博;抖音;知乎;36氪
```

## Supported news sources

The plugin supports the following news sources. Enter the Chinese name shown in code formatting:

- `澎湃新闻` (The Paper)
- `百度热搜` (Baidu Hot Search)
- `财联社` (Cailian Press)
- `微博` (Weibo)
- `抖音` (Douyin)
- `知乎` (Zhihu)
- `36氪` (36Kr)
- `华尔街见闻` (Wallstreetcn)
- `IT之家` (ITHome)
- `今日头条` (Toutiao)
- `虎扑` (Hupu)
- `哔哩哔哩` (Bilibili)
- `快手` (Kuaishou)
- `雪球` (Xueqiu)
- `格隆汇` (Gelonghui)
- `法布财经` (FastBull)
- `金十数据` (Jin10 Data)
- `牛客` (Nowcoder)
- `少数派` (SSPAI)
- `稀土掘金` (Juejin)
- `凤凰网` (iFeng)
- `虫部落` (Chongbuluo)
- `联合早报` (Lianhe Zaobao)
- `酷安` (Coolapk)
- `远景论坛` (PCBeta Forum)
- `参考消息` (Reference News)
- `卫星通讯社` (Sputnik)
- `百度贴吧` (Baidu Tieba)
- `靠谱新闻` (Kaopu News)
- And more...

## Default configuration

If no news sources are configured, the plugin uses these defaults (The Paper, Baidu Hot Search, Cailian Press):

```
澎湃新闻;百度热搜;财联社
```

## Usage

1. **Configure news sources**: Set the Chinese names of the news sources in the web interface or configuration file, separated by semicolons
2. **Call the plugin**: The user can say "read the news" or "get the news"
3. **Specify a news source**: The user can say "read the news from The Paper" or "get the Baidu Hot Search"
4. **Get details**: The user can say "tell me more about this story"

## How it works

1. The plugin accepts a Chinese name as a parameter (such as `澎湃新闻`)
2. Based on the configured news source list, it converts the Chinese name to the corresponding English ID (such as `thepaper`)
3. It calls the API with the English ID to fetch the news data
4. It returns the news content to the user

## Notes

1. The configured Chinese names must exactly match the names defined in CHANNEL_MAP
2. After changing the configuration, restart the service or reload the configuration
3. If the configured news sources are invalid, the plugin automatically uses the default ones
4. Separate multiple news sources with an English semicolon (`;`), not a Chinese one (`；`)
