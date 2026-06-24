import os
import io
import zipfile
import threading
from datetime import timedelta
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import tkinter as tk
from tkinter import filedialog
from mutagen.flac import Picture, FLAC
from mutagen.mp3 import MP3
from mutagen.id3 import ID3, APIC
from mutagen.wave import WAVE

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEXT_EXTENSIONS = ('.vtt', '.txt')
AUDIO_EXTENSIONS = ('.mp3', '.flac', '.wav')
IMAGE_EXTENSIONS = ('.jpg', '.jpeg', '.png')

app = FastAPI()

# Mount static files
os.makedirs(STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

###########################################
# Core VTT -> LRC conversion logic
###########################################
def parse_vtt_time(time_str):
    hours, minutes, seconds = time_str.split(':')
    seconds, milliseconds = seconds.split('.')
    return timedelta(hours=int(hours), minutes=int(minutes), seconds=int(seconds), milliseconds=int(milliseconds))

def format_time(td):
    total_seconds = td.total_seconds()
    minutes, seconds = divmod(total_seconds, 60)
    milliseconds = int((seconds - int(seconds)) * 100)
    seconds = int(seconds)
    return f'{int(minutes):02}:{seconds:02}.{milliseconds:02}'

def vtt_to_lrc(vtt_content):
    lrc_lines = []
    normalized_content = vtt_content.replace('\r\n', '\n').replace('\r', '\n')
    entries = normalized_content.strip().split('\n\n')
    
    for entry in entries:
        lines = entry.split('\n')
        if len(lines) >= 3:
            timestamp_line = lines[1]
            text_lines = lines[2:]
            try:
                start, _ = timestamp_line.strip().split(' --> ')
                start_time = parse_vtt_time(start)
                formatted_start = format_time(start_time)
                text = ' '.join(text_lines).strip()
                lrc_lines.append(f'[{formatted_start}] {text}')
            except Exception:
                pass
    return '\n'.join(lrc_lines)

def process_file_content(content: bytes) -> str:
    # Decode as UTF-8
    try:
        text_content = content.decode('utf-8')
    except UnicodeDecodeError:
        text_content = content.decode('gbk', errors='ignore')
    return vtt_to_lrc(text_content)

def has_extension(filename, extensions):
    return filename.lower().endswith(extensions)

###########################################
# Tkinter folder picker (Run in thread to not block)
###########################################
def _open_folder_picker(result_container):
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    folder_path = filedialog.askdirectory(title="选择文件夹（支持包含.vtt, .txt首选音频的根目录）")
    if folder_path:
        # Convert path separators
        folder_path = os.path.normpath(folder_path).replace("\\", "/")
    root.destroy()
    result_container.append(folder_path)

@app.get("/api/pick_folder")
def pick_folder():
    result = []
    t = threading.Thread(target=_open_folder_picker, args=(result,))
    t.start()
    t.join()
    if result and result[0]:
        return {"folder": result[0]}
    return {"folder": None}

###########################################
# VTT 2 LRC API 
###########################################
@app.post("/api/convert_upload")
async def convert_upload_files(
    trim_ext: str = Form("true"),
    files: list[UploadFile] = File(...)
):
    is_trim = trim_ext.lower() == 'true'
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for file in files:
            if has_extension(file.filename, TEXT_EXTENSIONS):
                content = await file.read()
                lrc_str = process_file_content(content)
                base_name = os.path.splitext(file.filename)[0]
                if is_trim and '.' in base_name:
                    base_name = base_name.rsplit('.', 1)[0]
                zf.writestr(f"{base_name}.lrc", lrc_str.encode('utf-8'))
    
    zip_buffer.seek(0)
    return StreamingResponse(
        zip_buffer, 
        media_type="application/x-zip-compressed",
        headers={"Content-Disposition": "attachment; filename=Converted_LRC.zip"}
    )

class DirectoryRequest(BaseModel):
    path: str
    trim_ext: bool = True

@app.post("/api/scan_vtt")
def scan_vtt(req: DirectoryRequest):
    directory = req.path
    if not os.path.isdir(directory):
        raise HTTPException(status_code=400, detail="本地路径不存在或不是文件夹")
    files_found = []
    for root, dirs, files in os.walk(directory):
        for filename in files:
            if has_extension(filename, TEXT_EXTENSIONS):
                files_found.append(os.path.relpath(os.path.join(root, filename), directory))
    return {"total": len(files_found), "samples": files_found[:10]}

@app.post("/api/scan_audio")
def scan_audio(req: DirectoryRequest):
    directory = req.path
    if not os.path.isdir(directory):
        raise HTTPException(status_code=400, detail="本地路径不存在或不是文件夹")
    files_found = []
    for root, dirs, files in os.walk(directory):
        for filename in files:
            if has_extension(filename, AUDIO_EXTENSIONS):
                files_found.append(os.path.relpath(os.path.join(root, filename), directory))
    return {"total": len(files_found), "samples": files_found[:10]}

@app.post("/api/convert_local")
def convert_local_files(req: DirectoryRequest):
    directory = req.path
    if not os.path.isdir(directory):
        raise HTTPException(status_code=400, detail="本地路径不存在或不是文件夹")
    
    converted_count = 0
    for root, dirs, files in os.walk(directory):
        for filename in files:
            if has_extension(filename, TEXT_EXTENSIONS):
                base_name = os.path.splitext(filename)[0]
                if req.trim_ext and '.' in base_name:
                    base_name = base_name.rsplit('.', 1)[0]
                
                vtt_file = os.path.join(root, filename)
                lrc_file = os.path.join(root, f'{base_name}.lrc')
                try:
                    with open(vtt_file, 'rb') as f:
                        content = f.read()
                    lrc_content = process_file_content(content)
                    if lrc_content.strip():
                        with open(lrc_file, 'w', encoding='utf-8') as f:
                            f.write(lrc_content)
                        converted_count += 1
                except Exception as e:
                    print(f"Error converting {filename}: {e}")
                    
    return {"message": f"成功转换了 {converted_count} 个文件！位于 {directory}"}

###########################################
# Cover Injection API
###########################################
def get_image_mime_type(image_path):
    return 'image/png' if image_path.lower().endswith('.png') else 'image/jpeg'

def embed_cover_to_audio(audio_path, image_path):
    ext = audio_path.lower()
    try:
        mime_type = get_image_mime_type(image_path)
        with open(image_path, 'rb') as f:
            img_data = f.read()

        if ext.endswith('.mp3'):
            audio = MP3(audio_path, ID3=ID3)
            # Add ID3 tag if not exist
            try:
                audio.add_tags()
            except Exception:
                pass
            # Remove existing covers to replace
            if audio.tags:
                audio.tags.delall('APIC')
                
            audio.tags.add(
                APIC(
                    encoding=3, # utf-8
                    mime=mime_type, 
                    type=3, # 3 is for FRONT_COVER
                    desc=u'Cover',
                    data=img_data
                )
            )
            audio.save()
            return True
        elif ext.endswith('.flac'):
            audio = FLAC(audio_path)
            image = Picture()
            image.type = 3
            image.mime = mime_type
            image.desc = 'Cover'
            image.data = img_data
            audio.clear_pictures()
            audio.add_picture(image)
            audio.save()
            return True
        elif ext.endswith('.wav'):
            audio = WAVE(audio_path)
            if audio.tags is None:
                audio.add_tags()
            audio.tags.delall('APIC')
            audio.tags.add(
                APIC(
                    encoding=3,
                    mime=mime_type,
                    type=3,
                    desc=u'Cover',
                    data=img_data
                )
            )
            audio.save()
            verified = WAVE(audio_path)
            return bool(verified.tags and verified.tags.getall('APIC'))
    except Exception as e:
        print(f"Error embedding cover to {audio_path}: {e}")
    return False

@app.post("/api/embed_cover_local")
def embed_cover_local(req: DirectoryRequest):
    directory = req.path
    if not os.path.isdir(directory):
        raise HTTPException(status_code=400, detail="本地路径不存在或不是文件夹")
        
    # Ask for image using Tkinter
    result = []
    def _open_image_picker():
        root = tk.Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        file_path = filedialog.askopenfilename(
            title="选择要内嵌的封面图片 (PNG/JPG)",
            filetypes=[("Image files", "*.jpg *.jpeg *.png")]
        )
        if file_path:
            result.append(os.path.normpath(file_path).replace("\\", "/"))
        root.destroy()
        
    t = threading.Thread(target=_open_image_picker)
    t.start()
    t.join()
    
    if not result:
        return JSONResponse(status_code=400, content={"detail": "取消了选择封面图片"})
        
    image_path = result[0]
    if not has_extension(image_path, IMAGE_EXTENSIONS):
        return JSONResponse(status_code=400, content={"detail": "封面图片仅支持 JPG、JPEG 或 PNG"})
    
    embedded_count = 0
    failed_count = 0
    for root_dir, dirs, files in os.walk(directory):
        for filename in files:
            if has_extension(filename, AUDIO_EXTENSIONS):
                audio_file = os.path.join(root_dir, filename)
                if embed_cover_to_audio(audio_file, image_path):
                    embedded_count += 1
                else:
                    failed_count += 1
                    
    message = f"成功为 {embedded_count} 个音频文件嵌入了封面！本地路径：{directory}"
    if failed_count:
        message += f"；另有 {failed_count} 个文件处理失败或不支持写入。"
    return {"message": message, "success": embedded_count, "failed": failed_count}

@app.get("/")
def home():
    with open(os.path.join(STATIC_DIR, "index.html"), "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())
