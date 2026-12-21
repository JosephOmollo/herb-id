"""Turn every record in plants/ into a plain web page in _site/."""
import pathlib
from html import escape as e
import yaml

HEAD = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><style>
:root{{color-scheme:light dark}}
body{{font:17px/1.6 system-ui,sans-serif;max-width:40rem;margin:auto;padding:1rem;overflow-wrap:anywhere}}
.note{{border-left:4px solid #c27c00;padding-left:.8rem}}
</style><body>"""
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
        out += [f'<h3>{e(s["plant_part"].capitalize())} ({e(s.get("preparation") or "preparation not stated")})</h3>',
                f'<p>{e(s.get("summary") or "Not recorded")}</p>',
                f'<p>Toxicity: {words(s.get("known_toxicity"))}<br>Interactions: {words(s.get("interactions"))}'
                f'<br>Cautions: {words(s.get("cautions"))}</p>',
                source_list(s.get("sources", []), sources)]
    out.append("<h2>Research</h2>")
    for r in rec.get("research", []):
        out += [f'<h3>{e(r.get("plant_part", "").capitalize())} ({e(STUDY.get(r.get("study_type"), "study type not stated"))})</h3>',
                f'<p>{e(r["finding"])}</p>', source_list([r["source"]], sources)]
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
