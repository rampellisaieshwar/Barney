# Instagram Reel claim checks

Paste a public Instagram Reel URL into Barney's task box. The worker downloads the video, transcribes its speech with Groq's Whisper model, and uses Tesseract OCR on a frame every five seconds. It sends the transcript, sampled on-screen text, and caption to a language model to extract claims, then compares those claims with web-search snippets and returns source links and uncertainty. Processing can take a few minutes.

OCR and transcription can miss or misread content. Frames between samples, visual context, editing, and video authenticity are not verified. Search snippets are not a substitute for reading source pages, and the verdict is an evidence-based assessment, not proof that the video is real or fake. Private or Instagram-blocked Reels may be inaccessible. Only submit media you are comfortable sending to Groq: audio is sent for transcription, and extracted speech, text, and captions are sent for claim analysis. Analysis can incur Groq usage charges.

## Install dependencies

Install Python requirements in the worker environment:

```bash
cd barney_v2
python -m pip install -r requirements.txt
```

The worker also requires FFmpeg and Tesseract, available on its `PATH`:

- macOS: `brew install ffmpeg tesseract`
- Ubuntu/Debian: `sudo apt-get update && sudo apt-get install -y ffmpeg tesseract-ocr`
- Windows: install FFmpeg and Tesseract for Windows, add their executable directories to `PATH`, and restart PowerShell. For a WSL-hosted worker, use the Ubuntu commands inside WSL instead.
- Docker: the included Dockerfile installs both tools; rebuild the worker image after updating it.

OCR defaults to English. To use additional installed Tesseract language data, set `BARNEY_OCR_LANG`, for example `eng+hin`; install the corresponding Tesseract language packs on the worker first. On macOS Homebrew, additional language data is available with `brew install tesseract-lang`.

Start Redis, API, worker and frontend as usual. The API and worker must use the same Redis instance. The worker host needs the updated code and dependencies, network access to Instagram, Groq and web search, plus `GROQ_API_KEY` in its environment. Restart the worker after updating code or configuration. A local change does not update a remote deployment.

Public Reel availability depends on Instagram and yt-dlp and can change without notice. Downloads are limited to 48 MB and Reels to five minutes; video, extracted audio, and frames are removed from the worker's temporary directory after processing. Audio and OCR are attempted independently, and missing or failed components are reported in the result.
