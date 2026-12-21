"""Make one SVG card for each plant part in every record in plants/."""
import base64, mimetypes, pathlib, textwrap
from xml.sax.saxutils import escape
import yaml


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

    photo = rec.get("photo") or {}
    if photo.get("file"):
        kind = mimetypes.guess_type(photo["file"])[0]
        data = base64.b64encode(pathlib.Path(photo["file"]).read_bytes()).decode()
        picture = (f'<image x="440" y="112" width="164" height="150" href="data:{kind};base64,{data}"/>'
                   + text(440, 278, photo.get("credit", ""), 10, 'fill="#555"'))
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
        "</svg>",
    ]
    return "\n".join(out)


pathlib.Path("cards").mkdir(exist_ok=True)
for path in sorted(pathlib.Path("plants").glob("*.yaml")):
    rec = yaml.safe_load(path.read_text(encoding="utf-8"))
    for part in rec["safety"]:
        slug = f'{part["plant_part"]}-{part.get("preparation") or "unstated"}'.replace(" ", "-")
        target = pathlib.Path("cards") / f'{rec["id"]}-{slug}.svg'
        target.write_text(card(rec, part), encoding="utf-8")
        print("wrote", target)
