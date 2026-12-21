"""Turn every record in plants/ into a plain web page in _site/."""
import pathlib
from html import escape as e
import yaml

HEAD = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link href="https://fonts.googleapis.com/css2?family=Literata:ital,wght@0,400;0,700;1,700&family=Source+Sans+3:wght@400;700&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:#f6f8f3;--ink:#1d2a22;--leaf:#17472f;--head:#17472f;--line:#c9d4c4;--box:#fff;--bark:#9a4a20}}
@media(prefers-color-scheme:dark){{:root{{--bg:#101a14;--ink:#e4ede5;--leaf:#8fd0a8;--head:#0b2c1c;--line:#2f4437;--box:#17251c;--bark:#e59a6c}}}}
body{{margin:0;background:var(--bg);color:var(--ink);font:18px/1.6 "Source Sans 3",system-ui,sans-serif;overflow-wrap:anywhere}}
header{{background:var(--head);color:#fff;padding:1rem}}
header a{{color:#fff;font:700 1.4rem Literata,serif;text-decoration:none;display:block;max-width:44rem;margin:auto}}
main{{max-width:44rem;margin:auto;padding:1rem}}
h1,h2,h3{{font-family:Literata,serif;line-height:1.25}}
h1{{font-size:2.3rem;margin:1.2rem 0 .3rem;color:var(--leaf)}}
h2{{margin-top:2.5rem;border-bottom:3px double var(--line);color:var(--leaf)}}
h3{{font-size:1.1rem;margin:0}}
a{{color:var(--leaf)}}
.entry{{background:var(--box);border:1px solid var(--line);padding:1rem;margin:1rem 0}}
.warn{{border-left:6px solid var(--bark)}}
.note{{border:2px solid var(--bark);padding:.6rem 1rem}}
img{{max-width:100%;height:auto;margin:.5rem 0}}
li{{margin:.6rem 0;font-size:1.15rem}}
</style><body><header><a href="index.html">HERB-ID</a></header><main>"""
NOTE = '<p class="note">Not medical advice. An ID is a reference number, not an approval.</p>'
FUNDING = ("<p><small>Initial and main financier: Ralph Naturals, a herbal products business. "
           "HERB-ID was started by its founder, Joseph.</small></p>")


STUDY = {"lab": "laboratory study", "cell": "test-tube study on cells", "animal": "animal study",
         "human": "human study", "review": "review of human trials"}


def words(value, empty="None recorded"):
    return e(", ".join(value) if value else empty)


def source_list(keys, sources):
    out = []
    for key in keys:
        s = sources.get(key, {})
        link = s.get("link", "")
        cite = e(s.get("citation", key))
        out.append(f'<a href="{e(link)}">{cite}</a>' if link.startswith("https://") else cite)
    return "<p><small>Source: " + "; ".join(out) + "</small></p>"


def page(rec):
    tax = rec["taxonomy"]
    sources = {s["key"]: s for s in rec.get("sources", [])}
    name = tax["scientific_name"]
    out = [HEAD.format(title=e(name)), '<p><a href="index.html">All plants</a></p>',
           f"<h1><i>{e(name)}</i></h1>",
           f'<p>{e(rec["id"])} · Family: {e(tax["family"])}</p>',
           f'<p><b>{"Reviewed" if rec.get("status") == "reviewed" else "Draft: not yet reviewed"}</b></p>', NOTE,
           f'<p>Conservation: {e(rec["conservation"].get("status") or "Not recorded")}</p>']
    local = rec.get("local_names") or []
    if local:
        out.append("<p>Local names: " + e(", ".join(f'{n["name"]} ({n["language"]})' for n in local)) + "</p>")
    if rec.get("about"):
        out.append("<h2>About the plant</h2>")
        out += [f"<p><b>{e(k)}:</b> {e(v)}</p>" for k, v in rec["about"].items()]
        out.append(source_list(rec.get("about_sources", []), sources))
    out.append("<h2>Safety</h2><p>A part not listed here has no information. That does not mean it is safe.</p>")
    for s in rec.get("safety", []):
        out += ['<div class="entry warn">' if s.get("known_toxicity") else '<div class="entry">',
                f'<h3>{e(s["plant_part"].capitalize())} ({e(s.get("preparation") or "preparation not stated")})</h3>',
                f'<p>{e(s.get("summary") or "Not recorded")}</p>',
                f'<p>Toxicity: {words(s.get("known_toxicity"))}<br>Interactions: {words(s.get("interactions"))}'
                f'<br>Cautions: {words(s.get("cautions"))}</p>',
                source_list(s.get("sources", []), sources), "</div>"]
    out.append("<h2>Research</h2>")
    for r in rec.get("research", []):
        out += ['<div class="entry">', f'<h3>{e(r.get("plant_part", "").capitalize())} ({e(r.get("preparation") or "preparation not stated")})</h3>',
                f'<p><small>{e(STUDY.get(r.get("study_type"), "study type not stated").capitalize())}</small></p>',
                f'<p>{e(r["finding"])}</p>', source_list([r["source"]], sources), "</div>"]
    images = sorted(pathlib.Path("cards").glob(f'{rec["id"]}-*.svg'))
    if images:
        out.append("<h2>ID cards</h2>")
        for img in images:
            (site / img.name).write_bytes(img.read_bytes())
            out.append(f'<img src="{e(img.name)}" alt="ID card for {e(img.stem)}">')
    out.append(FUNDING)
    return "\n".join(out)


site = pathlib.Path("_site")
site.mkdir(exist_ok=True)
index = [HEAD.format(title="HERB-ID"), "<h1>HERB-ID</h1><p>Kenyan medicinal plant records.</p>", NOTE, "<ul>"]
for path in sorted(pathlib.Path("plants").glob("*.yaml")):
    rec = yaml.safe_load(path.read_text(encoding="utf-8"))
    (site / f'{rec["id"]}.html').write_text(page(rec), encoding="utf-8")
    index.append(f'<li><a href="{e(rec["id"])}.html"><i>{e(rec["taxonomy"]["scientific_name"])}</i></a> ({e(rec["id"])})</li>')
index += ["</ul>", FUNDING]
(site / "index.html").write_text("\n".join(index), encoding="utf-8")
