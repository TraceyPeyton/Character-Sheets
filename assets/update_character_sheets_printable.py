from __future__ import annotations

import html
import re
from pathlib import Path


HERE = Path(__file__).resolve().parent
SOURCE = HERE / "Rebecca_and_the_Rats_of_Bangor_Character_Compendium.md"
TARGET = HERE / "Character_Sheets_Printable.html"


def inline_md(text: str) -> str:
    text = html.escape(text.strip(), quote=True)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    text = text.replace(" — ", " &mdash; ")
    text = text.replace("–", "&ndash;")
    text = text.replace("·", "&middot;")
    return text


def split_sections(markdown: str) -> list[dict[str, object]]:
    chunks = re.split(r"(?m)^## ", markdown)
    sections: list[dict[str, object]] = []
    for chunk in chunks[1:]:
        title, _, body = chunk.partition("\n")
        title = title.strip()
        if title.startswith("Rebecca and"):
            continue
        if title == "":
            continue
        body = body.strip()
        if title.startswith("The "):
            sort_title = title
        else:
            sort_title = title
        sections.append(parse_section(sort_title, body))
    return sections


def parse_markdown_table(lines: list[str], start: int) -> tuple[list[list[str]], int]:
    rows: list[list[str]] = []
    idx = start
    while idx < len(lines):
        line = lines[idx].strip()
        if not (line.startswith("|") and line.endswith("|")):
            break
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if not all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in cells):
            rows.append(cells)
        idx += 1
    return rows, idx


def parse_section(title: str, body: str) -> dict[str, object]:
    record: dict[str, object] = {
        "title": title,
        "subtitle": "",
        "bio": "",
        "meta": {},
        "abilities": [],
        "core": "",
        "saves": "",
        "skills": "",
        "languages": "",
        "senses": "",
        "damage": "",
        "conditions": "",
        "features": [],
        "legendary": [],
        "lair": [],
        "weakness": "",
        "equipment": "",
        "personality": "",
        "ideal": "",
        "bond": "",
        "flaw": "",
        "traits_text": "",
        "kind": "Character Sheet",
    }

    if "(" in title and title.endswith(")"):
        base, _, subtitle = title.rpartition("(")
        record["title"] = base.strip()
        record["subtitle"] = subtitle.rstrip(")").strip()

    bio_match = re.search(r"\*\*Bio:\*\*\s*(.+?)(?=\n\n### |\Z)", body, flags=re.S)
    if bio_match:
        record["bio"] = " ".join(bio_match.group(1).split())

    heading_match = re.search(r"^###\s+(.+)$", body, flags=re.M)
    if heading_match:
        record["kind"] = heading_match.group(1).strip()

    lines = body.splitlines()
    idx = 0
    while idx < len(lines):
        line = lines[idx].strip()
        if line.startswith("|") and line.endswith("|"):
            table, idx = parse_markdown_table(lines, idx)
            if table and len(table[0]) == 2:
                for key, value in table:
                    clean_key = re.sub(r"[*_]", "", key).strip()
                    clean_value = value.strip()
                    if clean_key:
                        record["meta"][clean_key] = clean_value
            elif table and table[0] == ["STR", "DEX", "CON", "INT", "WIS", "CHA"] and len(table) > 1:
                record["abilities"] = list(zip(table[0], table[1]))
            elif table and table[0] == ["STR", "DEX", "CON", "INT", "WIS", "CHA"]:
                record["abilities"] = []
            continue

        if line.startswith("**AC**"):
            record["core"] = line
        elif line.startswith("**INT**"):
            record["core"] = line
        elif line.startswith("**Saving Throws:**"):
            record["saves"] = line.removeprefix("**Saving Throws:**").strip()
        elif line.startswith("**Skills:**"):
            record["skills"] = line.removeprefix("**Skills:**").strip()
        elif line.startswith("**Languages:**"):
            record["languages"] = line.removeprefix("**Languages:**").strip()
        elif line.startswith("**Senses:**"):
            record["senses"] = line.removeprefix("**Senses:**").strip()
        elif line.startswith("**Damage Immunities:**"):
            record["damage"] = line.removeprefix("**Damage Immunities:**").strip()
        elif line.startswith("**Condition Immunities:**"):
            record["conditions"] = line.removeprefix("**Condition Immunities:**").strip()
        elif line.startswith("**Equipment:**"):
            record["equipment"] = line.removeprefix("**Equipment:**").strip()
        elif line.startswith("**Personality Trait:**"):
            record["personality"] = line.removeprefix("**Personality Trait:**").strip().strip('"')
        elif line.startswith("**Ideal:**"):
            record["ideal"] = line.removeprefix("**Ideal:**").strip()
        elif line.startswith("**Bond:**"):
            record["bond"] = line.removeprefix("**Bond:**").strip()
        elif line.startswith("**Flaw:**"):
            record["flaw"] = line.removeprefix("**Flaw:**").strip()
        elif line.startswith("**Weakness:**"):
            record["weakness"] = line.removeprefix("**Weakness:**").strip()
        elif line.startswith("**Traits:**"):
            record["traits_text"] = line.removeprefix("**Traits:**").strip()
        elif line.startswith("- "):
            previous_heading = find_previous_bold_heading(lines, idx)
            item = line[2:].strip()
            if previous_heading == "Legendary Actions (3 per round)":
                record["legendary"].append(item)
            elif previous_heading == "Lair Actions":
                record["lair"].append(item)
            else:
                record["features"].append(item)
        idx += 1

    return record


def find_previous_bold_heading(lines: list[str], idx: int) -> str:
    for pos in range(idx - 1, -1, -1):
        stripped = lines[pos].strip()
        if stripped.startswith("**") and stripped.endswith("**") and ":" not in stripped:
            return stripped.strip("*")
    return ""


def ability_html(record: dict[str, object]) -> str:
    abilities = record["abilities"]
    if not abilities:
        return ""
    cards = []
    for label, value in abilities:
        score_match = re.match(r"(.+?)\s+\((.+?)\)", value)
        if score_match:
            score, mod = score_match.groups()
        else:
            score, mod = value, ""
        cards.append(
            f'<div class="ability"><span class="label">{html.escape(label)}</span>'
            f'<span class="mod">{html.escape(mod).replace("-", "&minus;")}</span>'
            f'<span class="score">{html.escape(score)}</span></div>'
        )
    return f'<div class="abilities">{"".join(cards)}</div>'


def core_html(core: str) -> str:
    if not core:
        return ""
    parts = [part.strip() for part in re.split(r"\s+Â·\s+|\s+·\s+", core)]
    if len(parts) == 1 and "**INT**" in core:
        parts = [part.strip() for part in re.split(r"\s+Â·\s+|\s+·\s+", core)]
    boxes = []
    for part in parts:
        label_match = re.match(r"\*\*(.+?)\*\*\s*(.+)", part)
        if not label_match:
            continue
        label, value = label_match.groups()
        sub = ""
        sub_match = re.match(r"(.+?)\s+\((.+)\)$", value)
        if sub_match:
            value, sub = sub_match.groups()
        sub_html = f'<div class="csub">{inline_md(sub)}</div>' if sub else ""
        boxes.append(
            f'<div class="core-stat"><div class="clabel">{html.escape(label)}</div>'
            f'<div class="cval">{inline_md(value)}</div>'
            f'{sub_html}</div>'
        )
    return f'<div class="core-stats">{"".join(boxes)}</div>' if boxes else ""


def line_items(label: str, text: str) -> str:
    if not text:
        return ""
    items = [item.strip() for item in text.split(",")]
    rows = []
    for item in items:
        if not item:
            continue
        match = re.match(r"(.+?)\s+([+-]\d+.*)$", item)
        if match:
            name, value = match.groups()
            rows.append(
                f'<div class="line"><span class="lname">{inline_md(name)}</span>'
                f'<span class="dots"></span><span class="lval">{html.escape(value)}</span></div>'
            )
        else:
            rows.append(f'<div class="meta-line"><strong>{label}:</strong> {inline_md(item)}</div>')
    return "".join(rows)


def list_html(items: list[str]) -> str:
    if not items:
        return ""
    return '<ul class="traits">' + "".join(f"<li>{inline_md(item)}</li>" for item in items) + "</ul>"


def meta_band(record: dict[str, object]) -> str:
    meta = record["meta"]
    keys = ["Race", "Class", "Background", "Alignment"]
    if "Type" in meta:
        keys = ["Type", "Challenge Rating", "Alignment"]
    values = [meta[key] for key in keys if key in meta and meta[key]]
    return "".join(f"<span>{inline_md(value)}</span>" for value in values)


def sheet_class(record: dict[str, object]) -> str:
    title = str(record["title"])
    kind = str(record["kind"])
    if "Boss" in kind or "Winfield" in title:
        return "sheet boss"
    if "NPC" in title or "Oracle" in title or "Librarian" in title:
        return "sheet npc"
    return "sheet"


def render_sheet(record: dict[str, object], index: int, total: int) -> str:
    title = html.escape(str(record["title"]))
    subtitle = str(record["subtitle"])
    subtitle_html = f'<div class="char-subname">{inline_md(subtitle)}</div>' if subtitle else ""
    meta_html = meta_band(record)
    bio = str(record["bio"])
    drop = html.escape(bio[:1]) if bio else ""
    bio_rest = inline_md(bio[1:]) if bio else ""

    saves_skills = line_items("Save", str(record["saves"])) + line_items("Skill", str(record["skills"]))
    extra_meta = []
    for label, key in [
        ("Languages", "languages"),
        ("Senses", "senses"),
        ("Damage Immunities", "damage"),
        ("Condition Immunities", "conditions"),
    ]:
        value = str(record[key])
        if value:
            extra_meta.append(f'<div class="meta-line"><strong>{label}:</strong> {inline_md(value)}</div>')

    feature_blocks = []
    if record["features"]:
        feature_blocks.append(f'<h3>Features &amp; Traits</h3>{list_html(record["features"])}')
    if record["legendary"]:
        feature_blocks.append(f'<h3>Legendary Actions</h3>{list_html(record["legendary"])}')
    if record["lair"]:
        feature_blocks.append(f'<h3>Lair Actions</h3>{list_html(record["lair"])}')
    if record["traits_text"]:
        feature_blocks.append(f'<h3>Traits</h3><p class="plain">{inline_md(str(record["traits_text"]))}</p>')
    if record["weakness"]:
        feature_blocks.append(f'<div class="weakness-box"><span class="quad-label">Weakness</span><p>{inline_md(str(record["weakness"]))}</p></div>')

    quad_items = [
        ("Personality Trait", str(record["personality"])),
        ("Ideal", str(record["ideal"])),
        ("Bond", str(record["bond"])),
        ("Flaw", str(record["flaw"])),
    ]
    quad = "".join(
        f'<div class="quad-item"><span class="quad-label">{label}</span><p>{inline_md(value)}</p></div>'
        for label, value in quad_items
        if value
    )

    equipment = str(record["equipment"])
    equipment_html = (
        f'<div class="section-box"><h3>Equipment</h3><p class="plain">{inline_md(equipment)}</p></div>'
        if equipment
        else ""
    )

    return f"""
  <section class="{sheet_class(record)}">
    <div class="sheet-frame">
      <div class="corner tl"></div><div class="corner tr"></div><div class="corner bl"></div><div class="corner br"></div>
      <div class="sheet-inner">
        <header class="sheet-band">
          <div class="band-index">{index:02d} / {total:02d}</div>
          <h2 class="char-name">{title}</h2>
          {subtitle_html}
          <div class="band-meta">{meta_html}</div>
        </header>
        <blockquote class="bio"><span class="drop">{drop}</span>{bio_rest}</blockquote>
        {ability_html(record)}
        {core_html(str(record["core"]))}
        <div class="two-col">
          <div class="col">
            <div class="section-box">
              <h3>Saves, Skills &amp; Senses</h3>
              <div class="lines">{saves_skills}</div>
              {''.join(extra_meta)}
            </div>
            {equipment_html}
          </div>
          <div class="col">
            <div class="section-box grow">
              {''.join(feature_blocks) or '<h3>Notes</h3><p class="plain">No additional traits listed.</p>'}
            </div>
          </div>
        </div>
        {f'<div class="quad">{quad}</div>' if quad else ''}
      </div>
    </div>
  </section>
"""


def render_cover(records: list[dict[str, object]]) -> str:
    total = len(records)
    toc = "".join(
        f'<div class="toc-item"><span class="tnum">{idx:02d}</span>{html.escape(str(record["title"]))}<span class="tdots"></span></div>'
        for idx, record in enumerate(records, 1)
    )
    return f"""
  <section class="sheet cover">
    <div class="sheet-frame">
      <div class="corner tl"></div><div class="corner tr"></div><div class="corner bl"></div><div class="corner br"></div>
      <div class="sheet-inner">
        <div class="cover-crest">R</div>
        <h1>Rebecca and the Rats of Bangor</h1>
        <div class="subtitle">Character Compendium &mdash; Bios &amp; 5e-style Character Sheets</div>
        <div class="cover-rule"></div>
        <div class="toc">{toc}</div>
        <p class="cover-note">Compiled from the Markdown character compendium. Stat blocks are 5e-flavored approximations built to capture character, not necessarily balanced for actual play. Press Print, or Ctrl/Cmd+P, to print each sheet on its own page.</p>
        <p class="cover-note">{total} character sheets &middot; Letter size &middot; one character per printed page</p>
      </div>
    </div>
  </section>
"""


CSS = r"""
  :root {
    --page-bg: #cfc3a3;
    --paper: #f3e8cf;
    --paper-shade: #e9d9b3;
    --ink: #2a1d12;
    --ink-soft: #55432c;
    --rule: #a9884f;
    --burgundy: #7c1f2b;
    --burgundy-deep: #4f141c;
    --gold-soft: #a9884f;
    --void: #1c1210;
    --void-line: #6a2a2a;
    --blood: #8f2530;
    --blood-bright: #c94b3f;
    --toolbar-bg: #241b12;
    --toolbar-fg: #f3e8cf;
  }
  * { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; background: var(--page-bg); color: var(--ink); font-family: Georgia, 'Iowan Old Style', 'Palatino Linotype', 'Book Antiqua', serif; }
  body { font-size: 15px; line-height: 1.35; }
  h1, h2, h3 { font-family: Georgia, 'Big Caslon', 'Times New Roman', serif; margin: 0; }
  .toolbar { position: sticky; top: 0; z-index: 20; display: flex; align-items: center; justify-content: space-between; gap: 16px; background: var(--toolbar-bg); color: var(--toolbar-fg); padding: 12px 24px; font-size: 13px; letter-spacing: 0.04em; }
  .toolbar .title { font-variant: small-caps; letter-spacing: 0.12em; font-size: 15px; color: #e7d8ac; }
  .toolbar button { font-family: inherit; font-size: 13px; letter-spacing: 0.08em; text-transform: uppercase; background: var(--blood); color: #f6ece0; border: 1px solid #d9b978; border-radius: 3px; padding: 8px 16px; cursor: pointer; }
  .toolbar button:hover { background: var(--blood-bright); }
  .toolbar .hint { opacity: 0.75; font-size: 12px; }
  .desk { display: flex; flex-direction: column; align-items: center; gap: 28px; padding: 28px 16px 60px; }
  .sheet { width: 8.5in; max-width: 100%; min-height: 11in; background: var(--paper); box-shadow: 0 8px 28px rgba(0,0,0,0.45); position: relative; padding: 0.25in; }
  .sheet-frame { position: relative; border: 3px double var(--rule); padding: 3px; min-height: 10.5in; background-image: radial-gradient(ellipse at 15% 10%, rgba(124,31,43,0.05), transparent 45%), radial-gradient(ellipse at 85% 90%, rgba(124,31,43,0.05), transparent 45%); }
  .boss .sheet-frame { border-color: var(--void-line); }
  .corner { position: absolute; width: 9px; height: 9px; background: var(--gold-soft); transform: rotate(45deg); z-index: 2; }
  .boss .corner { background: var(--blood-bright); }
  .corner.tl { top: -5px; left: -5px; } .corner.tr { top: -5px; right: -5px; } .corner.bl { bottom: -5px; left: -5px; } .corner.br { bottom: -5px; right: -5px; }
  .sheet-inner { border: 1px solid var(--rule); padding: 0.2in 0.35in; min-height: 10.35in; display: flex; flex-direction: column; gap: 10px; }
  .boss .sheet-inner { border-color: var(--void-line); }
  .sheet-band { background: linear-gradient(180deg, var(--burgundy) 0%, var(--burgundy-deep) 100%); color: #f2e2c2; padding: 9px 20px 10px; border-radius: 2px; position: relative; }
  .boss .sheet-band { background: linear-gradient(180deg, var(--blood) 0%, var(--void) 100%); border: 1px solid var(--void-line); }
  .npc .sheet-band { background: linear-gradient(180deg, #6d5a24 0%, #46390f 100%); }
  .band-index { position: absolute; top: 8px; right: 14px; font-family: 'Courier New', monospace; font-size: 11px; letter-spacing: 0.08em; color: #d8c493; font-variant-numeric: tabular-nums; }
  .char-name { font-size: 28px; letter-spacing: 0.03em; padding-right: 62px; }
  .char-subname { font-size: 14px; color: #d8c493; font-style: italic; margin-top: 2px; }
  .band-meta { margin-top: 4px; font-variant: small-caps; letter-spacing: 0.08em; font-size: 13.5px; color: #e7d8ac; }
  .band-meta span:not(:last-child)::after { content: " \2022 "; color: #b98; padding: 0 2px; }
  .bio { margin: 0; padding: 6px 0 6px 16px; border-left: 3px solid var(--gold-soft); font-style: italic; color: var(--ink-soft); font-size: 12px; line-height: 1.38; }
  .boss .bio { border-left-color: var(--blood-bright); }
  .bio .drop { float: left; font-style: normal; font-weight: 700; font-size: 36px; line-height: 0.75; color: var(--burgundy); padding: 3px 6px 0 0; }
  .abilities { display: grid; grid-template-columns: repeat(6, 1fr); gap: 7px; }
  .ability, .core-stat { border: 1.5px solid var(--rule); border-radius: 6px; background: var(--paper-shade); text-align: center; }
  .ability { display: flex; flex-direction: column; align-items: center; padding: 7px 4px 6px; }
  .ability .label, .core-stat .clabel { font-variant: small-caps; letter-spacing: 0.12em; font-weight: 700; font-size: 11px; color: var(--burgundy-deep); }
  .ability .mod { width: 34px; height: 34px; border-radius: 50%; border: 2px solid var(--burgundy-deep); display: flex; align-items: center; justify-content: center; font-family: 'Courier New', monospace; font-weight: 700; font-size: 16px; margin: 4px 0 3px; background: var(--paper); }
  .ability .score { font-family: 'Courier New', monospace; font-size: 11.5px; color: var(--ink-soft); }
  .core-stats { display: flex; gap: 9px; flex-wrap: wrap; }
  .core-stat { flex: 1 1 0; min-width: 95px; padding: 5px 4px 6px; }
  .core-stat .cval { font-family: 'Courier New', monospace; font-size: 17px; font-weight: 700; margin-top: 2px; font-variant-numeric: tabular-nums; }
  .core-stat .csub { font-size: 10px; color: var(--ink-soft); }
  .two-col { display: grid; grid-template-columns: 1fr 1.15fr; gap: 10px; flex: 1; }
  .col { display: flex; flex-direction: column; gap: 10px; }
  .section-box { border: 1px solid var(--rule); background: rgba(255,255,255,0.18); border-radius: 4px; padding: 7px 13px 8px; }
  .section-box.grow { flex: 1; }
  .section-box h3 { font-size: 11.5px; font-variant: small-caps; letter-spacing: 0.12em; color: var(--burgundy-deep); border-bottom: 1px solid var(--rule); padding-bottom: 3px; margin-bottom: 5px; margin-top: 7px; }
  .section-box h3:first-child { margin-top: 0; }
  .lines .line { display: flex; align-items: baseline; font-size: 12px; margin-bottom: 2px; }
  .lines .line .lname { flex: 0 0 auto; white-space: nowrap; }
  .lines .line .dots { flex: 1; border-bottom: 1px dotted var(--rule); margin: 0 5px; transform: translateY(-3px); }
  .lines .line .lval { font-family: 'Courier New', monospace; font-weight: 700; font-variant-numeric: tabular-nums; flex: 0 0 auto; }
  .meta-line { font-size: 11.5px; margin-top: 4px; color: var(--ink-soft); }
  .meta-line strong { color: var(--ink); }
  .traits { margin: 0; padding: 0; list-style: none; }
  .traits li { font-size: 11.4px; margin-bottom: 4px; }
  .traits li strong { color: var(--burgundy-deep); }
  .section-box p.plain { font-size: 12px; margin: 0; }
  .quad { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
  .quad-item, .weakness-box { border: 1px solid var(--rule); border-radius: 4px; padding: 5px 11px 6px; background: rgba(255,255,255,0.15); }
  .quad-label { display: block; font-variant: small-caps; letter-spacing: 0.1em; font-size: 10.2px; font-weight: 700; color: var(--burgundy-deep); margin-bottom: 2px; }
  .quad-item p, .weakness-box p { margin: 0; font-size: 11.3px; }
  .weakness-box { border-color: var(--void-line); background: rgba(143,37,48,0.08); margin-top: 8px; }
  .weakness-box .quad-label { color: var(--blood); }
  .cover .sheet-inner { justify-content: center; align-items: center; text-align: center; gap: 22px; }
  .cover-crest { width: 74px; height: 74px; border: 2px solid var(--burgundy-deep); border-radius: 50%; display: flex; align-items: center; justify-content: center; font-family: 'Courier New', monospace; font-size: 26px; color: var(--burgundy-deep); }
  .cover h1 { font-size: 42px; letter-spacing: 0.03em; color: var(--burgundy-deep); }
  .cover .subtitle { font-style: italic; color: var(--ink-soft); font-size: 15px; }
  .cover-rule { width: 200px; height: 1px; background: var(--rule); }
  .toc { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 40px; text-align: left; width: 84%; max-width: 520px; }
  .toc-item { display: flex; align-items: baseline; font-size: 13px; }
  .toc-item .tnum { font-family: 'Courier New', monospace; color: var(--burgundy-deep); margin-right: 8px; font-variant-numeric: tabular-nums; }
  .toc-item .tdots { flex: 1; border-bottom: 1px dotted var(--rule); margin: 0 5px; transform: translateY(-3px); }
  .cover-note { font-size: 11px; color: var(--ink-soft); max-width: 460px; margin: 0; }
  @media print {
    .toolbar { display: none; }
    body, .desk { background: white; padding: 0; gap: 0; }
    .sheet { box-shadow: none; width: auto; height: 10.5in; min-height: 0; page-break-after: always; break-after: page; break-inside: avoid; padding: 0; overflow: hidden; }
    .sheet-frame { min-height: 0; height: 100%; }
    .sheet-inner { min-height: 0; height: 100%; padding: 0.16in 0.3in; gap: 8px; }
    .sheet:last-child { page-break-after: auto; }
  }
  @page { size: letter; margin: 0.25in; }
  @media (max-width: 720px) {
    .abilities { grid-template-columns: repeat(3, 1fr); }
    .two-col, .quad, .toc { grid-template-columns: 1fr; }
  }
"""


def render_html(records: list[dict[str, object]]) -> str:
    total = len(records)
    sheets = render_cover(records) + "".join(render_sheet(record, idx, total) for idx, record in enumerate(records, 1))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Rebecca and the Rats of Bangor — Character Sheets</title>
<style>{CSS}</style>
</head>
<body>
<div class="toolbar">
  <span class="title">Rebecca &amp; the Rats of Bangor &mdash; Character Sheets</span>
  <span class="hint">{total} sheets &middot; Letter size &middot; one character per printed page</span>
  <button onclick="window.print()">Print / Save as PDF</button>
</div>
<div class="desk">
{sheets}
</div>
</body>
</html>
"""


def main() -> None:
    records = split_sections(SOURCE.read_text(encoding="utf-8-sig"))
    TARGET.write_text(render_html(records), encoding="utf-8", newline="\n")
    print(f"Wrote {TARGET} from {len(records)} character records.")


if __name__ == "__main__":
    main()
