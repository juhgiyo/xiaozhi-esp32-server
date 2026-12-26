# Voice Box Theme Customization

## Overview

This directory contains static files built from the [xiaozhi-assets-generator](https://github.com/xinnan-tech/xiaozhi-assets-generator) project, used to customize and generate voice box themes online. You can use this tool to configure wake words, fonts, emoji, chat backgrounds, and more, and export them as an `assets.bin` file.

## Directory structure

```
generator/
├── assets/              # Generated build assets
│   ├── ft_render-ByO_jG18.js
│   ├── index-CYcyz9xb.js
│   └── index-NXxBVrod.css
├── static/              # Static assets
│   ├── charsets/        # Character set files
│   │   ├── deepseek.txt
│   │   ├── gb2312.txt
│   │   ├── latin1.txt
│   │   └── qwen18409.txt
│   ├── fonts/           # Font assets
│   │   ├── font_noto_qwen_14_1.bin
│   │   ├── font_noto_qwen_16_4.bin
│   │   ├── font_noto_qwen_20_4.bin
│   │   ├── font_noto_qwen_30_4.bin
│   │   ├── font_puhui_deepseek_14_1.bin
│   │   ├── font_puhui_deepseek_16_4.bin
│   │   ├── font_puhui_deepseek_20_4.bin
│   │   ├── font_puhui_deepseek_30_4.bin
│   │   ├── noto_qwen.ttf
│   │   └── puhui_deepseek.ttf
│   ├── multinet_model/  # Custom wake word models
│   │   ├── fst/
│   │   ├── mn6_cn/
│   │   ├── mn6_en/
│   │   ├── mn7_cn/
│   │   └── mn7_en/
│   ├── twemoji32/       # 32x32 emoji images
│   ├── twemoji64/       # 64x64 emoji images
│   ├── wakenet_model/   # Preset wake word models
│   └── README.md        # Notes on the static assets
├── index.html           # Main page
└── README.md            # Project documentation
```

## Main features

### 1. Chip and screen configuration
- Supports multiple chip models: ESP32-S3, ESP32-C3, ESP32-P4, ESP32-C6
- Flexible screen resolution settings
- Supports the RGB565 color format

### 2. Wake word configuration
- **Preset wake words**: WakeNet models supported by each chip
- **Custom wake words**: Supports Chinese and English command words, with configurable threshold and timeout

### 3. Font configuration
- Several preset fonts, including Alibaba PuHuiTi and Noto Qwen
- Supports uploading custom TTF/WOFF font files
- Configurable font size and color depth (bpp)

### 4. Emoji collections
- Preset collections of 21 basic emoji (in 32x32 and 64x64 sizes)
- Supports uploading custom emoji

### 5. Chat background
- Supports switching between light and dark mode
- Configurable solid color or image background
- Automatically adapts to the screen resolution

## How to use it

1. Serve the `index.html` file from a web server
2. Choose the chip model and screen configuration
3. Configure the theme elements on the different tabs
4. Click the generate button to view the asset list
5. Confirm, then generate and download the `assets.bin` file

## Technical notes

- Built static assets are in the `assets/` directory
- Original models and asset files are in the `static/` directory
- Works offline with no extra dependencies

## Notes

- This tool is designed for offline use, and all assets are included in the directory
- The generated `assets.bin` file must be used with voice box hardware
- Mind the file format and size limits for custom assets to ensure compatibility
