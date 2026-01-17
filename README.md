# MR Portrait Generator 🎨

Create stunning AI portraits with structured options and a ComfyUI workflow. Pick gender, age, ethnicity, hair/eye/skin color, style, and lighting, then generate consistent portraits with a single click. ✨

## What this is ✅
- A Flask app that builds a clean portrait prompt from dropdown options.
- A ComfyUI workflow (`portrait.json`) that receives the prompt and generates images.
- A simple UI to save presets and manage option defaults.

## How it works ⚙️
1. You select options in the UI (gender, age, style, etc.).
2. The app assembles a prompt like:  
   “A portrait of a young adult asian woman with black hair and hazel eyes…”  
3. The prompt is injected into `portrait.json` and sent to ComfyUI.
4. ComfyUI renders and saves the image into `OUTPUT/`.

## Features 💡
- Preset saving for quick re-runs
- Default values per category
- Option management UI (add/delete/set default)
- ComfyUI API integration

## Example results 🖼️
Below are example outputs from the `OUTPUT/` folder:

![Result 1](OUTPUT/IMG__00005_.png)
![Result 2](OUTPUT/IMG__00008_.png)
![Result 3](OUTPUT/IMG__00012_.png)

## Quick start 🚀
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Seed the database (creates options + defaults):
   ```bash
   python populate_db.py
   ```
3. Run the app:
   ```bash
   python app.py
   ```
4. Open in your browser:
   ```
   http://127.0.0.1:8916
   ```

## Notes 📝
- ComfyUI must be running at `http://127.0.0.1:8188`.
- Generated images are saved to `OUTPUT/`.

Enjoy creating portraits! 🔥
