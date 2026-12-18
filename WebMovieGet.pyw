import os
import sys

# Windows環境での絵文字・特殊文字タイトルによる文字コードエラー（UnicodeEncodeError）を予防
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
if hasattr(sys.stderr, 'reconfigure'):
    try:
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

import threading
import queue
import winreg
import json
import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from tv_compat import (
    analyze_tv_compatibility,
    convert_mp4_for_tv,
    find_ffmpeg_tools,
    probe_mp4,
    sanitize_filename_for_tv,
    unique_output_path,
)

# yt_dlpの自動インストール処理（別のPCでインストールされていない場合用）
try:
    import yt_dlp
except ImportError:
    import subprocess
    # Tkinterメッセージボックスでユーザーに通知
    try:
        root = tk.Tk()
        root.withdraw()
        messagebox.showinfo("初期設定", "初回起動の準備を行います。\n動画保存に必要な部品（yt-dlp）を自動でインストールします。\nこの処理は初回のみです。数秒ほどお待ちください。")
        root.destroy()
    except Exception:
        pass
    
    try:
        # pipを使ってインストール
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-U", "yt-dlp"])
        import yt_dlp
    except Exception as e:
        try:
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("エラー", f"自動インストールに失敗しました。\nインターネット接続を確認の上、再度お試しいただくか、\n「簡単初期設定.bat」を先に実行してください。\n\n詳細: {e}")
            root.destroy()
        except Exception:
            pass
        sys.exit(1)

# 多言語辞書 (i18n: 日英対応)
I18N = {
    "ja": {
        "app_title": "かんたん 動画保存 (WebMovieGet)",
        "header_title": "📥 かんたん 動画保存",
        "header_desc": "WEB動画のURL（アドレス）を貼り付けて「動画の保存を開始する」を押すだけで保存できます。",
        "step1_title": "手順 1： 保存したい動画のアドレス（URL）を貼り付ける",
        "step1_sub": "※ 複数の動画を一度に保存したい場合は、1行に1つずつ貼り付けてください。",
        "step2_title": "手順 2： 動画を保存する場所（フォルダ）を確認する",
        "step3_title": "手順 3： 保存する形式を選ぶ（動画 または 音声のみ）",
        "format_video": "🎬 動画で保存（MP4 - 映像と音声）",
        "format_audio": "🎵 音声のみ保存（MP3 - 音楽・ラジオ・BGM）",
        "btn_change_dir": "📂 場所を変える",
        "btn_download": "🚀 動画の保存を開始する（ダウンロード）",
        "btn_downloading": "保存を実行しています...",
        "progress_title": "保存の状況",
        "status_idle": "待機中：上の入力欄にURLを入れてボタンを押してください。",
        "history_title": "📋 保存した履歴 (過去20件)",
        "btn_clear_history": "🧹 履歴をすべて消す",
        "btn_open_dir": "📂 保存したフォルダを開く",
        "btn_clear_input": "🧹 入力を消す",
        "lang_btn_text": "🌐 English",
        "context_paste": "📋 貼り付け",
        "context_cut": "✂️ 切り取り",
        "context_copy": "📄 コピー",
        "context_select_all": "☑️ すべて選択",
        "context_clear": "🧹 クリア",
        "history_empty": "保存した履歴はありません。",
        "history_status_ok": "🟢 正常",
        "history_status_fail": "🔴 失敗",
        "btn_play": "▶ 再生する",
        "dialog_history_clear_title": "履歴のクリア",
        "dialog_history_clear_msg": "ダウンロード履歴をすべて消去しますか？\n（動画ファイル自体は削除されません）",
        "dialog_play_err_title": "エラー",
        "dialog_play_no_path": "保存先のファイルパスが記録されていません。",
        "dialog_play_failed": "動画の再生に失敗しました。\n詳細: {err}",
        "dialog_file_not_found_title": "ファイルが見つかりません",
        "dialog_file_not_found_msg": "動画ファイルが見つかりません。\nファイルが移動されたか、削除された可能性があります。\n保存先フォルダをご確認ください。",
        "dialog_select_dir_title": "保存するフォルダを選択してください",
        "log_dir_changed": "保存先を {path} に変更し、固定しました。",
        "dialog_dir_not_found": "保存先フォルダが見つかりません。",
        "dialog_warning_title": "警告",
        "dialog_downloading_cannot_clear": "保存処理中は入力をクリアできません。",
        "log_ready": "[準備完了] 保存を開始できます",
        "dialog_input_err_title": "入力エラー",
        "dialog_no_urls": "動画のURLが入力されていません。\n手順1の枠内にURLを貼り付けてください。",
        "log_start_all": "=== 保存処理を開始します ===",
        "log_fetching_info": "[{curr}/{total}] 動画の情報を取得しています...",
        "title_unknown": "不明なタイトル",
        "title_fetch_failed": "動画タイトルを取得できませんでした",
        "log_title": "タイトル: {title}",
        "status_downloading_url": "[{curr}/{total}] 保存中... (アドレス: {url}...)",
        "log_start_item": "\n--- {curr}本目の保存処理を開始 ---",
        "status_downloading_title": "[{curr}/{total}] 保存中: {title}",
        "status_progress": "[{curr}/{total}] 保存中: {percent:.1f}% (速度: {speed} | 残り時間: {eta})",
        "status_merging": "[{curr}/{total}] 画質と音声を綺麗に結合しています... しばらくお待ちください",
        "log_merging": "動画と音声を綺麗に結合しています...",
        "status_converting_audio": "[{curr}/{total}] 音声を高音質MP3に変換中... しばらくお待ちください",
        "log_converting_audio": "音声データを高音質MP3に変換しています...",
        "status_tv_converting": "[{curr}/{total}] テレビ再生向け(H.264)に変換しています... しばらくお待ちください",
        "log_tv_converting": "テレビ再生互換形式（H.264 / faststart）へ最適化しています...",
        "log_success_item": "【保存完了】「{title}」を保存しました！",
        "log_error_item": "【保存失敗】エラー内容: {err}",
        "status_finished_result": "処理終了： {total}件中 {success}件の保存に成功しました！",
        "log_open_dir_hint": "下の「保存したフォルダを開く」ボタンを押すと保存したファイルを確認できます。",
        "dialog_finish_success_title": "完了",
        "dialog_finish_success_msg": "ファイルの保存が完了しました！\n（成功 {success}件 / 全体 {total}件）",
        "dialog_finish_fail_title": "失敗",
        "dialog_finish_fail_msg": "保存に失敗しました。詳細ログを確認してください。",
        "log_cookie_file": "cookies.txt を自動検出して使用します。",
        "log_cookie_browser": "認証制限を回避するため、ブラウザ（{browser}）のCookieを自動読み込みします...",
        "err_bot": "YouTubeによるロボット確認（認証制限）が発生しました。ブラウザを一度閉じてやり直すか、アプリフォルダに cookies.txt を配置してください。",
        "err_network": "インターネットに接続されていないか、アドレスが間違っています。",
        "err_disconnect": "通信が切断されました。もう一度お試しください。"
    },
    "en": {
        "app_title": "WebMovieGet - Video & Audio Downloader",
        "header_title": "📥 WebMovieGet",
        "header_desc": "Paste web video URLs and click 'Start Download' to easily save videos or MP3 audio to your PC.",
        "step1_title": "Step 1: Paste video URLs to download",
        "step1_sub": "* Paste one URL per line to download multiple videos sequentially.",
        "step2_title": "Step 2: Confirm save location (folder)",
        "step3_title": "Step 3: Choose download format (Video or Audio only)",
        "format_video": "🎬 Video (MP4 - Video & Audio)",
        "format_audio": "🎵 Audio only (MP3 - Music / Podcast / Radio)",
        "btn_change_dir": "📂 Browse Folder",
        "btn_download": "🚀 Start Download",
        "btn_downloading": "Downloading... Please wait",
        "progress_title": "Download Progress",
        "status_idle": "Idle: Paste video URLs above and click Start Download.",
        "history_title": "📋 Download History (Recent 20)",
        "btn_clear_history": "🧹 Clear History",
        "btn_open_dir": "📂 Open Save Folder",
        "btn_clear_input": "🧹 Clear Input",
        "lang_btn_text": "🌐 日本語",
        "context_paste": "📋 Paste",
        "context_cut": "✂️ Cut",
        "context_copy": "📄 Copy",
        "context_select_all": "☑️ Select All",
        "context_clear": "🧹 Clear",
        "history_empty": "No download history yet.",
        "history_status_ok": "🟢 Success",
        "history_status_fail": "🔴 Failed",
        "btn_play": "▶ Play",
        "dialog_history_clear_title": "Clear History",
        "dialog_history_clear_msg": "Are you sure you want to clear the download history?\n(Downloaded files will not be deleted)",
        "dialog_play_err_title": "Error",
        "dialog_play_no_path": "No file path recorded for this item.",
        "dialog_play_failed": "Failed to play file.\nDetails: {err}",
        "dialog_file_not_found_title": "File Not Found",
        "dialog_file_not_found_msg": "File not found.\nThe file may have been moved or deleted.\nPlease check your save folder.",
        "dialog_select_dir_title": "Select a folder to save files",
        "log_dir_changed": "Save location changed to: {path}",
        "dialog_dir_not_found": "Save folder not found.",
        "dialog_warning_title": "Warning",
        "dialog_downloading_cannot_clear": "Cannot clear input while download is in progress.",
        "log_ready": "[Ready] Waiting for download",
        "dialog_input_err_title": "Input Error",
        "dialog_no_urls": "No video URLs provided.\nPlease paste video URLs into Step 1.",
        "log_start_all": "=== Starting download process ===",
        "log_fetching_info": "[{curr}/{total}] Fetching media information...",
        "title_unknown": "Unknown Title",
        "title_fetch_failed": "Could not retrieve media title",
        "log_title": "Title: {title}",
        "status_downloading_url": "[{curr}/{total}] Downloading... (URL: {url}...)",
        "log_start_item": "\n--- Starting download {curr}/{total} ---",
        "status_downloading_title": "[{curr}/{total}] Downloading: {title}",
        "status_progress": "[{curr}/{total}] Downloading: {percent:.1f}% (Speed: {speed} | ETA: {eta})",
        "status_merging": "[{curr}/{total}] Merging video and audio streams... Please wait",
        "log_merging": "Muxing high-definition video and audio streams...",
        "status_converting_audio": "[{curr}/{total}] Converting audio to high-quality MP3... Please wait",
        "log_converting_audio": "Converting audio stream to high-quality MP3...",
        "status_tv_converting": "[{curr}/{total}] Optimizing for TV playback (H.264)... Please wait",
        "log_tv_converting": "Optimizing video for TV compatibility (H.264 / faststart)...",
        "log_success_item": "[Completed] Successfully saved: {title}",
        "log_error_item": "[Failed] Error details: {err}",
        "status_finished_result": "Finished: Successfully saved {success} of {total} files!",
        "log_open_dir_hint": "Click 'Open Save Folder' below to view your downloaded files.",
        "dialog_finish_success_title": "Complete",
        "dialog_finish_success_msg": "Download complete!\n(Success: {success} / Total: {total})",
        "dialog_finish_fail_title": "Failed",
        "dialog_finish_fail_msg": "Download failed. Please check the log details.",
        "log_cookie_file": "Auto-detected and using cookies.txt.",
        "log_cookie_browser": "Trying browser cookies ({browser}) automatically...",
        "err_bot": "YouTube bot verification triggered. Please close your browser and try again, or place cookies.txt in the app folder.",
        "err_network": "Network connection error or invalid address.",
        "err_disconnect": "Connection disconnected. Please try again."
    }
}

class WebMovieDownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.geometry("1020x800")
        self.root.configure(bg="#F1F5F9")  # Soft gray-blue background
        
        # Config file path
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__))
        except NameError:
            base_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
        self.base_dir = base_dir
        self.config_file = os.path.join(self.base_dir, "config.json")
        self.cookies_file = os.path.join(self.base_dir, "cookies.txt")
        
        # Load settings from config.json (save_dir, lang, and format)
        self.save_dir, self.current_lang, self.download_format = self.load_config()
        self.format_var = tk.StringVar(value=self.download_format)
        self.root.title(self.t("app_title"))
        
        # Thread communication queue
        self.queue = queue.Queue()
        
        # App state
        self.is_downloading = False
        self.download_thread = None
        self.urls_to_download = []
        self.current_download_idx = 0
        
        # Load download history
        self.history_data = self.load_history()
        
        # Set up GUI components
        self.create_widgets()
        
        # Apply current language text across widgets
        self.apply_language()
        
        # Draw history items in UI
        self.update_history_ui()
        
        # Start queue polling
        self.poll_queue()

    def t(self, key, **kwargs):
        """Translate key based on current_lang."""
        dict_data = I18N.get(self.current_lang, I18N["ja"])
        text = dict_data.get(key, I18N["ja"].get(key, key))
        if kwargs:
            try:
                text = text.format(**kwargs)
            except Exception:
                pass
        return text

    def toggle_language(self):
        """Toggle between Japanese and English."""
        self.current_lang = "en" if self.current_lang == "ja" else "ja"
        self.save_config()
        self.apply_language()

    def update_context_menu(self):
        """Update context menu items with current language."""
        if not hasattr(self, 'url_context_menu'):
            return
        self.url_context_menu.delete(0, "end")
        self.url_context_menu.add_command(label=self.t("context_paste"), command=self.paste_from_clipboard)
        self.url_context_menu.add_command(label=self.t("context_cut"), command=lambda: self.url_text.event_generate("<<Cut>>"))
        self.url_context_menu.add_command(label=self.t("context_copy"), command=lambda: self.url_text.event_generate("<<Copy>>"))
        self.url_context_menu.add_separator()
        self.url_context_menu.add_command(label=self.t("context_select_all"), command=self.select_all_url_text)
        self.url_context_menu.add_command(label=self.t("context_clear"), command=lambda: self.url_text.delete("1.0", "end"))

    def apply_language(self):
        """Update all UI texts based on current_lang."""
        if not hasattr(self, 'header_label'):
            return
        self.root.title(self.t("app_title"))
        self.header_label.config(text=self.t("header_title"))
        self.desc_label.config(text=self.t("header_desc"))
        self.lang_btn.config(text=self.t("lang_btn_text"))
        self.step1_title.config(text=self.t("step1_title"))
        self.step1_sub.config(text=self.t("step1_sub"))
        self.step2_title.config(text=self.t("step2_title"))
        self.change_dir_btn.config(text=self.t("btn_change_dir"))
        if hasattr(self, 'step3_title'):
            self.step3_title.config(text=self.t("step3_title"))
        if hasattr(self, 'radio_mp4'):
            self.radio_mp4.config(text=self.t("format_video"))
        if hasattr(self, 'radio_mp3'):
            self.radio_mp3.config(text=self.t("format_audio"))
        if not self.is_downloading:
            self.download_btn.config(text=self.t("btn_download"))
        else:
            self.download_btn.config(text=self.t("btn_downloading"))
        self.progress_title.config(text=self.t("progress_title"))
        if not self.is_downloading and not self.urls_to_download:
            self.status_label.config(text=self.t("status_idle"))
        self.history_title.config(text=self.t("history_title"))
        self.clear_history_btn.config(text=self.t("btn_clear_history"))
        self.open_dir_btn.config(text=self.t("btn_open_dir"))
        self.clear_btn.config(text=self.t("btn_clear_input"))
        self.update_context_menu()
        self.update_history_ui()

    def load_config(self):
        """Load directory, language, and format settings, with OS auto-detection fallback."""
        saved_path = ""
        saved_lang = ""
        saved_format = "mp4"
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    saved_path = data.get("save_dir", "")
                    saved_lang = data.get("lang", "")
                    saved_format = data.get("format", "mp4")
            except Exception:
                pass
        
        # Save dir fallback
        if not saved_path or not os.path.exists(saved_path):
            saved_path = self.get_downloads_folder()
            
        # Language fallback (Auto-detect from OS if not specified)
        if saved_lang in ("ja", "en"):
            lang = saved_lang
        else:
            import locale
            try:
                loc = locale.getdefaultlocale()[0] or ""
                lang = "ja" if loc.lower().startswith("ja") else "en"
            except Exception:
                lang = "ja"

        # Format fallback
        if saved_format not in ("mp4", "mp3"):
            saved_format = "mp4"
                
        return saved_path, lang, saved_format

    def save_config(self):
        """Save settings (save_dir, lang, and format) to config.json."""
        try:
            fmt = self.format_var.get() if hasattr(self, 'format_var') else getattr(self, 'download_format', 'mp4')
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump({
                    "save_dir": self.save_dir,
                    "lang": self.current_lang,
                    "format": fmt
                }, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def save_directory_setting(self, path):
        """Save directory choice to config.json for persistence."""
        self.save_dir = path
        self.save_config()

    def get_downloads_folder(self):
        """Get the user's Downloads folder path on Windows, with fallbacks."""
        try:
            sub_key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, sub_key) as key:
                downloads_dir, _ = winreg.QueryValueEx(key, "{374DE290-123F-4565-9164-39C4925E467B}")
                if os.path.exists(downloads_dir):
                    return downloads_dir
        except Exception:
            pass
        
        # Fallback 1: UserProfile/Downloads
        fallback = os.path.join(os.path.expanduser("~"), "Downloads")
        if os.path.exists(fallback):
            return fallback
        
        # Fallback 2: UserProfile/Desktop
        fallback_desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        if os.path.exists(fallback_desktop):
            return fallback_desktop
        
        return os.path.expanduser("~")

    def create_widgets(self):
        # Configure overall styles
        style = ttk.Style()
        style.theme_use("clam")
        
        # Progressbar style
        style.configure("TProgressbar", thickness=25, troughcolor="#E2E8F0", background="#22C55E")
        
        # 1. Header Frame
        header_frame = tk.Frame(self.root, bg="#FFFFFF", bd=0, highlightthickness=0)
        header_frame.pack(fill="x", padx=0, pady=0)
        
        header_top = tk.Frame(header_frame, bg="#FFFFFF")
        header_top.pack(fill="x", padx=25, pady=(20, 5))

        self.header_label = tk.Label(
            header_top, 
            text=self.t("header_title"), 
            font=("MS Gothic", 20, "bold"), 
            bg="#FFFFFF", 
            fg="#1E3A8A",  # Dark Blue
            anchor="w"
        )
        self.header_label.pack(side="left")

        self.lang_btn = tk.Button(
            header_top,
            text=self.t("lang_btn_text"),
            font=("Yu Gothic", 10, "bold"),
            bg="#F1F5F9",
            fg="#1E293B",
            activebackground="#E2E8F0",
            relief="flat",
            bd=0,
            command=self.toggle_language,
            cursor="hand2"
        )
        self.lang_btn.pack(side="right", ipady=4, ipadx=10)
        self.make_button_hoverable(self.lang_btn, "#E2E8F0", "#F1F5F9")
        
        self.desc_label = tk.Label(
            header_frame, 
            text=self.t("header_desc"), 
            font=("Yu Gothic", 11), 
            bg="#FFFFFF", 
            fg="#475569",  # Slate gray
            anchor="w"
        )
        self.desc_label.pack(fill="x", padx=25, pady=(0, 20))
        
        # Separator line
        sep = tk.Frame(self.root, height=1, bg="#E2E8F0")
        sep.pack(fill="x", padx=0, pady=0)
        
        # Main layout frame to split left and right
        main_layout = tk.Frame(self.root, bg="#F1F5F9")
        main_layout.pack(fill="both", expand=True, padx=20, pady=15)
        
        # Left container (for download cards)
        left_container = tk.Frame(main_layout, bg="#F1F5F9")
        left_container.pack(side="left", fill="both", expand=True)
        
        # Card 1: URL Input
        card_url = tk.Frame(left_container, bg="#FFFFFF", bd=1, relief="solid", highlightthickness=0, highlightbackground="#CBD5E1")
        card_url.configure(bd=0)  # remove solid border to style with Frame
        card_url.pack(fill="x", pady=(0, 15))
        
        card_url_inner = tk.Frame(card_url, bg="#FFFFFF", padx=15, pady=15)
        card_url_inner.pack(fill="both", expand=True)
        
        self.step1_title = tk.Label(
            card_url_inner, 
            text=self.t("step1_title"), 
            font=("Yu Gothic", 13, "bold"), 
            bg="#FFFFFF", 
            fg="#0F172A",
            anchor="w"
        )
        self.step1_title.pack(fill="x", pady=(0, 5))
        
        self.step1_sub = tk.Label(
            card_url_inner, 
            text=self.t("step1_sub"), 
            font=("Yu Gothic", 10), 
            bg="#FFFFFF", 
            fg="#64748B",
            anchor="w"
        )
        self.step1_sub.pack(fill="x", pady=(0, 10))
        
        # URL Text box
        self.url_text = tk.Text(
            card_url_inner, 
            height=6, 
            font=("Consolas", 12), 
            bg="#F8FAFC", 
            fg="#0F172A", 
            insertbackground="#0F172A",
            bd=1, 
            relief="solid",
            highlightthickness=0
        )
        self.url_text.pack(fill="x", pady=(0, 5))
        
        # Context menu (Right-click menu) for URL input
        self.url_context_menu = tk.Menu(self.url_text, tearoff=0, font=("Yu Gothic", 10))
        self.update_context_menu()
        
        # Bind right-click event
        self.url_text.bind("<Button-3>", self.show_context_menu)
        
        # Card 2: Save Location
        card_dir = tk.Frame(left_container, bg="#FFFFFF", padx=15, pady=15)
        card_dir.pack(fill="x", pady=(0, 15))
        
        self.step2_title = tk.Label(
            card_dir, 
            text=self.t("step2_title"), 
            font=("Yu Gothic", 13, "bold"), 
            bg="#FFFFFF", 
            fg="#0F172A",
            anchor="w"
        )
        self.step2_title.pack(fill="x", pady=(0, 10))
        
        dir_selector_frame = tk.Frame(card_dir, bg="#FFFFFF")
        dir_selector_frame.pack(fill="x")
        
        self.dir_entry_val = tk.StringVar(value=self.save_dir)
        self.dir_entry = tk.Entry(
            dir_selector_frame, 
            textvariable=self.dir_entry_val, 
            font=("Yu Gothic", 11), 
            state="readonly", 
            bg="#F8FAFC",
            readonlybackground="#F8FAFC",
            relief="solid", 
            bd=1
        )
        self.dir_entry.pack(side="left", fill="x", expand=True, ipady=4, padx=(0, 10))
        
        # Change Folder Button
        self.change_dir_btn = tk.Button(
            dir_selector_frame, 
            text=self.t("btn_change_dir"), 
            font=("Yu Gothic", 11, "bold"), 
            bg="#E2E8F0", 
            fg="#1E293B", 
            activebackground="#CBD5E1", 
            activeforeground="#1E293B",
            relief="flat", 
            bd=0, 
            command=self.change_save_directory,
            cursor="hand2"
        )
        self.change_dir_btn.pack(side="right", ipady=2, ipadx=10)
        self.make_button_hoverable(self.change_dir_btn, "#CBD5E1", "#E2E8F0")
        
        # Card 3: Format Selection (MP4 / MP3)
        self.card_format = tk.Frame(left_container, bg="#FFFFFF", padx=15, pady=12)
        self.card_format.pack(fill="x", pady=(0, 15))
        
        self.step3_title = tk.Label(
            self.card_format, 
            text=self.t("step3_title"), 
            font=("Yu Gothic", 13, "bold"), 
            bg="#FFFFFF", 
            fg="#0F172A",
            anchor="w"
        )
        self.step3_title.pack(fill="x", pady=(0, 8))
        
        format_options_frame = tk.Frame(self.card_format, bg="#FFFFFF")
        format_options_frame.pack(fill="x")
        
        self.radio_mp4 = tk.Radiobutton(
            format_options_frame,
            text=self.t("format_video"),
            variable=self.format_var,
            value="mp4",
            font=("Yu Gothic", 11, "bold"),
            bg="#FFFFFF",
            fg="#1E293B",
            activebackground="#FFFFFF",
            selectcolor="#FFFFFF",
            command=self.save_config,
            cursor="hand2"
        )
        self.radio_mp4.pack(side="left", padx=(0, 20))
        
        self.radio_mp3 = tk.Radiobutton(
            format_options_frame,
            text=self.t("format_audio"),
            variable=self.format_var,
            value="mp3",
            font=("Yu Gothic", 11, "bold"),
            bg="#FFFFFF",
            fg="#1E293B",
            activebackground="#FFFFFF",
            selectcolor="#FFFFFF",
            command=self.save_config,
            cursor="hand2"
        )
        self.radio_mp3.pack(side="left")
        
        # Download Button
        self.download_btn = tk.Button(
            left_container, 
            text=self.t("btn_download"), 
            font=("Yu Gothic", 16, "bold"), 
            bg="#22C55E", 
            fg="#FFFFFF", 
            activebackground="#16A34A", 
            activeforeground="#FFFFFF",
            relief="flat", 
            bd=0, 
            command=self.start_download_process,
            cursor="hand2"
        )
        self.download_btn.pack(fill="x", ipady=12, pady=(0, 15))
        self.make_button_hoverable(self.download_btn, "#16A34A", "#22C55E")
        
        # Card 4: Progress and Log Card
        self.card_progress = tk.Frame(left_container, bg="#FFFFFF", padx=15, pady=15)
        self.card_progress.pack(fill="both", expand=True)
        
        self.progress_title = tk.Label(
            self.card_progress, 
            text=self.t("progress_title"), 
            font=("Yu Gothic", 13, "bold"), 
            bg="#FFFFFF", 
            fg="#0F172A",
            anchor="w"
        )
        self.progress_title.pack(fill="x", pady=(0, 5))
        
        self.status_label = tk.Label(
            self.card_progress, 
            text=self.t("status_idle"), 
            font=("Yu Gothic", 11), 
            bg="#FFFFFF", 
            fg="#475569", 
            anchor="w"
        )
        self.status_label.pack(fill="x", pady=(0, 8))
        
        # Progress Bar
        self.progress_bar = ttk.Progressbar(
            self.card_progress, 
            orient="horizontal", 
            mode="determinate",
            style="TProgressbar"
        )
        self.progress_bar.pack(fill="x", pady=(0, 10))
        
        # Detailed Log text
        log_frame = tk.Frame(self.card_progress, bg="#FFFFFF")
        log_frame.pack(fill="both", expand=True)
        
        self.log_text = tk.Text(
            log_frame, 
            height=8, 
            font=("Yu Gothic", 11), 
            bg="#F8FAFC", 
            fg="#334155", 
            bd=1, 
            relief="solid",
            state="disabled",
            wrap="word"
        )
        self.log_text.pack(side="left", fill="both", expand=True)
        
        # Log scrollbar
        scrollbar = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        scrollbar.pack(side="right", fill="y")
        self.log_text.config(yscrollcommand=scrollbar.set)
        
        # Set up color tags for logs
        self.log_text.tag_configure("info", foreground="#1E3A8A")       # Blue
        self.log_text.tag_configure("success", foreground="#16A34A")    # Green
        self.log_text.tag_configure("error", foreground="#DC2626")      # Red
        self.log_text.tag_configure("warning", font=("Yu Gothic", 11, "bold"))
        
        # 4.5 Right Column for History (added to main_layout)
        vertical_sep = tk.Frame(main_layout, width=1, bg="#CBD5E1")
        vertical_sep.pack(side="left", fill="y", padx=(15, 15))
        
        right_container = tk.Frame(main_layout, bg="#F1F5F9", width=330)
        right_container.pack(side="left", fill="both", expand=False)
        right_container.pack_propagate(False)
        
        self.history_title = tk.Label(
            right_container, 
            text=self.t("history_title"), 
            font=("Yu Gothic", 13, "bold"), 
            bg="#F1F5F9", 
            fg="#0F172A",
            anchor="w"
        )
        self.history_title.pack(fill="x", pady=(0, 10))
        
        # Scrollable area container
        canvas_border = tk.Frame(right_container, bg="#E2E8F0", padx=1, pady=1)
        canvas_border.pack(fill="both", expand=True)
        
        self.history_canvas = tk.Canvas(canvas_border, bg="#FFFFFF", highlightthickness=0, width=310)
        self.history_canvas.pack(side="left", fill="both", expand=True)
        
        history_scrollbar = ttk.Scrollbar(canvas_border, orient="vertical", command=self.history_canvas.yview)
        history_scrollbar.pack(side="right", fill="y")
        
        self.history_canvas.configure(yscrollcommand=history_scrollbar.set)
        
        self.history_inner_frame = tk.Frame(self.history_canvas, bg="#FFFFFF")
        self.history_canvas_window = self.history_canvas.create_window((0, 0), window=self.history_inner_frame, anchor="nw")
        
        # Bind events for scrolling configuration
        self.history_inner_frame.bind("<Configure>", self.on_history_frame_configure)
        self.history_canvas.bind("<Configure>", self.on_history_canvas_configure)
        
        # Clear History Button
        self.clear_history_btn = tk.Button(
            right_container, 
            text=self.t("btn_clear_history"), 
            font=("Yu Gothic", 11), 
            bg="#F1F5F9", 
            fg="#64748B", 
            activebackground="#E2E8F0", 
            activeforeground="#475569",
            relief="flat", 
            bd=0, 
            command=self.clear_history,
            cursor="hand2"
        )
        self.clear_history_btn.pack(fill="x", pady=(10, 0), ipady=5)
        self.make_button_hoverable(self.clear_history_btn, "#E2E8F0", "#F1F5F9")
        
        # 5. Footer Actions Frame
        footer_frame = tk.Frame(self.root, bg="#F8FAFC", pady=12)
        footer_frame.pack(fill="x", side="bottom")
        
        # Draw a top border line for the footer
        footer_sep = tk.Frame(footer_frame, height=1, bg="#E2E8F0")
        footer_sep.pack(fill="x", side="top", pady=(0, 10))
        
        footer_buttons_container = tk.Frame(footer_frame, bg="#F8FAFC")
        footer_buttons_container.pack(padx=20)
        
        self.open_dir_btn = tk.Button(
            footer_buttons_container, 
            text=self.t("btn_open_dir"), 
            font=("Yu Gothic", 12, "bold"), 
            bg="#3B82F6", 
            fg="#FFFFFF", 
            activebackground="#2563EB", 
            activeforeground="#FFFFFF",
            relief="flat", 
            bd=0, 
            command=self.open_save_directory,
            cursor="hand2"
        )
        self.open_dir_btn.pack(side="left", ipadx=15, ipady=8, padx=(0, 15))
        self.make_button_hoverable(self.open_dir_btn, "#2563EB", "#3B82F6")
        
        self.clear_btn = tk.Button(
            footer_buttons_container, 
            text=self.t("btn_clear_input"), 
            font=("Yu Gothic", 12), 
            bg="#94A3B8", 
            fg="#FFFFFF", 
            activebackground="#64748B", 
            activeforeground="#FFFFFF",
            relief="flat", 
            bd=0, 
            command=self.clear_all,
            cursor="hand2"
        )
        self.clear_btn.pack(side="left", ipadx=15, ipady=8)
        self.make_button_hoverable(self.clear_btn, "#64748B", "#94A3B8")

    def make_button_hoverable(self, btn, hover_bg, normal_bg):
        """Bind mouse hover events to change button background colors."""
        btn.bind("<Enter>", lambda e: btn.config(bg=hover_bg) if btn['state'] != "disabled" else None)
        btn.bind("<Leave>", lambda e: btn.config(bg=normal_bg) if btn['state'] != "disabled" else None)

    # 履歴画面イベントハンドラーと管理ロジック
    def on_history_frame_configure(self, event):
        self.history_canvas.configure(scrollregion=self.history_canvas.bbox("all"))

    def on_history_canvas_configure(self, event):
        self.history_canvas.itemconfig(self.history_canvas_window, width=event.width)

    def load_history(self):
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__))
        except NameError:
            base_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
        self.history_file = os.path.join(base_dir, "history.json")
        
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def save_history(self, title, url, status, filepath=""):
        timestamp = datetime.datetime.now().strftime("%Y/%m/%d %H:%M")
        new_item = {
            "title": title,
            "url": url,
            "status": status,
            "filepath": filepath,
            "timestamp": timestamp
        }
        
        history = self.load_history()
        history = [new_item] + history
        history = history[:20]  # 最大20件
        
        self.history_data = history
        
        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(history, f, indent=2, ensure_ascii=False)
        except Exception:
            pass
            
        self.root.after(0, self.update_history_ui)

    def clear_history(self):
        if not self.history_data:
            return
        if not messagebox.askyesno(self.t("dialog_history_clear_title"), self.t("dialog_history_clear_msg")):
            return
            
        self.history_data = []
        try:
            if os.path.exists(self.history_file):
                os.remove(self.history_file)
        except Exception:
            pass
            
        self.update_history_ui()

    def update_history_ui(self):
        # 既存の履歴カードをクリア
        for widget in self.history_inner_frame.winfo_children():
            widget.destroy()
            
        if not self.history_data:
            placeholder = tk.Label(
                self.history_inner_frame, 
                text=self.t("history_empty"), 
                font=("Yu Gothic", 11), 
                bg="#FFFFFF", 
                fg="#64748B", 
                pady=40
            )
            placeholder.pack(fill="x")
            return
            
        for item in self.history_data:
            card = tk.Frame(
                self.history_inner_frame, 
                bg="#F8FAFC", 
                bd=1, 
                relief="solid", 
                highlightthickness=0
            )
            card.pack(fill="x", padx=10, pady=(10, 0))
            
            # 内側に余白を設定
            card_inner = tk.Frame(card, bg="#F8FAFC", padx=10, pady=10)
            card_inner.pack(fill="both", expand=True)
            
            title = item.get("title", "")
            if not title:
                title = item.get("url", "")
                
            title_lbl = tk.Label(
                card_inner, 
                text=title, 
                font=("Yu Gothic", 11, "bold"), 
                bg="#F8FAFC", 
                fg="#0F172A", 
                anchor="w", 
                justify="left", 
                wraplength=260
            )
            title_lbl.pack(fill="x", anchor="w", pady=(0, 5))
            
            info_frame = tk.Frame(card_inner, bg="#F8FAFC")
            info_frame.pack(fill="x")
            
            status = item.get("status", "正常")
            if status in ("正常", "Success", "OK"):
                status_text = self.t("history_status_ok")
                status_color = "#16A34A"
            else:
                status_text = self.t("history_status_fail")
                status_color = "#DC2626"
                
            status_lbl = tk.Label(
                info_frame, 
                text=status_text, 
                font=("Yu Gothic", 9, "bold"), 
                bg="#F8FAFC", 
                fg=status_color, 
                anchor="w"
            )
            status_lbl.pack(side="left")
            
            time_lbl = tk.Label(
                info_frame, 
                text=f" ({item.get('timestamp', '')})", 
                font=("Yu Gothic", 9), 
                bg="#F8FAFC", 
                fg="#64748B", 
                anchor="w"
            )
            time_lbl.pack(side="left")
            
            if status in ("正常", "Success", "OK"):
                filepath = item.get("filepath", "")
                play_btn = tk.Button(
                    card_inner, 
                    text=self.t("btn_play"), 
                    font=("Yu Gothic", 10, "bold"), 
                    bg="#E2E8F0", 
                    fg="#1E293B", 
                    activebackground="#CBD5E1", 
                    activeforeground="#1E293B", 
                    relief="flat", 
                    bd=0, 
                    command=lambda path=filepath: self.play_video(path),
                    cursor="hand2"
                )
                play_btn.pack(anchor="e", pady=(5, 0), ipadx=8, ipady=2)
                self.make_button_hoverable(play_btn, "#CBD5E1", "#E2E8F0")

    def play_video(self, filepath):
        if not filepath:
            messagebox.showerror(self.t("dialog_play_err_title"), self.t("dialog_play_no_path"))
            return
            
        if os.path.exists(filepath):
            try:
                os.startfile(filepath)
            except Exception as e:
                messagebox.showerror(self.t("dialog_play_err_title"), self.t("dialog_play_failed", err=e))
        else:
            messagebox.showwarning(
                self.t("dialog_file_not_found_title"), 
                self.t("dialog_file_not_found_msg")
            )

    def append_log(self, text, tag=None):
        """Append a colored line to the scrolling log widget."""
        self.log_text.config(state="normal")
        if tag:
            self.log_text.insert("end", text + "\n", tag)
        else:
            self.log_text.insert("end", text + "\n")
        self.log_text.config(state="disabled")
        self.log_text.see("end")

    def show_context_menu(self, event):
        """Show context menu on right click in URL text box."""
        self.url_context_menu.tk_popup(event.x_root, event.y_root)

    def paste_from_clipboard(self):
        """Paste clipboard content into URL text box."""
        try:
            clipboard_text = self.root.clipboard_get()
            self.url_text.insert("insert", clipboard_text)
        except tk.TclError:
            pass

    def select_all_url_text(self):
        """Select all text in URL text box."""
        self.url_text.tag_add("sel", "1.0", "end")
        self.url_text.mark_set("insert", "end")
        return "break"

    def change_save_directory(self):
        """Open a directory selection dialog to update save folder."""
        selected_dir = filedialog.askdirectory(initialdir=self.save_dir, title=self.t("dialog_select_dir_title"))
        if selected_dir:
            self.save_dir = os.path.abspath(selected_dir)
            self.dir_entry_val.set(self.save_dir)
            self.save_directory_setting(self.save_dir)
            self.append_log(self.t("log_dir_changed", path=self.save_dir), "info")

    def open_save_directory(self):
        """Open the current save folder in Windows Explorer."""
        if os.path.exists(self.save_dir):
            os.startfile(self.save_dir)
        else:
            messagebox.showerror(self.t("dialog_play_err_title"), self.t("dialog_dir_not_found"))

    def clear_all(self):
        """Clear URL list, input box, and logs."""
        if self.is_downloading:
            messagebox.showwarning(self.t("dialog_warning_title"), self.t("dialog_downloading_cannot_clear"))
            return
        self.url_text.delete("1.0", "end")
        self.status_label.config(text=self.t("status_idle"), fg="#475569")
        self.progress_bar['value'] = 0
        
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.config(state="disabled")
        self.append_log(self.t("log_ready"), "success")

    def start_download_process(self):
        """Read URLs and kick off the download thread."""
        if self.is_downloading:
            return
        
        # Extract URLs from Text Box
        raw_text = self.url_text.get("1.0", "end-1c")
        urls = [u.strip() for u in raw_text.split("\n") if u.strip()]
        
        if not urls:
            messagebox.showwarning(self.t("dialog_input_err_title"), self.t("dialog_no_urls"))
            return
        
        self.urls_to_download = urls
        self.current_download_idx = 0
        self.is_downloading = True
        
        # Disable buttons during execution
        self.download_btn.config(state="disabled", bg="#94A3B8", text=self.t("btn_downloading"))
        self.change_dir_btn.config(state="disabled")
        self.clear_btn.config(state="disabled")
        if hasattr(self, 'radio_mp4'):
            self.radio_mp4.config(state="disabled")
        if hasattr(self, 'radio_mp3'):
            self.radio_mp3.config(state="disabled")
        
        # Reset progress bar
        self.progress_bar['value'] = 0
        
        # Start background worker thread
        self.download_thread = threading.Thread(target=self.download_worker, daemon=True)
        self.download_thread.start()

    @staticmethod
    def _is_bot_error(err_msg):
        """Return True if the error message indicates YouTube bot verification."""
        lower = err_msg.lower()
        return (
            "sign in to confirm you’re not a bot" in lower
            or "sign in to confirm you're not a bot" in lower
        )

    @staticmethod
    def _is_cookie_db_error(err_msg):
        """Return True if browser cookie extraction failed (missing, locked, or undecryptable)."""
        lower = err_msg.lower()
        return any(
            marker in lower
            for marker in (
                "could not copy",
                "cookies database",
                "could not find",
                "failed to decrypt",
                "dpapi",
            )
        )

    def _build_ydl_candidates(self, base_opts, extractor_setting):
        """Build ordered yt-dlp option sets for automatic cookie resolution."""
        candidates = []
        has_cookie_file = (
            os.path.isfile(self.cookies_file) and os.path.getsize(self.cookies_file) > 0
        )

        if has_cookie_file:
            opts_file = dict(base_opts)
            opts_file["cookiefile"] = self.cookies_file
            candidates.append(("cookies.txt", opts_file))

        opts_default = dict(base_opts)
        opts_default["extractor_args"] = extractor_setting
        candidates.append(("default", opts_default))

        for browser in ("firefox", "edge", "chrome", "brave"):
            opts_browser = dict(base_opts)
            opts_browser["cookiesfrombrowser"] = (browser,)
            candidates.append((browser, opts_browser))

        return candidates

    def download_worker(self):
        """Background thread executing the sequential downloads."""
        total_urls = len(self.urls_to_download)
        success_count = 0
        target_format = self.format_var.get() if hasattr(self, 'format_var') else "mp4"
        
        self.queue.put(("LOG", self.t("log_start_all"), "info"))
        
        for idx, url in enumerate(self.urls_to_download):
            self.queue.put(("START_ITEM", idx, url, total_urls))
            title = self.t("title_unknown")
            
            try:
                # 1. Fetch metadata (Title)
                self.queue.put(("LOG", self.t("log_fetching_info", curr=idx+1, total=total_urls), "info"))
                
                # YouTubeのBot認証（Sign in to confirm you're not a bot）対策
                # ブラウザのCookieファイルロックを回避するため、スマホ公式アプリ通信に偽装
                extractor_setting = {
                    'youtube': {
                        'player_client': ['ios', 'android', 'mweb']
                    }
                }

                # Fetching title quickly
                ydl_opts_meta = {
                    'extract_flat': True,
                    'skip_download': True,
                    'quiet': True,
                    'no_warnings': True,
                    'extractor_args': extractor_setting,
                    'remote_components': ['ejs:github'],
                }
                if os.path.isfile(self.cookies_file) and os.path.getsize(self.cookies_file) > 0:
                    ydl_opts_meta['cookiefile'] = self.cookies_file
                with yt_dlp.YoutubeDL(ydl_opts_meta) as ydl:
                    try:
                        info = ydl.extract_info(url, download=False)
                        title = info.get('title', self.t("title_fetch_failed"))
                    except Exception:
                        # Continue even if metadata retrieval fails
                        pass
                
                self.queue.put(("TITLE", idx, title, total_urls))
                self.queue.put(("LOG", self.t("log_title", title=title), "info"))
                
                # Progress hook wrapper
                def progress_hook(d):
                    if d['status'] == 'downloading':
                        total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
                        downloaded = d.get('downloaded_bytes', 0)
                        speed = d.get('_speed_str', '---')
                        eta = d.get('_eta_str', '---')
                        
                        percent = 0.0
                        if total > 0:
                            percent = (downloaded / total) * 100
                        else:
                            # Parse percent from string fallback
                            pct_str = d.get('_percent_str', '0%').replace('%', '').strip()
                            try:
                                percent = float(pct_str)
                            except ValueError:
                                percent = 0.0
                        
                        self.queue.put(("PROGRESS", idx, percent, speed, eta, total_urls))
                    elif d['status'] == 'finished':
                        if target_format == "mp3":
                            self.queue.put(("CONVERTING_AUDIO", idx, total_urls))
                        else:
                            self.queue.put(("MERGING", idx, total_urls))
                
                # 2. Start download with automatic cookie fallback
                ffmpeg_path, ffprobe_path = find_ffmpeg_tools(self.base_dir)
                has_known_title = title not in (
                    self.t("title_unknown"),
                    self.t("title_fetch_failed"),
                    "",
                )
                if has_known_title:
                    safe_stem = sanitize_filename_for_tv(title, max_len=40)
                    target_ext = ".mp3" if target_format == "mp3" else ".mp4"
                    reserved_path = unique_output_path(self.save_dir, safe_stem, target_ext)
                    reserved_stem = os.path.splitext(os.path.basename(reserved_path))[0]
                    outtmpl = os.path.join(self.save_dir, f"{reserved_stem}.%(ext)s")
                else:
                    outtmpl = os.path.join(self.save_dir, "%(title)s.%(ext)s")

                if target_format == "mp3":
                    base_ydl_opts = {
                        'format': 'bestaudio/best',
                        'outtmpl': outtmpl,
                        'postprocessors': [{
                            'key': 'FFmpegExtractAudio',
                            'preferredcodec': 'mp3',
                            'preferredquality': '192',
                        }],
                        'progress_hooks': [progress_hook],
                        'noplaylist': True,
                        'quiet': True,
                        'no_warnings': True,
                        'remote_components': ['ejs:github'],
                    }
                else:
                    base_ydl_opts = {
                        'format': (
                            'bestvideo[ext=mp4][vcodec^=avc]+bestaudio[ext=m4a]/'
                            'best[ext=mp4][vcodec^=avc]/'
                            'bestvideo[ext=mp4]+bestaudio[ext=m4a]/'
                            'best[ext=mp4]/best'
                        ),
                        'merge_output_format': 'mp4',
                        'outtmpl': outtmpl,
                        'progress_hooks': [progress_hook],
                        'noplaylist': True,
                        'quiet': True,
                        'no_warnings': True,
                        'remote_components': ['ejs:github'],
                    }

                if ffmpeg_path:
                    base_ydl_opts['ffmpeg_location'] = ffmpeg_path
                
                candidates = self._build_ydl_candidates(base_ydl_opts, extractor_setting)
                filepath = ""
                last_error = None
                saw_bot_error = False

                for label, ydl_opts in candidates:
                    if label == "cookies.txt":
                        self.queue.put(("LOG", self.t("log_cookie_file"), "info"))
                    elif label != "default":
                        self.queue.put(("LOG", self.t("log_cookie_browser", browser=label.capitalize()), "info"))

                    try:
                        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                            try:
                                info_real = ydl.extract_info(url, download=False)
                                prepared = ydl.prepare_filename(info_real)
                                if target_format == "mp3":
                                    filepath = os.path.splitext(prepared)[0] + ".mp3"
                                else:
                                    filepath = prepared
                            except Exception as meta_err:
                                if self._is_bot_error(str(meta_err)) or self._is_cookie_db_error(str(meta_err)):
                                    raise
                                ext = ".mp3" if target_format == "mp3" else ".mp4"
                                filepath = os.path.join(self.save_dir, f"{title}{ext}")

                            ydl.download([url])
                        last_error = None
                        break
                    except Exception as attempt_err:
                        err_text = str(attempt_err)
                        last_error = attempt_err
                        if self._is_bot_error(err_text):
                            saw_bot_error = True
                            continue
                        if self._is_cookie_db_error(err_text):
                            continue
                        raise

                if last_error is not None:
                    if saw_bot_error:
                        raise RuntimeError("Sign in to confirm you're not a bot")
                    raise last_error

                # 3. Ensure TV-compatible filename and H.264/AAC MP4 format
                if target_format == "mp4" and filepath and os.path.isfile(filepath):
                    cur_dir = os.path.dirname(filepath)
                    cur_stem, cur_ext = os.path.splitext(os.path.basename(filepath))
                    clean_stem = sanitize_filename_for_tv(cur_stem, max_len=40)
                    if cur_stem != clean_stem:
                        renamed_path = unique_output_path(cur_dir, clean_stem, cur_ext or ".mp4")
                        os.replace(filepath, renamed_path)
                        filepath = renamed_path

                    if ffmpeg_path and ffprobe_path:
                        probe_info = probe_mp4(ffprobe_path, filepath)
                        if probe_info:
                            analysis = analyze_tv_compatibility(probe_info)
                            if analysis["need_video_encode"] or analysis["need_audio_encode"]:
                                self.queue.put(("TV_CONVERTING", idx, total_urls))
                                tmp_tv = os.path.join(
                                    cur_dir,
                                    f"{os.path.splitext(os.path.basename(filepath))[0]}.tvtmp.mp4",
                                )
                                convert_mp4_for_tv(ffmpeg_path, ffprobe_path, filepath, tmp_tv)
                                os.replace(tmp_tv, filepath)
                
                success_count += 1
                self.queue.put(("SUCCESS_ITEM", idx, title, url, filepath))
                
            except Exception as e:
                # Clean up error messages for user presentation
                err_msg = str(e)
                if self._is_bot_error(err_msg):
                    friendly_err = self.t("err_bot")
                elif "Unable to download webpage" in err_msg:
                    friendly_err = self.t("err_network")
                elif "Incomplete data received" in err_msg:
                    friendly_err = self.t("err_disconnect")
                else:
                    # Simplify technical traceback
                    friendly_err = err_msg.split('\n')[0]
                
                self.queue.put(("ERROR_ITEM", idx, friendly_err, url, title))
            
            # Brief delay between videos to be polite and avoid blocking
            threading.Event().wait(1.0)
            
        self.queue.put(("FINISHED_ALL", success_count, total_urls))

    def poll_queue(self):
        """Periodically check the communication queue in the main thread (every 100ms)."""
        while True:
            try:
                msg = self.queue.get_nowait()
            except queue.Empty:
                break
            
            msg_type = msg[0]
            
            if msg_type == "LOG":
                _, text, tag = msg
                self.append_log(text, tag)
                
            elif msg_type == "START_ITEM":
                idx = msg[1]
                url = msg[2]
                total = msg[3] if len(msg) > 3 else len(self.urls_to_download)
                self.current_download_idx = idx
                self.status_label.config(
                    text=self.t("status_downloading_url", curr=idx+1, total=total, url=url[:45]), 
                    fg="#1E3A8A"
                )
                self.append_log(self.t("log_start_item", curr=idx+1, total=total), "info")
                
            elif msg_type == "TITLE":
                idx = msg[1]
                title = msg[2]
                total = msg[3] if len(msg) > 3 else len(self.urls_to_download)
                self.status_label.config(
                    text=self.t("status_downloading_title", curr=idx+1, total=total, title=title), 
                    fg="#1E3A8A"
                )
                
            elif msg_type == "PROGRESS":
                idx = msg[1]
                percent = msg[2]
                speed = msg[3]
                eta = msg[4]
                total = msg[5] if len(msg) > 5 else len(self.urls_to_download)
                self.progress_bar['value'] = percent
                self.status_label.config(
                    text=self.t("status_progress", curr=idx+1, total=total, percent=percent, speed=speed, eta=eta),
                    fg="#1E293B"
                )
                
            elif msg_type == "MERGING":
                idx = msg[1]
                total = msg[2] if len(msg) > 2 else len(self.urls_to_download)
                self.progress_bar['value'] = 100
                self.status_label.config(
                    text=self.t("status_merging", curr=idx+1, total=total), 
                    fg="#C2410C"
                )
                self.append_log(self.t("log_merging"), "info")
                
            elif msg_type == "CONVERTING_AUDIO":
                idx = msg[1]
                total = msg[2] if len(msg) > 2 else len(self.urls_to_download)
                self.progress_bar['value'] = 100
                self.status_label.config(
                    text=self.t("status_converting_audio", curr=idx+1, total=total), 
                    fg="#7C3AED"
                )
                self.append_log(self.t("log_converting_audio"), "info")

            elif msg_type == "TV_CONVERTING":
                idx = msg[1]
                total = msg[2] if len(msg) > 2 else len(self.urls_to_download)
                self.progress_bar['value'] = 100
                self.status_label.config(
                    text=self.t("status_tv_converting", curr=idx+1, total=total), 
                    fg="#0284C7"
                )
                self.append_log(self.t("log_tv_converting"), "info")
                
            elif msg_type == "SUCCESS_ITEM":
                _, idx, title, url, filepath = msg
                self.append_log(self.t("log_success_item", title=title), "success")
                self.save_history(title, url, "正常", filepath)
                
            elif msg_type == "ERROR_ITEM":
                _, idx, err, url, title = msg
                self.append_log(self.t("log_error_item", err=err), "error")
                self.save_history(title, url, "失敗", "")
                
            elif msg_type == "FINISHED_ALL":
                _, success, total = msg
                self.is_downloading = False
                self.progress_bar['value'] = 100
                
                # Re-enable controls
                self.download_btn.config(state="normal", bg="#22C55E", text=self.t("btn_download"))
                self.change_dir_btn.config(state="normal")
                self.clear_btn.config(state="normal")
                if hasattr(self, 'radio_mp4'):
                    self.radio_mp4.config(state="normal")
                if hasattr(self, 'radio_mp3'):
                    self.radio_mp3.config(state="normal")
                
                # Final Status display
                result_text = self.t("status_finished_result", total=total, success=success)
                self.status_label.config(text=result_text, fg="#16A34A" if success == total else "#DC2626")
                self.append_log("\n======================================", "info")
                self.append_log(result_text, "success" if success == total else "warning")
                
                if success > 0:
                    self.append_log(self.t("log_open_dir_hint"), "success")
                    messagebox.showinfo(
                        self.t("dialog_finish_success_title"), 
                        self.t("dialog_finish_success_msg", success=success, total=total)
                    )
                else:
                    messagebox.showerror(
                        self.t("dialog_finish_fail_title"), 
                        self.t("dialog_finish_fail_msg")
                    )
            
            self.queue.task_done()
            
        # Schedule the next check in 100 milliseconds
        self.root.after(100, self.poll_queue)

if __name__ == "__main__":
    # Windows High DPI support (makes fonts crisp on high-res displays)
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            import ctypes
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

    root = tk.Tk()
    app = WebMovieDownloaderApp(root)
    # Set default log message
    app.append_log(app.t("log_ready"), "success")
    root.mainloop()

# Backwards compatibility alias
YoutubeDownloaderApp = WebMovieDownloaderApp
