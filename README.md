# VTT2LRC Audio Toolkit

一个本地运行的音频小工具，提供 Web UI 来批量处理字幕和音频封面。

## 功能

- 批量将 `.vtt` / `.txt` 转换为 `.lrc`
- 支持拖拽文件或选择本地文件夹批量处理
- 支持为 `.mp3`、`.flac`、`.wav` 批量注入封面
- 支持 JPG / PNG 封面图片
- 本地原位处理音频文件，避免大文件通过浏览器上传

## 注意

WAV 封面通过 ID3v2/APIC 写入。部分播放器可以正常显示，但也可能不解析 WAV 中的该类封面元数据，这是 WAV 格式生态的兼容性限制。

## 使用方法

1. 安装 Python 3.10 或更高版本。
2. 双击运行 `start.bat`。
3. 浏览器会自动打开本地页面。

如果浏览器没有自动打开，请手动访问：

```text
http://127.0.0.1:28765
```

## 手动启动

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app:app --host 127.0.0.1 --port 28765
```

## 项目结构

```text
app.py              FastAPI 后端与核心处理逻辑
static/index.html   Web UI
vtt2lrc.py          原始命令行转换脚本
start.bat           Windows 一键启动脚本
requirements.txt    Python 依赖
```


