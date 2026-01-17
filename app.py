import os
import json
import random
import time
import requests
import glob
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_from_directory
from database import db, PortraitSettings, GeneratedImage, OptionItem

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///mrportrait.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize DB
db.init_app(app)

COMFYUI_API = "http://127.0.0.1:8188"
PROJECT_ROOT = Path(__file__).parent.absolute()
OUTPUT_DIR = PROJECT_ROOT / "OUTPUT"
TEMPLATE_FILE = PROJECT_ROOT / "portrait.json"

# Ensure output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

with app.app_context():
    db.create_all()
    categories = [row[0] for row in db.session.query(OptionItem.category).distinct().all()]
    for category in categories:
        has_default = OptionItem.query.filter_by(category=category, is_default=True).count() > 0
        if not has_default:
            first_item = OptionItem.query.filter_by(category=category).order_by(OptionItem.id.asc()).first()
            if first_item:
                first_item.is_default = True
    db.session.commit()

def get_latest_image():
    """Find the most recently created image in the output directory."""
    list_of_files = glob.glob(str(OUTPUT_DIR / "*.png")) 
    if not list_of_files:
        return None
    latest_file = max(list_of_files, key=os.path.getctime)
    return os.path.basename(latest_file)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/output/<filename>')
def serve_image(filename):
    return send_from_directory(OUTPUT_DIR, filename)

@app.route('/api/generate', methods=['POST'])
def generate():
    data = request.json
    
    # 1. Construct Prompt
    # "A portrait of a [age] [ethnicity] [gender] with [hair_color] hair and [eye_color] eyes, [skin_color] skin. [style] style. [lighting] lighting."
    components = []
    
    if data.get('age') or data.get('ethnicity') or data.get('gender'):
        part = "A portrait of a"
        if data.get('age'): part += f" {data['age']}"
        if data.get('ethnicity'): part += f" {data['ethnicity']}"
        if data.get('gender'): part += f" {data['gender']}"
        components.append(part)
    
    details = []
    if data.get('hair_color'): details.append(f"{data['hair_color']} hair")
    if data.get('eye_color'): details.append(f"{data['eye_color']} eyes")
    if data.get('skin_color'): details.append(f"{data['skin_color']} skin")
    
    if details:
        components.append("with " + " and ".join(details))
        
    if data.get('style'): components.append(f". {data['style']} style")
    if data.get('lighting'): components.append(f". {data['lighting']} lighting")
    
    prompt_text = " ".join(components) + "."
    
    # 2. Prepare JSON
    try:
        with open(TEMPLATE_FILE, 'r', encoding='utf-8') as f:
            workflow = json.load(f)
    except FileNotFoundError:
        return jsonify({"error": "portrait.json not found"}), 500

    seed = random.randint(1, 9999999999)
    
    # Recursive replacement function
    def replace_placeholders(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                obj[k] = replace_placeholders(v)
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                obj[i] = replace_placeholders(item)
        elif isinstance(obj, str):
            if "#TEXT#" in obj:
                obj = obj.replace("#TEXT#", prompt_text)
            if "1234567890" in obj: # Although often passed as int, check str just in case
                obj = obj.replace("1234567890", str(seed))
        elif isinstance(obj, int):
            if obj == 1234567890:
                obj = seed
        return obj

    workflow = replace_placeholders(workflow)

    # 3. Call ComfyUI
    try:
        response = requests.post(f"{COMFYUI_API}/prompt", json={"prompt": workflow})
        response.raise_for_status()
        result = response.json()
        prompt_id = result.get('prompt_id')
    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"Failed to connect to ComfyUI: {str(e)}"}), 502

    # 4. Wait for completion (Simple polling implementation)
    # In a real async app we wouldn't block, but for this local tool, blocking is okay-ish, or we let client poll.
    # Let's let the client poll for status or just wait.
    # To keep it simple per "MakeReels.py", we will wait here (up to a limit) or return prompt_id.
    # The PROMPT requested "Call an API...".
    # I'll return the prompt_id and let the client side poll a status endpoint, 
    # OR helper function to wait.
    
    return jsonify({
        "status": "queued",
        "prompt_id": prompt_id,
        "prompt_text": prompt_text,
        "seed": seed
    })

@app.route('/api/history/<prompt_id>', methods=['GET'])
def check_history(prompt_id):
    # Check ComfyUI history for this prompt_id
    try:
        response = requests.get(f"{COMFYUI_API}/history/{prompt_id}")
        if response.status_code == 200:
            history = response.json()
            if prompt_id in history:
                # Task is done.
                # Find output images.
                outputs = history[prompt_id].get('outputs', {})
                # We expect the outputs to contain the file info.
                # If we used a standard SaveImage node, it should be there.
                # In portrait.json, the SaveImage node is "9".
                images = []
                if '9' in outputs and 'images' in outputs['9']:
                    for img in outputs['9']['images']:
                        # ComfyUI returns filename, subfolder, type
                        # We need to construct the local path or URL.
                        # Since we mapped OUTPUT dir, we can just grab filename.
                        # Note: filenames might be prefixed with "MRPortrait\OUTPUT\" if that was in the prefix input?
                        # In portrait.json: "inputs": {"filename_prefix": "MRPortrait\\OUTPUT\\IMG_"}
                        # ComfyUI usually strips the folder part for the 'filename' field in history, but saves it in that folder.
                        images.append(img['filename'])
                
                # If we found images, save to DB and return
                if images:
                    # Save to DB
                    # We need to retrieve settings... for now just save simplified
                    return jsonify({"status": "completed", "images": images})
        
        # If not in history, check queue
        q_response = requests.get(f"{COMFYUI_API}/queue")
        if q_response.status_code == 200:
            queue = q_response.json()
            # check pending or running
            # prompt_id is string
            # queue data structure: { queue_running: [...], queue_pending: [...] } where items are [number, prompt_id, ...]
            # running: [[id, prompt_id, ...], ...]
            for item in queue.get('queue_running', []):
                if item[1] == prompt_id:
                     return jsonify({"status": "running"})
            for item in queue.get('queue_pending', []):
                if item[1] == prompt_id:
                     return jsonify({"status": "pending"})
                     
    except Exception as e:
        return jsonify({"error": str(e)}), 500
        
    return jsonify({"status": "unknown"})

@app.route('/api/save_settings', methods=['POST'])
def save_settings():
    data = request.json
    new_setting = PortraitSettings(
        name=data.get('name', 'Untitled'),
        gender=data.get('gender'),
        age=data.get('age'),
        ethnicity=data.get('ethnicity'),
        hair_color=data.get('hair_color'),
        eye_color=data.get('eye_color'),
        skin_color=data.get('skin_color'),
        style=data.get('style'),
        lighting=data.get('lighting')
    )
    db.session.add(new_setting)
    db.session.commit()
    return jsonify({"success": True, "id": new_setting.id})

@app.route('/api/presets', methods=['GET'])
def get_presets():
    presets = PortraitSettings.query.order_by(PortraitSettings.created_at.desc()).all()
    return jsonify([p.to_dict() for p in presets])

@app.route('/api/options', methods=['GET'])
def get_all_options():
    options = OptionItem.query.all()
    # Group by category
    grouped = {}
    for opt in options:
        if opt.category not in grouped:
            grouped[opt.category] = []
        grouped[opt.category].append(opt.to_dict())
    return jsonify(grouped)

@app.route('/api/options/<category>', methods=['GET'])
def get_options_by_category(category):
    options = OptionItem.query.filter_by(category=category).all()
    return jsonify([opt.to_dict() for opt in options])

@app.route('/api/options', methods=['POST'])
def add_option():
    data = request.json
    if not data.get('category') or not data.get('label') or not data.get('value'):
        return jsonify({"error": "Missing fields"}), 400
    
    # If this is the first option in category, make it default? Or allow manual.
    # User requested: "set also the default of each value in the setup"
    has_default = OptionItem.query.filter_by(category=data['category'], is_default=True).count() > 0
    
    new_opt = OptionItem(
        category=data['category'],
        label=data['label'],
        value=data['value'],
        is_default=data.get('is_default', False) or not has_default
    )
    
    if new_opt.is_default:
        # Unset others
        OptionItem.query.filter_by(category=new_opt.category).update({'is_default': False})
        
    db.session.add(new_opt)
    db.session.commit()
    return jsonify(new_opt.to_dict())

@app.route('/api/options/<int:id>/set_default', methods=['POST'])
def set_option_default(id):
    opt = OptionItem.query.get_or_404(id)
    
    # Unset all in this category
    OptionItem.query.filter_by(category=opt.category).update({'is_default': False})
    
    # Set this one
    opt.is_default = True
    db.session.commit()
    return jsonify(opt.to_dict())

@app.route('/api/options/<int:id>', methods=['PUT'])
def update_option(id):
    data = request.json
    opt = OptionItem.query.get_or_404(id)
    
    if data.get('label'): opt.label = data['label']
    if data.get('value'): opt.value = data['value']
    # category usually shouldn't change, but allow it if needed
    if data.get('category'): opt.category = data['category']
    
    db.session.commit()
    return jsonify(opt.to_dict())

@app.route('/api/options/<int:id>', methods=['DELETE'])
def delete_option(id):
    opt = OptionItem.query.get_or_404(id)
    db.session.delete(opt)
    db.session.commit()
    return jsonify({"success": True})

if __name__ == '__main__':
    app.run(debug=True, port=8916)
