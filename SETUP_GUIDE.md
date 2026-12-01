**English** | [日本語](SETUP_GUIDE.ja.md)

---

# WebMovieGet Setup & Update Guide (For Another PC)

This guide explains how to set up or update **WebMovieGet** on another Windows PC.
Follow either the **Fresh Installation** or **Updating an Existing Installation** section depending on your environment.

---

## 1. Fresh Installation (Setting Up on a New PC)

### Step 1: Install Python (3.8+)
1. Download and run the installer from [python.org](https://www.python.org/downloads/).
2. **Important**: Check **"Add python.exe to PATH"** at the bottom of the installer before proceeding.

### Step 2: Install a JavaScript Runtime (Deno)
Modern `yt-dlp` requires a JavaScript runtime to solve YouTube JS challenges.
Open PowerShell or Command Prompt and run (Node.js can also work if already installed):

```powershell
winget install DenoLand.Deno
```

### Step 3: Place the Application Files
1. Download the repository from GitHub (`https://github.com/komikomi650/WebMovieGet`) via **Code → Download ZIP** and extract it to any folder, or run `git clone`.

### Step 4: Run the Initial Setup Script
1. Double-click **`setup.bat`** (or `簡単初期設定.bat`) in the folder.
2. Type `Y` and press Enter when prompted. This automatically installs/updates `yt-dlp` and places `ffmpeg.exe` and `ffprobe.exe` in the folder.

### Step 5: Place `cookies.txt` (Recommended for Bot Verification)
To ensure reliable downloads even while Chrome or Edge is open, placing `cookies.txt` in advance is recommended:
1. Log into YouTube in Chrome or Edge and export `cookies.txt` using a browser extension (e.g., *Get cookies.txt LOCALLY*).
2. Place the exported `cookies.txt` in the **same folder** as `WebMovieGet.pyw`.
   - You can also copy an existing `cookies.txt` from another PC into this folder.
   - `WebMovieGet.pyw` automatically looks in its own folder, so no hardcoded path configuration is needed.

### Step 6: Launch (Tip for Non-Technical / Elderly Users)
1. Double-click **`run.bat`** to start the application.
2. For easier daily access, right-click `run.bat` → **Create shortcut**, move the shortcut to the Desktop, and rename it to something friendly (e.g., *Video Downloader*).

---

## 2. Updating an Existing Installation (Previous Version Already Installed)

If a previous version of WebMovieGet is already working on the PC, you do **not** need to reinstall Python or FFmpeg. Just follow these steps:

### Step 1: Replace `WebMovieGet.pyw` with the Latest Version
- **If managed via `git clone`**:
  Run the following inside the folder:
  ```powershell
  git pull
  ```
- **If copied manually**:
  Overwrite only **`WebMovieGet.pyw`** with the latest file.
  - Your existing `config.json` (save folder settings) and `history.json` (download history) will remain intact.

### Step 2: Update `yt-dlp` to the Latest Version
The `yt-dlp` package on the other PC may also be outdated. Run the following in PowerShell or Command Prompt:

```powershell
python -m pip install -U yt-dlp
```

*(You can also re-run `setup.bat`; it will update `yt-dlp` and skip downloading FFmpeg if `ffmpeg.exe` already exists.)*

### Step 3: Install Deno (If Not Already Installed)
To solve YouTube JS challenges, install Deno if it is not yet on the PC:

```powershell
winget install DenoLand.Deno
```

### Step 4: Place `cookies.txt` (If Bot Verification Occurs)
If you encounter YouTube bot verification, place `cookies.txt` in the same folder as `WebMovieGet.pyw`. It will be detected and used automatically.
