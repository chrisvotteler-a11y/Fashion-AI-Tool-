import os
import base64
import json
import requests
from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024  # 32MB max

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def image_to_base64(file_path):
    with open(file_path, "rb") as f:
        data = f.read()
    ext = file_path.rsplit(".", 1)[1].lower()
    mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png",
            "gif": "image/gif", "webp": "image/webp"}.get(ext, "image/jpeg")
    return base64.standard_b64encode(data).decode("utf-8"), mime


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate():
    if not ANTHROPIC_API_KEY:
        return jsonify({"error": "ANTHROPIC_API_KEY not set on server."}), 500

    notes = request.form.get("notes", "")
    budget = request.form.get("budget", "Higher-end ($150–$300/item)")
    gender = request.form.get("gender", "Men's fashion")
    age = request.form.get("age", "33")

    saved_paths = []

    instagram_files = request.files.getlist("instagram_photos")
    closet_files = request.files.getlist("closet_photos")

    for f in instagram_files + closet_files:
        if f and f.filename and allowed_file(f.filename):
            filename = secure_filename(f.filename)
            path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            f.save(path)
            saved_paths.append((path, "instagram" if f in instagram_files else "closet"))

    # Build content blocks
    content = []

    # System prompt as first user message
    system_text = f"""You are an expert personal stylist. Analyze the provided photos and generate a personalized outfit guide.

User profile:
- Gender: {gender}
- Age: {age}
- Budget per item: {budget}
- Additional notes: {notes if notes else 'None'}

Instructions:
1. Analyze any Instagram photos to understand current style, aesthetic, fit preferences, and existing pieces
2. Analyze any closet photos to catalog owned items (tops, bottoms, shoes, accessories)
3. Generate exactly 6 outfit combinations that:
   - Build on their existing style but elevate it with 2026 trends
   - Mix owned pieces with recommended new purchases
   - Are age-appropriate and match the budget
   - Cover different occasions (evening out, smart casual, casual day, weekend)

Respond ONLY with a valid JSON object in this exact structure (no markdown, no explanation):
{{
  "style_profile": "2-3 sentence summary of their current aesthetic",
  "key_upgrades": ["upgrade 1", "upgrade 2", "upgrade 3"],
  "outfits": [
    {{
      "id": 1,
      "name": "Outfit Name",
      "occasion": "evening|smart|casual|weekend",
      "vibe": "Short vibe description",
      "style_tip": "Specific styling tip",
      "items": [
        {{
          "category": "Top|Bottom|Shoes|Layer|Accessories",
          "name": "Item name",
          "detail": "Brand suggestion or 'You own this'",
          "owned": true,
          "price": "$XXX or empty string if owned",
          "link": "https://... or empty string"
        }}
      ]
    }}
  ]
}}"""

    content.append({"type": "text", "text": system_text})

    # Add images
    ig_added = 0
    closet_added = 0
    for path, photo_type in saved_paths:
        try:
            b64, mime = image_to_base64(path)
            label = f"Instagram style photo #{ig_added+1}" if photo_type == "instagram" else f"Closet photo #{closet_added+1}"
            content.append({"type": "text", "text": f"[{label}]"})
            content.append({"type": "image", "source": {"type": "base64", "media_type": mime, "data": b64}})
            if photo_type == "instagram":
                ig_added += 1
            else:
                closet_added += 1
        except Exception as e:
            print(f"Error processing image {path}: {e}")

    if ig_added == 0 and closet_added == 0:
        content.append({"type": "text", "text": "No photos were provided. Generate outfit recommendations based on the user profile and notes alone, using common smart-casual men's wardrobe items."})

    payload = {
        "model": "claude-opus-4-5",
        "max_tokens": 4000,
        "messages": [{"role": "user", "content": content}]
    }

    headers = {
        "x-api-key": ANTHROPIC_API_KEY,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json"
    }

    try:
        resp = requests.post(ANTHROPIC_API_URL, json=payload, headers=headers, timeout=120)
        resp.raise_for_status()
        data = resp.json()
        raw = data["content"][0]["text"].strip()

        # Strip markdown fences if present
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1]
            if raw.endswith("```"):
                raw = raw.rsplit("```", 1)[0]

        result = json.loads(raw)
        return jsonify({"success": True, "data": result})

    except requests.exceptions.Timeout:
        return jsonify({"error": "Request timed out. Try with fewer photos."}), 504
    except requests.exceptions.HTTPError as e:
        return jsonify({"error": f"API error: {e.response.status_code} — {e.response.text}"}), 502
    except json.JSONDecodeError as e:
        return jsonify({"error": f"Failed to parse AI response as JSON: {str(e)}", "raw": raw[:500]}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        for path, _ in saved_paths:
            try:
                os.remove(path)
            except Exception:
                pass


if __name__ == "__main__":
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
