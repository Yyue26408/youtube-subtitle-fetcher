import yt_dlp
import json
import os
from datetime import datetime, timedelta

# ===== 配置区 =====
KEYWORD = "ai podcast"
DOWNLOAD_PATH = "./subtitles/"
LOG_FILE = "downloaded_ids.json"
SUBTITLE_LANGS = ['en', 'zh-Hans']  # 英文 + 自动翻译的中文
DAYS_BACK = 2  # 只下载最近 2 天发布的视频
MAX_VIDEOS = 5  # 每天最多下 5 个视频的字幕
# ==================

os.makedirs(DOWNLOAD_PATH, exist_ok=True)

def load_downloaded_ids():
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'r') as f:
            return set(json.load(f))
    return set()

def save_downloaded_id(video_id):
    ids = load_downloaded_ids()
    ids.add(video_id)
    with open(LOG_FILE, 'w') as f:
        json.dump(list(ids), f)

class MyLogger:
    def debug(self, msg): pass
    def warning(self, msg): pass
    def error(self, msg): print(f"❌ 错误: {msg}")

def filter_by_date_and_id(info_dict, downloaded_ids):
    if info_dict.get('_type') == 'playlist':
        return None
        
    video_id = info_dict.get('id')
    upload_date = info_dict.get('upload_date')
    title = info_dict.get('title', 'Unknown')
    
    if video_id in downloaded_ids:
        print(f"⏭️ 跳过已处理: {title}")
        return "已存在于本地缓存"
        
    if upload_date:
        vid_date = datetime.strptime(upload_date, '%Y%m%d')
        if datetime.now() - vid_date > timedelta(days=DAYS_BACK):
            print(f"📅 跳过过期视频 (>2天): {title}")
            return "视频发布日期超过2天"
    
    print(f"✅ 符合条件，准备下载字幕: {title}")
    return None

def download_subtitles():
    downloaded_ids = load_downloaded_ids()
    print(f"📚 已缓存视频ID数量: {len(downloaded_ids)}")
    
    def match_filter(info_dict):
        return filter_by_date_and_id(info_dict, downloaded_ids)
    
    ydl_opts = {
        # 核心：不下载视频，只下载字幕
        'skip_download': True,
        'writesubtitles': True,
        'writeautomaticsub': True,      # 如果没有人工字幕，下载自动生成的字幕
        'subtitleslangs': SUBTITLE_LANGS,
        'subtitlesformat': 'vtt',        # 字幕格式，vtt 兼容性好
        
        # 输出路径
        'outtmpl': f'{DOWNLOAD_PATH}%(title)s.%(ext)s',
        
        # 日志和过滤
        'logger': MyLogger(),
        'match_filter': match_filter,
        'ignoreerrors': True,
        'extract_flat': False,
        
        # 温和的请求间隔
        'sleep_interval': 2,
        'max_sleep_interval': 5,
    }
    
    search_query = f"ytsearch{MAX_VIDEOS * 2}:{KEYWORD}"  # 多搜一些，过滤后取前 MAX_VIDEOS
    
    print(f"🔍 搜索关键词: {KEYWORD}")
    print(f"📋 获取视频并按日期过滤...")
    
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            info = ydl.extract_info(search_query, download=False)
            if not info or 'entries' not in info:
                print("❌ 未搜索到任何视频")
                return
                
            videos = info['entries']
            videos = [v for v in videos if v and v.get('upload_date')]
            videos.sort(key=lambda x: x.get('upload_date', ''), reverse=True)
            
            print(f"📹 搜索到 {len(videos)} 个视频，开始处理...")
            
            processed = 0
            for video in videos:
                if processed >= MAX_VIDEOS:
                    break
                    
                video_id = video.get('id')
                if video_id in downloaded_ids:
                    continue
                    
                try:
                    url = video.get('webpage_url')
                    print(f"\n🎬 处理: {video.get('title', 'Unknown')}")
                    ydl.download([url])
                    save_downloaded_id(video_id)
                    processed += 1
                    print(f"✅ 字幕保存成功")
                except Exception as e:
                    print(f"⚠️ 处理失败: {e}")
                    
        except Exception as e:
            print(f"❌ 执行异常: {e}")
    
    print(f"\n📊 本次共处理 {processed} 个新视频的字幕")

if __name__ == "__main__":
    download_subtitles()