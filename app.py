import os
import uuid
from dotenv import load_dotenv
from flask import Flask, request, jsonify, render_template
from werkzeug.utils import secure_filename
from openai import OpenAI

# Load environment variables
load_dotenv()

# OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

app = Flask(__name__)

# Upload configuration
UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "pdf"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Create uploads folder if not exists
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# Store conversation
conversation_text = ""

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/")
def home():
    return render_template("index.html")

# ---------------- TEXT CHAT ----------------
@app.route("/chat", methods=["POST"])
def chat():
    global conversation_text

    user_msg = request.json.get("message", "").strip()
    if not user_msg:
        return jsonify({"reply": "Please type a message or upload a file."})

    prompt = f"""
You are an insurance FNOL assistant.
Ask ONE question at a time to collect claim details:
- Type of loss
- Date of incident
- Location
- Description of damage
- Injuries

Conversation so far:
{conversation_text}

User: {user_msg}
Assistant:
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    reply = response.choices[0].message.content.strip()
    conversation_text += f"\nUser: {user_msg}\nAssistant: {reply}"

    return jsonify({"reply": reply})

# ---------------- UPLOAD & ASSIST ----------------
@app.route("/assist-from-file", methods=["POST"])
def assist_from_file():
    global conversation_text

    file = request.files.get("file")
    if not file or not allowed_file(file.filename):
        return jsonify({"reply": "Please upload a valid image or PDF."}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    prompt = f"""
You are an insurance FNOL assistant.

The user could not type comfortably and uploaded a file instead.

File name: {filename}

Your task:
1. Acknowledge the uploaded file
2. Assume it is related to an insurance accident or loss
3. Infer basic context if possible
4. Ask the NEXT FNOL question (ONLY ONE question)

Conversation so far:
{conversation_text}

Assistant:
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    reply = response.choices[0].message.content.strip()
    conversation_text += f"\n[File Uploaded: {filename}]\nAssistant: {reply}"

    return jsonify({"reply": reply})

# ---------------- CLAIM SUMMARY ----------------
@app.route("/summary")
def summary():
    claim_id = str(uuid.uuid4())[:8]

    prompt = f"""
Create a professional insurance claim summary.
Mention that both user input and uploaded files were used.

Conversation:
{conversation_text}
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return jsonify({
        "claim_id": claim_id,
        "summary": response.choices[0].message.content
    })

if __name__ == "__main__":
    app.run(debug=True)
