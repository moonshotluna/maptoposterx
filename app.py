import os
import subprocess
import re
from flask import Flask, render_template, request, jsonify, send_from_directory

app = Flask(__name__)

THEMES_DIR = "themes"
POSTERS_DIR = "posters"

def get_themes():
    themes = []
    if os.path.exists(THEMES_DIR):
        for file in sorted(os.listdir(THEMES_DIR)):
            if file.endswith('.json'):
                themes.append(file[:-5])
    return themes

@app.route('/')
def index():
    themes = get_themes()
    return render_template('index.html', themes=themes)

@app.route('/generate', methods=['POST'])
def generate():
    data = request.json
    city = data.get('city')
    country = data.get('country')
    theme = data.get('theme', 'feature_based')
    distance = data.get('distance', 29000)

    if not city or not country:
        return jsonify({'error': 'City and Country are required'}), 400

    # Call the script
    cmd = [
        "python", "create_map_poster.py",
        "--city", city,
        "--country", country,
        "--theme", theme,
        "--distance", str(distance)
    ]

    try:
        # Run the script and capture output to find the generated filename
        print(f"Running command: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        output = result.stdout

        # Extract filename from output
        # The script prints: "✓ Done! Poster saved as posters/..."
        # We look for the pattern "posters/" followed by the filename
        match = re.search(r'posters[/\\](.+\.png)', output)

        if match:
            filename = match.group(1)
            # Clean up any trailing characters if regex matched too much (unlikely with .png)
            filename = filename.strip()
            return jsonify({'success': True, 'image_url': f'/posters/{filename}'})
        else:
            # Fallback: check the posters directory for the most recent file matching the pattern
            # This is a backup in case the regex fails
            return jsonify({'error': 'Could not determine output filename', 'output': output}), 500

    except subprocess.CalledProcessError as e:
        return jsonify({'error': 'Script execution failed', 'stderr': e.stderr, 'stdout': e.stdout}), 500

@app.route('/posters/<path:filename>')
def serve_poster(filename):
    return send_from_directory(POSTERS_DIR, filename)

if __name__ == '__main__':
    if not os.path.exists(POSTERS_DIR):
        os.makedirs(POSTERS_DIR)
    app.run(debug=True, port=5000)
