"""Make one SVG card for each plant part in every record in plants/."""
import base64, io, os, pathlib, textwrap
from xml.sax.saxutils import escape
import segno
import yaml
from PIL import Image, ImageOps


def find_photo(plant_id, plant_part):
    """Photos are named ID__Photographer__Licence.jpg, or ID-part__... for one part."""
    files = sorted(pathlib.Path("photos").glob("*"))
    for key in (f"{plant_id}-{plant_part}", plant_id):
        for f in files:
            bits = f.stem.split("__")
            if f.suffix.lower() in (".jpg", ".jpeg", ".png") and len(bits) == 3 and bits[0] == key:
                return f, f"{bits[1]}, {bits[2]}".replace("_", " ")
    return None, ""


def text(x, y, value, size=14, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" {extra}>{escape(str(value))}</text>'


def card(rec, part):
    tax = rec["taxonomy"]
    name, _, rest = tax["scientific_name"].partition(" (")
    author = "(" + rest if rest else ""
    label = f'{part["plant_part"].capitalize()} · {part.get("preparation") or "preparation not stated"}'
    lines = textwrap.wrap(part.get("summary") or "No safety information recorded.", 52)
    y_status = 290 + 20 * len(lines)
    height = y_status + 90
    reviewed = rec.get("status") == "reviewed"

    photo, credit = find_photo(rec["id"], part["plant_part"])
    if photo:
        img = ImageOps.exif_transpose(Image.open(photo)).convert("RGB")
        img.thumbnail((492, 450))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=82)  # re-saving drops location data from the card
        data = base64.b64encode(buf.getvalue()).decode()
        picture = (f'<image x="440" y="112" width="164" height="150" href="data:image/jpeg;base64,{data}"/>'
                   + text(604, 278, credit, 10, 'text-anchor="end" fill="#555"'))
    else:
        picture = ('<rect x="440" y="112" width="164" height="150" rx="10" fill="#e6e9df"/>'
                   + text(522, 192, "Plant photo", 14, 'text-anchor="middle" fill="#555"'))

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="640" height="{height}" '
        f'viewBox="0 0 640 {height}" font-family="Arial, sans-serif" fill="#222">',
        f'<rect width="640" height="{height}" rx="20" fill="#f7f5ee"/>',
        '<path d="M0 20a20 20 0 0 1 20-20h600a20 20 0 0 1 20 20v70H0z" fill="#1f4d36"/>',
        text(36, 56, "HERB-ID", 30, 'font-weight="bold" fill="#fff"'),
        text(36, 145, rec["id"], 44, 'font-weight="bold" font-family="Courier New, monospace" fill="#1f4d36"'),
        text(36, 190, name, 28, 'font-style="italic"'),
        text(36, 214, f'{author} · {tax["family"]}', 15, 'fill="#555"'),
        picture,
        text(36, 254, label, 20, 'font-weight="bold"'),
        text(36, 278, "Safety", 13, 'fill="#8a4b00" font-weight="bold"'),
    ]
    out += [text(36, 298 + 20 * i, line, 14) for i, line in enumerate(lines)]
    out += [
        text(36, y_status + 16, rec["conservation"].get("status") or "Conservation status not recorded", 14),
        text(36, y_status + 40, "Reviewed" if reviewed else "Draft: not reviewed", 14, 'font-weight="bold"'),
        text(36, y_status + 70, "A reference number, not an approval. Not medical advice.", 12, 'fill="#555"'),
    ]
    repo = os.environ.get("GITHUB_REPOSITORY")  # set automatically by GitHub Actions
    if repo:
        owner, name = repo.split("/")
        url = f'https://{owner.lower()}.github.io/{name}/{rec["id"]}.html'
        qr = segno.make(url).svg_data_uri(scale=4, light="#fff")
        out.append(f'<image x="504" y="{y_status - 30}" width="100" height="100" href="{qr}"/>')
        out.append(text(554, y_status + 84, "Scan for full record", 11, 'text-anchor="middle" fill="#555"'))
    out.append("</svg>")
    return "\n".join(out)


pathlib.Path("cards").mkdir(exist_ok=True)
for path in sorted(pathlib.Path("plants").glob("*.yaml")):
    rec = yaml.safe_load(path.read_text(encoding="utf-8"))
    for part in rec["safety"]:
        slug = f'{part["plant_part"]}-{part.get("preparation") or "unstated"}'.replace(" ", "-")
        target = pathlib.Path("cards") / f'{rec["id"]}-{slug}.svg'
        target.write_text(card(rec, part), encoding="utf-8")
        print("wrote", target)
