"""Local Flask app for editing and regenerating printable character sheets."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, redirect, render_template, request, send_file, url_for


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CHARACTER_DIR = PROJECT_ROOT / "03_Character_Work"
SOURCE_MD = CHARACTER_DIR / "Rebecca_and_the_Rats_of_Bangor_Character_Compendium.md"
PRINTABLE_HTML = CHARACTER_DIR / "Character_Sheets_Printable.html"
GENERATOR = CHARACTER_DIR / "update_character_sheets_printable.py"


def create_app() -> Flask:
    app = Flask(__name__)

    @app.route("/")
    def index():
        notice = request.args.get("notice", "")
        error = request.args.get("error", "")
        source_text = SOURCE_MD.read_text(encoding="utf-8-sig")
        characters = load_character_records(source_text)
        return render_template(
            "character_sheets.html",
            source_text=source_text,
            characters=characters,
            notice=notice,
            error=error,
            source_path=SOURCE_MD,
            printable_path=PRINTABLE_HTML,
            source_updated=file_timestamp(SOURCE_MD),
            printable_updated=file_timestamp(PRINTABLE_HTML),
        )

    @app.post("/save")
    def save_source():
        source_text = request.form.get("source_text", "")
        SOURCE_MD.write_text(source_text, encoding="utf-8", newline="\n")
        result = regenerate_printable()
        if result["ok"]:
            return redirect(url_for("index", notice="Markdown saved and printable sheets regenerated."))
        return redirect(url_for("index", error=result["message"]))

    @app.post("/regenerate")
    def regenerate():
        result = regenerate_printable()
        if result["ok"]:
            return redirect(url_for("index", notice="Printable sheets regenerated from the current Markdown."))
        return redirect(url_for("index", error=result["message"]))

    @app.get("/preview")
    def preview():
        if not PRINTABLE_HTML.exists():
            regenerate_printable()
        return send_file(PRINTABLE_HTML)

    @app.get("/api/characters")
    def characters_api():
        source_text = SOURCE_MD.read_text(encoding="utf-8-sig")
        return jsonify(load_character_records(source_text))

    return app


def file_timestamp(path: Path) -> str:
    if not path.exists():
        return "missing"
    modified = datetime.fromtimestamp(path.stat().st_mtime)
    return modified.strftime("%Y-%m-%d %H:%M:%S")


def load_generator_module() -> Any:
    spec = importlib.util.spec_from_file_location("character_sheet_generator", GENERATOR)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load generator at {GENERATOR}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_character_records(source_text: str) -> list[dict[str, str]]:
    module = load_generator_module()
    records = module.split_sections(source_text)
    summary = []
    for index, record in enumerate(records, 1):
        meta = record.get("meta", {})
        summary.append(
            {
                "index": f"{index:02d}",
                "title": str(record.get("title", "")),
                "kind": str(record.get("kind", "")),
                "race_or_type": str(meta.get("Race") or meta.get("Type") or ""),
                "class_or_cr": str(meta.get("Class") or meta.get("Challenge Rating") or ""),
                "alignment": str(meta.get("Alignment") or ""),
            }
        )
    return summary


def regenerate_printable() -> dict[str, str | bool]:
    if not GENERATOR.exists():
        return {"ok": False, "message": f"Generator not found: {GENERATOR}"}
    process = subprocess.run(
        [sys.executable, str(GENERATOR)],
        cwd=str(PROJECT_ROOT),
        text=True,
        capture_output=True,
        check=False,
    )
    if process.returncode == 0:
        return {"ok": True, "message": process.stdout.strip()}
    detail = (process.stderr or process.stdout or "Unknown generator error.").strip()
    return {"ok": False, "message": detail}
