"""
YouTubeライブチャットデータ取得スクリプト (yt-dlp版)

このスクリプトは、yt-dlpを使用してYouTube動画のチャットデータを高速取得します。
pytchatよりも高速で、アーカイブ動画のチャット全体を一括取得できます。

使い方:
1. video_id を設定
2. python comment_get.py を実行
3. 生成された comments_*.csv を Google Colabにアップロード
"""

from yt_dlp import YoutubeDL
import json
import csv
from datetime import datetime
import os
from tqdm import tqdm

# 動画IDを設定
video_id = "動画ID"
video_url = f"https://www.youtube.com/watch?v={video_id}"

# Google Colabで実行中かチェック
try:
    import google.colab
    IN_COLAB = True
except:
    IN_COLAB = False

# yt_dlpの設定（ライブチャットのみダウンロード）
ydl_opts = {
    'skip_download': True,  # 動画はダウンロードしない
    'writesubtitles': True,
    'subtitleslangs': ['live_chat'],  # ライブチャットを取得
    'outtmpl': 'temp_%(id)s',  # 一時ファイル名
    'quiet': False,  # 進行状況を表示
    'no_warnings': False,
}

# クッキーの設定（エラーが出る場合はコメントアウトされています）
# Windows環境でDPAPIエラーが出る場合はクッキーなしで実行
USE_COOKIES = False  # クッキーを使う場合はTrueに変更

if USE_COOKIES and not IN_COLAB:
    ydl_opts['cookiesfrombrowser'] = ('chrome',)  # Chromeのクッキーを使用
    print("ローカル環境: ブラウザクッキーを使用")
else:
    print("クッキーなしで実行（bot検出される可能性あり）")

print(f"動画ID: {video_id}")
print("チャットデータを取得中（アーカイブから高速取得）...\n")

# チャットデータを取得
with YoutubeDL(ydl_opts) as ydl:
    info = ydl.extract_info(video_url, download=True)

# JSONファイルを読み込んで解析
chat_file = f"temp_{video_id}.live_chat.json"
output_csv = f"comments_{video_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

try:
    comment_count = 0
    print(f"\nチャットファイルを解析中: {chat_file}\n")
    
    # ファイルの行数をカウント（プログレスバー用）
    with open(chat_file, 'r', encoding='utf-8') as f:
        total_lines = sum(1 for _ in f)
    
    print(f"総行数: {total_lines:,}\n")
    
    with open(chat_file, 'r', encoding='utf-8') as f:
        with open(output_csv, 'w', newline='', encoding='utf-8-sig') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['日時', '投稿者', 'コメント', 'elapsed_seconds'])
            
            # プログレスバー付きで処理
            for line in tqdm(f, total=total_lines, desc="コメント解析", unit="行"):
                try:
                    data = json.loads(line)
                    
                    # replayChatItemActionから情報を取得
                    if 'replayChatItemAction' in data:
                        actions = data['replayChatItemAction']['actions']
                        for action in actions:
                            if 'addChatItemAction' in action:
                                item = action['addChatItemAction']['item']
                                
                                # テキストメッセージの場合
                                if 'liveChatTextMessageRenderer' in item:
                                    renderer = item['liveChatTextMessageRenderer']
                                    
                                    # 投稿者名を取得
                                    author = renderer['authorName']['simpleText']
                                    
                                    # コメントテキストを取得
                                    message_parts = renderer['message']['runs']
                                    message = ''.join([part.get('text', part.get('emoji', {}).get('shortcuts', [''])[0]) 
                                                      for part in message_parts])
                                    
                                    # タイムスタンプを取得（マイクロ秒）
                                    timestamp_usec = int(renderer['timestampUsec'])
                                    timestamp = datetime.fromtimestamp(timestamp_usec / 1000000)
                                    
                                    # 動画内での経過時間を取得
                                    video_offset_usec = renderer.get('videoOffsetTimeMsec', 0)
                                    elapsed_seconds = float(video_offset_usec) / 1000 if video_offset_usec else 0
                                    
                                    # CSVに書き込み
                                    writer.writerow([
                                        timestamp.strftime('%Y-%m-%d %H:%M:%S'), 
                                        author, 
                                        message,
                                        elapsed_seconds
                                    ])
                                    
                                    comment_count += 1
                                    
                except json.JSONDecodeError:
                    continue
    
    print(f"\n{'='*60}")
    print(f"✅ 保存完了!")
    print(f"{'='*60}")
    print(f"取得コメント数: {comment_count}件")
    print(f"保存先: {output_csv}")
    print(f"一時ファイル: {chat_file}")
    print(f"{'='*60}")
    
except FileNotFoundError:
    print(f"\n{'='*60}")
    print(f"❌ エラー: チャットファイルが見つかりませんでした")
    print(f"{'='*60}")
    print(f"考えられる原因:")
    print(f"  - この動画にはチャット（コメント）がありません")
    print(f"  - チャットがアーカイブされていません")
    print(f"  - プライベート動画または削除された動画です")
    print(f"{'='*60}")
