import os
import shutil
from flask import Flask, request, jsonify, render_template_string, send_from_path
from gradio_client import Client

app = Flask(__name__)

# Create a safe local folder inside the cloud container to cache our video files
OUTPUT_DIR = "static_videos"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Read the HTML interface template file dynamically from local storage
with open("index.html", "r") as f:
    HTML_PAGE = f.read()

@app.route('/')
def home():
    return render_template_string(HTML_PAGE)

@app.route('/generate', methods=['POST'])
def generate_video():
    data = request.json
    user_prompt = data.get("prompt", "")
    selected_model = data.get("model", "wan") # Read the model chosen by the user

    if not user_prompt:
        return jsonify({"error": "Prompt description cannot be blank"}), 400

    try:
        # TARGET MODEL ROUTING: Bypasses paid walls by tapping free backend Spaces
        if selected_model == "wan":
            # API targeting the high-speed Wan 2.6 Text-to-Video implementation pipeline
            client = Client("multimodalart/wan2-1-fast") 
            result = client.predict(
                prompt=user_prompt,
                api_name="/text_to_video"
            )
        else:
            # Fallback API targeting the real-time LTX-Video generation engine
            client = Client("smartdigitalnetworks/LTX-Video-Fast")
            result = client.predict(
                prompt=user_prompt,
                negative_prompt="low quality, blurry, static",
                frame_rate=24,
                api_name="/generate_video"
            )

        # UNPACKING FILE PATHS: Safely unwrap whatever formatting Gradio returns
        video_source_path = None
        if isinstance(result, list) and len(result) > 0:
            video_source_path = result[0]
        elif isinstance(result, dict) and "video" in result:
            video_source_path = result["video"]
        elif isinstance(result, str):
            video_source_path = result

        if not video_source_path:
            return jsonify({"error": "Cloud engine failed to return a readable media stream."}), 500

        # PERSISTENT CACHING: Move the temporary clip into our website's public folder
        filename = os.path.basename(video_source_path)
        if not filename.endswith('.mp4'):
            filename += '.mp4'
            
        local_destination = os.path.join(OUTPUT_DIR, filename)
        shutil.copy(video_source_path, local_destination)

        # Send back the safe, clean URL route pointing to our own website server assets
        return jsonify({"video_url": f"/videos/{filename}"})

    except Exception as e:
        return jsonify({"error": f"The public AI server is congested. Please re-try: {str(e)}"}), 500

# Safe routing utility to serve out raw video files back to client browsers
@app.route('/videos/<filename>')
def serve_video(filename):
    return send_from_path(OUTPUT_DIR, filename)

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)