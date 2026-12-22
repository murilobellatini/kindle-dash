"""Draw the warning pictures the Kindle shows when something needs Murilo (1072x1448 like the wall picture, plain words).

Run: python make_warnings.py   -> writes src/warn-*.png"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "src"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
BOOK = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SCREENS = {
    "warn-wifi": ("Wi-Fi problem", ["The Kindle cannot reach the", "Wi-Fi.", "", "1. Hold the power button 40 s", "   (the Kindle restarts).", "2. Open Settings, then Wi-Fi.", "3. Connect to the home Wi-Fi.", "4. Start the wall screen again.", "", "Plug it into a wall charger."]),
    "warn-pi": ("Pi not answering", ["Wi-Fi is fine, but the Pi", "does not answer.", "", "Check that the Pi is on.", "", "This screen fixes itself", "when the Pi is back."]),
    "warn-config": ("Setup missing", ["A file this screen needs", "is missing on the Kindle.", "", "Plug the Kindle into the Pi", "and ask Claude to", "reinstall the wall screen."]),
    "warn-battery": ("Please plug me in", ["The battery is low.", "", "Connect the Kindle to a", "wall charger (not a PC).", "", "This screen fixes itself", "when it is charging."]),
}


def draw(name: str, title: str, lines: list[str]) -> None:
    """One grey-scale warning picture."""
    image = Image.new("L", (600, 810), 255)
    pen = ImageDraw.Draw(image)
    pen.rectangle((20, 20, 579, 789), outline=0, width=4)
    pen.text((300, 120), "!", font=ImageFont.truetype(BOLD, 110), fill=0, anchor="mm")
    pen.text((300, 230), title, font=ImageFont.truetype(BOLD, 40), fill=0, anchor="mm")
    body = ImageFont.truetype(BOOK, 28)
    for number, line in enumerate(lines):
        pen.text((300, 310 + number * 42), line, font=body, fill=0, anchor="mm")
    image.resize((1072, 1448), Image.LANCZOS).save(OUT / f"{name}.png")  # drawn small, shown full screen


if __name__ == "__main__":
    for key, (heading, text) in SCREENS.items():
        draw(key, heading, text)
        print("wrote", key)
