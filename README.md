# USA Job Trends YouTube Shorts Agent

Yeh agent automatically:
1. **Google Trends** se USA me chal rahe **job trends** dhundhta hai
2. Un par **YouTube Shorts** ke liye script banata hai
3. **Voice + text slides** wala vertical short video render karta hai
4. Aapke **YouTube channel** par upload karta hai

---

## Quick Start (Mac)

### Step 1: Repo clone karo

```bash
git clone https://github.com/pawandelhincr/YoutubeAgent.git
cd YoutubeAgent
```

### Step 2: Python setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Agar `python3` nahi hai to pehle install karo:

```bash
brew install python
```

### Step 3: Environment file

```bash
cp .env.example .env
```

### Step 4: YouTube credentials

`client_secrets.json` isi folder me rakho (Google Cloud se download — neeche Windows section me detail hai).

### Step 5: Agent chalao

```bash
# Trend + script test
python agent.py --dry-run

# Video banao, upload nahi
python agent.py --no-upload

# Full run + YouTube upload
python agent.py
```

Ya script se:

```bash
chmod +x run_agent.sh
./run_agent.sh --no-upload
```

### Mac par daily automatic run (cron)

Har din subah 9 baje chalane ke liye:

```bash
crontab -e
```

Yeh line add karo (apna path badlo):

```cron
0 9 * * * cd /Users/YOUR_NAME/YoutubeAgent && .venv/bin/python agent.py >> output/cron.log 2>&1
```

---

## Quick Start (Windows)

### Step 1: Python setup

```powershell
cd "c:\Users\PawanSingh\Downloads\USA Short"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Step 2: Environment file

```powershell
copy .env.example .env
```

`.env` me settings change kar sakte ho (voice, tags, auto upload, etc.)

### Step 3: YouTube API setup (sirf ek baar)

1. [Google Cloud Console](https://console.cloud.google.com/) par jao
2. Naya project banao
3. **YouTube Data API v3** enable karo
4. **OAuth consent screen** configure karo (External → Testing me apna Gmail add karo)
5. **Credentials → Create Credentials → OAuth client ID → Desktop app**
6. JSON download karke is folder me `client_secrets.json` naam se save karo

Pehli baar upload par browser khulega — apne YouTube channel se login karo. Token `token.json` me save ho jayega.

### Step 4: Agent chalao

```powershell
# Pehle sirf trend + script test (video nahi)
python agent.py --dry-run

# Video banao, upload mat karo
python agent.py --no-upload

# Full run: trend → video → YouTube upload
python agent.py
```

Ya double-click: `run_agent.bat`

---

## Commands

| Command | Kya karta hai |
|---------|----------------|
| `python agent.py --dry-run` | Sirf trend fetch + script |
| `python agent.py --no-upload` | Video banata hai, upload nahi |
| `python agent.py` | Poora flow + YouTube upload |
| `python agent.py --privacy unlisted` | Unlisted upload |

---

## Daily automatic run (Task Scheduler)

1. Windows **Task Scheduler** kholo
2. **Create Basic Task** → name: `USA Job Shorts`
3. Trigger: **Daily** (e.g. 9:00 AM)
4. Action: **Start a program**
   - Program: `c:\Users\PawanSingh\Downloads\USA Short\run_agent.bat`
5. Save karo

---

## Output folders

```
output/
  scripts/   → JSON scripts
  audio/     → TTS mp3 files
  videos/    → Final .mp4 shorts
```

---

## Customize karna

**`config.py`** me job keywords badlo:

```python
JOB_SEED_KEYWORDS = [
    "nursing jobs usa",
    "ai jobs",
    "remote jobs usa",
]
```

**`.env`** me voice badlo:

```
VOICE=en-US-GuyNeural
AUTO_UPLOAD=false
```

Available voices: `edge-tts --list-voices`

---

## Requirements

- Python 3.10+
- Internet connection
- YouTube channel + Google OAuth credentials
- FFmpeg (MoviePy ke through auto-install ho sakta hai)

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `client_secrets.json missing` | Google Cloud se OAuth JSON download karo |
| Upload fail | YouTube API quota check karo; Testing mode me sirf added test users |
| Slow video render | Normal hai — 1-3 minute |
| No job trend found | Fallback trend use hota hai; `JOB_SEED_KEYWORDS` update karo |

---

## Legal note

Google Trends data publicly available hai. YouTube upload ke liye aap apne channel ke Terms follow karein. Automated content ke liye YouTube policies padh lena useful hai.

## Cloud Run production deployment

See [deployment guide](deploy/README.md). Uploads now default OFF, YouTube defaults private. The original full-run commands require explicit AUTO_UPLOAD=true. --no-upload blocks both platforms. --facebook-only explicitly requests a live Facebook Page Reel. Never commit credentials.
