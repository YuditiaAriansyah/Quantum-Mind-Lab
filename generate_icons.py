"""
Generate PWA icons for Quantum Mind
"""
from PIL import Image, ImageDraw, ImageFont
import os

def create_icon(size, output_path):
    bg_color = (6, 11, 24)
    primary_color = (99, 102, 241)
    text_color = (255, 255, 255)

    img = Image.new('RGB', (size, size), bg_color)
    draw = ImageDraw.Draw(img)

    center = size // 2
    radius = int(size * 0.4)

    draw.ellipse(
        [center - radius, center - radius, center + radius, center + radius],
        fill=None,
        outline=primary_color,
        width=max(2, size // 40)
    )

    inner_radius = int(size * 0.15)
    draw.ellipse(
        [center - inner_radius, center - inner_radius,
         center + inner_radius, center + inner_radius],
        fill=primary_color
    )

    dot_radius = int(size * 0.06)
    positions = [
        (center, int(size * 0.12)),
        (center, int(size * 0.88)),
        (int(size * 0.12), center),
        (int(size * 0.88), center)
    ]
    for x, y in positions:
        draw.ellipse(
            [x - dot_radius, y - dot_radius, x + dot_radius, y + dot_radius],
            fill=text_color
        )

    font_size = max(16, int(size * 0.25))
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except:
        font = ImageFont.load_default()

    text = "QM"
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    text_x = (size - text_width) // 2
    text_y = (size - text_height) // 2 + int(size * 0.05)

    draw.text((text_x, text_y), text, fill=text_color, font=font)

    img.save(output_path, 'PNG')
    print(f"Created: {output_path}")

base_path = os.path.dirname(os.path.abspath(__file__))
icons_path = os.path.join(base_path, 'web_app', 'static', 'icons')

create_icon(192, os.path.join(icons_path, 'icon-192.png'))
create_icon(512, os.path.join(icons_path, 'icon-512.png'))

print("Icons generated successfully!")