import os
import glob
import json

def load_themes():
    themes = {}
    theme_files = glob.glob('themes/*.json')
    for tf in theme_files:
        try:
            with open(tf, 'r') as f:
                data = json.load(f)
                # filename without extension is the ID
                theme_id = os.path.splitext(os.path.basename(tf))[0]
                themes[theme_id] = data
        except Exception as e:
            print(f"Error loading theme {tf}: {e}")
    return themes

def parse_filename(filename, theme_ids):
    # format: {city}_{theme}_{YYYYMMDD}_{HHMMSS}.png
    name = os.path.splitext(filename)[0]
    parts = name.split('_')

    if len(parts) < 4:
        return None

    # timestamp is last 2 parts
    # date = parts[-2]
    # time = parts[-1]

    # base string without timestamp
    base = "_".join(parts[:-2])

    # Find theme
    found_theme = None
    city_name = None

    # Sort themes by length descending to match longest possible theme name first
    # (e.g. if we have 'blue' and 'deep_blue', we want 'deep_blue')
    sorted_themes = sorted(theme_ids, key=len, reverse=True)

    for theme in sorted_themes:
        if base.endswith("_" + theme):
            found_theme = theme
            city_name = base[:-len(theme)-1] # remove _theme
            break

    if not found_theme:
        # Fallback: assume theme is just the last part before date?
        # But we want to match valid themes.
        # If no match, maybe list as "Unknown" or guess
        # Let's try to just take the last part
        found_theme = parts[-3]
        city_name = "_".join(parts[:-3])

    # Clean city name (replace _ with space and title case)
    city_display = city_name.replace('_', ' ').title() if city_name else "Unknown"

    return {
        'filename': filename,
        'city': city_display,
        'theme': found_theme,
        'raw_theme': found_theme # to look up in themes dict
    }

def generate_html():
    themes = load_themes()
    theme_ids = list(themes.keys())

    posters = []
    files = glob.glob('posters/*.png')
    files.sort(key=os.path.getmtime, reverse=True) # Newest first

    for f in files:
        basename = os.path.basename(f)
        info = parse_filename(basename, theme_ids)
        if info:
            info['theme_data'] = themes.get(info['theme'], {})
            posters.append(info)

    # Get unique cities and themes for filters
    cities = sorted(list(set(p['city'] for p in posters)))
    used_themes = sorted(list(set(p['theme'] for p in posters)))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>City Map Posters Gallery</title>
    <style>
        :root {{
            --bg-color: #1a1a1a;
            --text-color: #f0f0f0;
            --card-bg: #2a2a2a;
            --accent: #3498db;
        }}

        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: var(--bg-color);
            color: var(--text-color);
            margin: 0;
            padding: 20px;
        }}

        header {{
            text-align: center;
            margin-bottom: 30px;
            padding: 20px;
        }}

        h1 {{
            margin: 0;
            font-weight: 300;
            letter-spacing: 2px;
            text-transform: uppercase;
        }}

        .controls {{
            display: flex;
            justify-content: center;
            gap: 15px;
            margin-top: 20px;
            flex-wrap: wrap;
        }}

        select {{
            padding: 8px 15px;
            border-radius: 5px;
            border: 1px solid #444;
            background-color: #333;
            color: #fff;
            font-size: 14px;
        }}

        .gallery {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
            gap: 30px;
            padding: 20px;
            max-width: 1600px;
            margin: 0 auto;
        }}

        .card {{
            background-color: var(--card-bg);
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 4px 15px rgba(0,0,0,0.3);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
            opacity: 0;
            animation: fadeIn 0.5s forwards;
        }}

        .card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 10px 25px rgba(0,0,0,0.5);
        }}

        .card-img-container {{
            width: 100%;
            height: 400px;
            overflow: hidden;
            display: flex;
            align-items: center;
            justify-content: center;
            background-color: #000;
            cursor: pointer;
        }}

        .card-img {{
            max-width: 100%;
            max-height: 100%;
            object-fit: contain;
            transition: transform 0.5s ease;
        }}

        .card:hover .card-img {{
            transform: scale(1.05);
        }}

        .card-info {{
            padding: 15px;
        }}

        .city-name {{
            font-size: 1.2rem;
            font-weight: 600;
            margin-bottom: 5px;
        }}

        .theme-name {{
            font-size: 0.9rem;
            color: #aaa;
            display: flex;
            align-items: center;
            gap: 8px;
        }}

        .color-dot {{
            width: 12px;
            height: 12px;
            border-radius: 50%;
            display: inline-block;
            border: 1px solid rgba(255,255,255,0.2);
        }}

        .modal {{
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0,0,0,0.9);
            justify-content: center;
            align-items: center;
            opacity: 0;
            transition: opacity 0.3s;
        }}

        .modal.show {{
            display: flex;
            opacity: 1;
        }}

        .modal-content {{
            max-width: 90%;
            max-height: 90%;
            object-fit: contain;
        }}

        .close {{
            position: absolute;
            top: 20px;
            right: 30px;
            color: #f1f1f1;
            font-size: 40px;
            font-weight: bold;
            cursor: pointer;
            transition: 0.3s;
        }}

        .close:hover {{
            color: #bbb;
        }}

        @keyframes fadeIn {{
            to {{ opacity: 1; }}
        }}

        footer {{
            text-align: center;
            padding: 40px;
            color: #666;
            font-size: 0.8rem;
        }}

        a {{ color: var(--accent); text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}

    </style>
</head>
<body>

<header>
    <h1>City Map Posters</h1>
    <div class="controls">
        <select id="cityFilter">
            <option value="all">All Cities</option>
            {''.join(f'<option value="{c}">{c}</option>' for c in cities)}
        </select>
        <select id="themeFilter">
            <option value="all">All Themes</option>
            {''.join(f'<option value="{t}">{t.replace("_", " ").title()}</option>' for t in used_themes)}
        </select>
    </div>
</header>

<div class="gallery" id="gallery">
"""

    for i, p in enumerate(posters):
        theme_color = p['theme_data'].get('text', '#fff')
        bg_color = p['theme_data'].get('bg', '#000')
        # Use background color for the dot? Or gradient color?
        dot_color = p['theme_data'].get('gradient_color', theme_color)

        html += f"""
    <div class="card" data-city="{p['city']}" data-theme="{p['theme']}" style="animation-delay: {i * 0.05}s">
        <div class="card-img-container" onclick="openModal('posters/{os.path.basename(p['filename'])}')">
            <img src="posters/{os.path.basename(p['filename'])}" alt="{p['city']} - {p['theme']}" class="card-img" loading="lazy">
        </div>
        <div class="card-info">
            <div class="city-name">{p['city']}</div>
            <div class="theme-name">
                <span class="color-dot" style="background-color: {dot_color};"></span>
                {p['theme'].replace('_', ' ').title()}
            </div>
        </div>
    </div>"""

    html += """
</div>

<div id="imageModal" class="modal">
    <span class="close" onclick="closeModal()">&times;</span>
    <img class="modal-content" id="modalImg">
</div>

<footer>
    Generated by <a href="https://github.com/yourusername/city-map-poster">City Map Poster Generator</a>
</footer>

<script>
    const cityFilter = document.getElementById('cityFilter');
    const themeFilter = document.getElementById('themeFilter');
    const cards = document.querySelectorAll('.card');

    function filterGallery() {
        const city = cityFilter.value;
        const theme = themeFilter.value;

        cards.forEach(card => {
            const cardCity = card.getAttribute('data-city');
            const cardTheme = card.getAttribute('data-theme');

            const cityMatch = city === 'all' || cardCity === city;
            const themeMatch = theme === 'all' || cardTheme === theme;

            if (cityMatch && themeMatch) {
                card.style.display = 'block';
            } else {
                card.style.display = 'none';
            }
        });
    }

    cityFilter.addEventListener('change', filterGallery);
    themeFilter.addEventListener('change', filterGallery);

    // Modal
    const modal = document.getElementById("imageModal");
    const modalImg = document.getElementById("modalImg");

    function openModal(src) {
        modal.classList.add('show');
        modalImg.src = src;
        document.body.style.overflow = 'hidden'; // Prevent scrolling
    }

    function closeModal() {
        modal.classList.remove('show');
        document.body.style.overflow = 'auto';
    }

    modal.onclick = function(e) {
        if (e.target === modal) {
            closeModal();
        }
    }

    document.addEventListener('keydown', function(e) {
        if (e.key === "Escape") {
            closeModal();
        }
    });
</script>

</body>
</html>
"""

    with open('gallery.html', 'w') as f:
        f.write(html)

    print(f"Generated gallery.html with {len(posters)} posters.")

if __name__ == "__main__":
    generate_html()
