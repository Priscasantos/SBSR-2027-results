#!/usr/bin/env python3
"""Verify the SBSR 2027 static site.

Standard library only. Every mode is independent and combinable; ``--strict``
runs all of them and prints a single summary line:

    OK pages=11 tables=9 rows=833 manifest=32 checksums=38 lang=en errors=0

Exit status is non-zero when any check fails.
"""

from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import json
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
TABLES = os.path.join(DOCS, "tabelas")
CHECKSUMS = os.path.join(DOCS, "dados", "checksums.sha256")
MANIFEST = os.path.join(DOCS, "dados", "manifest.json")
FIGURES = os.path.join(DOCS, "figuras")

MODES = ("links", "lang", "tables", "manifest", "checksums", "a11y")
VOID = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}
# Text inside these elements is exempt from the English-residue scan: table
# cells reproduce the published CSV verbatim and <code> holds identifiers.
SKIP_TEXT = {"td", "code", "script", "style"}

PT_DIACRITICS = re.compile(r"[ãõçáâêôàéíóúü]", re.I)
PT_WORDS = {
    "ano", "anos", "bioma", "biomas", "colecao", "coleção", "dado", "dados",
    "dos", "das", "figura", "figuras", "lavoura", "lavouras", "legenda",
    "municipio", "município", "municipios", "municípios", "nao", "não",
    "para", "pela", "pelo", "producao", "produção", "agricola", "agrícola",
    "sao", "são", "tabela", "tabelas", "uma",
}
# Proper names and source labels that legitimately keep Portuguese spelling.
ALLOW_PHRASES = (
    "Amazônia", "Mata Atlântica", "Caatinga", "Cerrado", "Pampa", "Pantanal",
    "Brasil (total)", "Lavoura Temporária", "Lavoura Perene", "Total lavouras",
    "SIDRA", "PAM", "IBGE", "MapBiomas", "Produção Agrícola Municipal",
    "São Paulo", "P. A. dos", "Azevedo dos Santos", "Igor Leite da Silva",
    "Priscilla",
)


class PageParser(HTMLParser):
    """Collect the handful of facts the checks need from one HTML page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.lang = None
        self.ids = set()
        self.by_id = {}
        self.refs = []          # (attribute, raw url)
        self.images = []        # attribute dicts
        self.labels = []        # attribute dicts
        self.inputs = []        # attribute dicts
        self.h1 = 0
        self.tables = []        # dicts: caption, th, th_scoped, rows
        self.text = []
        self._table = None
        self._in_caption = False
        self._in_tbody = False

    # -- helpers ---------------------------------------------------------
    def _add_ref(self, attr: str, value: str) -> None:
        if value:
            self.refs.append((attr, value))

    # -- HTMLParser hooks ------------------------------------------------
    def handle_starttag(self, tag, attrs):
        a = {k: (v if v is not None else "") for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang")
        if a.get("id"):
            self.ids.add(a["id"])
            self.by_id[a["id"]] = a
        if tag in ("a", "link"):
            self._add_ref("href", a.get("href", ""))
        if tag == "script":
            self._add_ref("src", a.get("src", ""))
        if tag == "img":
            self._add_ref("src", a.get("src", ""))
            self.images.append(a)
        if tag == "source":
            self._add_ref("src", a.get("src", ""))
        if tag in ("img", "source") and a.get("srcset"):
            for candidate in a["srcset"].split(","):
                url = candidate.strip().split(" ")[0]
                self._add_ref("src", url)
        if tag == "h1":
            self.h1 += 1
        if tag == "label":
            self.labels.append(a)
        if tag == "input":
            self.inputs.append(a)
        if tag == "table":
            self._table = {"caption": "", "th": 0, "th_scoped": 0, "rows": 0}
            self.tables.append(self._table)
            self._in_tbody = False
        elif self._table is not None:
            if tag == "caption":
                self._in_caption = True
            elif tag == "th":
                self._table["th"] += 1
                if a.get("scope") in ("col", "row"):
                    self._table["th_scoped"] += 1
            elif tag == "tbody":
                self._in_tbody = True
            elif tag == "tr" and self._in_tbody:
                self._table["rows"] += 1
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID and self.stack and self.stack[-1] == tag:
            self.stack.pop()

    def handle_endtag(self, tag):
        if tag == "caption":
            self._in_caption = False
        elif tag == "tbody":
            self._in_tbody = False
        elif tag == "table":
            self._table = None
            self._in_tbody = False
        while self.stack:
            if self.stack.pop() == tag:
                break

    def handle_data(self, data):
        if self._in_caption and self._table is not None:
            self._table["caption"] += data
        if any(t in SKIP_TEXT for t in self.stack):
            return
        self.text.append(data)


_cache: dict[str, PageParser] = {}


def parse(path: str) -> PageParser:
    if path not in _cache:
        parser = PageParser()
        with open(path, encoding="utf-8") as fh:
            parser.feed(fh.read())
        parser.close()
        _cache[path] = parser
    return _cache[path]


def rel(path: str) -> str:
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


def html_files() -> list[str]:
    found = []
    for base, _dirs, files in os.walk(DOCS):
        for name in files:
            if name.endswith(".html"):
                found.append(os.path.join(base, name))
    return sorted(found)


def table_pages() -> list[str]:
    return sorted(glob.glob(os.path.join(TABLES, "*.html")))


def csv_rows(path: str) -> int:
    with open(path, newline="", encoding="utf-8") as fh:
        return max(0, sum(1 for _ in csv.reader(fh)) - 1)


def resolve(page: str, url: str) -> tuple[str, str]:
    """Resolve a local URL against a page; return (filesystem path, fragment)."""
    parts = urlsplit(url)
    path = unquote(parts.path)
    fragment = unquote(parts.fragment)
    if path.startswith("/"):
        target = os.path.join(DOCS, path.lstrip("/"))
    elif path:
        target = os.path.join(os.path.dirname(page), path)
    else:
        target = page
    return os.path.normpath(target), fragment


# ---------------------------------------------------------------------------
# Modes
# ---------------------------------------------------------------------------

def check_links() -> list[str]:
    errors = []
    for page in html_files():
        parser = parse(page)
        for attr, raw in parser.refs:
            url = raw.strip()
            if not url:
                continue
            if re.match(r"^[a-z][a-z0-9+.-]*:", url, re.I) or url.startswith("//"):
                continue
            target, fragment = resolve(page, url)
            if not os.path.exists(target):
                errors.append(f"{rel(page)}: {attr}={raw!r} does not resolve")
                continue
            if fragment:
                if not target.endswith(".html"):
                    errors.append(
                        f"{rel(page)}: fragment #{fragment} on non-HTML {rel(target)}"
                    )
                elif fragment not in parse(target).ids:
                    errors.append(
                        f"{rel(page)}: #{fragment} not found in {rel(target)}"
                    )
    return errors


def check_lang() -> list[str]:
    errors = []
    for page in html_files():
        parser = parse(page)
        if (parser.lang or "").lower() != "en":
            errors.append(f"{rel(page)}: html lang={parser.lang!r}, expected 'en'")
        text = " ".join(parser.text)
        text = re.sub(r"\s+", " ", text)
        for phrase in ALLOW_PHRASES:
            text = re.sub(
                r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", " ", text, flags=re.I
            )
        text = re.sub(r"\S*/\S*", " ", text)              # paths and URLs
        text = re.sub(
            r"\b[\w.-]+\.(?:csv|json|md|html|pdf|png|css|txt|sha256|cff)\b",
            " ", text, flags=re.I,
        )
        text = re.sub(r"\b[\w-]*_[\w-]+\b", " ", text)    # snake_case fields
        residues = set()
        for word in re.findall(r"[A-Za-zÀ-ÿ]+", text):
            if PT_DIACRITICS.search(word) or word.lower() in PT_WORDS:
                residues.add(word)
        if residues:
            errors.append(
                f"{rel(page)}: Portuguese residue {', '.join(sorted(residues))}"
            )
    return errors


def check_tables() -> tuple[list[str], int, int]:
    errors = []
    total_rows = 0
    pages = table_pages()
    for page in pages:
        parser = parse(page)
        if len(parser.tables) != 1:
            errors.append(f"{rel(page)}: expected 1 table, found {len(parser.tables)}")
            continue
        table = parser.tables[0]
        if not table["caption"].strip():
            errors.append(f"{rel(page)}: table has no <caption>")
        if table["th"] and table["th_scoped"] != table["th"]:
            errors.append(
                f"{rel(page)}: {table['th'] - table['th_scoped']} <th> without scope"
            )
        targets = []
        for attr, raw in parser.refs:
            if attr != "href":
                continue
            target, _fragment = resolve(page, raw)
            if target.endswith(".csv"):
                targets.append(target)
        unique = sorted(set(targets))
        if len(unique) != 1:
            errors.append(
                f"{rel(page)}: expected one CSV link, found {len(unique)}"
            )
            continue
        try:
            expected = csv_rows(unique[0])
        except OSError as exc:
            errors.append(f"{rel(page)}: cannot read {rel(unique[0])}: {exc}")
            continue
        if table["rows"] != expected:
            errors.append(
                f"{rel(page)}: <tbody> has {table['rows']} rows, "
                f"{rel(unique[0])} has {expected} data rows"
            )
        total_rows += table["rows"]
    return errors, len(pages), total_rows


def check_manifest() -> tuple[list[str], int]:
    errors = []
    try:
        with open(MANIFEST, encoding="utf-8") as fh:
            manifest = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        return [f"manifest: cannot read or parse: {exc}"], 0
    entries = manifest.get("entries", [])
    for entry in entries:
        path = os.path.join(DOCS, entry.get("path", ""))
        if not os.path.isfile(path):
            errors.append(f"manifest: missing {entry.get('path')}")
            continue
        with open(path, "rb") as fh:
            blob = fh.read()
        digest = hashlib.sha256(blob).hexdigest()
        if digest != entry.get("sha256"):
            errors.append(f"manifest: sha256 mismatch for {entry.get('path')}")
        if len(blob) != entry.get("bytes"):
            errors.append(
                f"manifest: {entry.get('path')} is {len(blob)} B, "
                f"manifest says {entry.get('bytes')} B"
            )
    declared = manifest.get("counts", {}).get("entries")
    if declared is not None and declared != len(entries):
        errors.append(
            f"manifest: counts.entries={declared}, {len(entries)} entries present"
        )
    return errors, len(entries)


def canonical_files() -> list[str]:
    files = []
    files += glob.glob(os.path.join(DOCS, "dados", "col11", "*.csv"))
    files += glob.glob(os.path.join(DOCS, "dados", "col11", "*.json"))
    files += glob.glob(os.path.join(DOCS, "dados", "sidra", "*.csv"))
    for path in glob.glob(os.path.join(FIGURES, "*.png")):
        if not re.search(r"-\d+\.png$", path):
            files.append(path)
    files += glob.glob(os.path.join(FIGURES, "*.pdf"))
    return sorted(rel(path) for path in files)


def check_checksums() -> tuple[list[str], int]:
    errors = []
    try:
        with open(CHECKSUMS, encoding="ascii") as fh:
            lines = [line.strip() for line in fh if line.strip()]
    except OSError as exc:
        return [f"checksums: cannot read: {exc}"], 0
    listed = {}
    for number, line in enumerate(lines, 1):
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if not match:
            errors.append(f"checksums line {number}: cannot parse")
            continue
        digest, path = match.groups()
        listed[path] = digest
        absolute = os.path.join(ROOT, path)
        if not os.path.isfile(absolute):
            errors.append(f"checksums: missing {path}")
            continue
        with open(absolute, "rb") as fh:
            actual = hashlib.sha256(fh.read()).hexdigest()
        if actual != digest:
            errors.append(f"checksums: sha256 mismatch for {path}")
    expected = set(canonical_files())
    if len(listed) != len(lines):
        errors.append("checksums: duplicate entries")
    if list(listed) != sorted(listed):
        errors.append("checksums: entries are not sorted by path")
    for path in sorted(expected - set(listed)):
        errors.append(f"checksums: canonical file not listed: {path}")
    for path in sorted(set(listed) - expected):
        errors.append(f"checksums: unexpected entry: {path}")
    return errors, len(listed)


def check_a11y() -> list[str]:
    errors = []
    for page in html_files():
        parser = parse(page)
        if parser.h1 != 1:
            errors.append(f"{rel(page)}: {parser.h1} <h1> elements, expected 1")
        for image in parser.images:
            if not image.get("alt", "").strip():
                errors.append(f"{rel(page)}: <img> without alt")
            for attribute in ("width", "height"):
                if not image.get(attribute, "").strip():
                    errors.append(f"{rel(page)}: <img> without {attribute}")
        label_targets = set()
        for label in parser.labels:
            target = label.get("for", "")
            if target:
                label_targets.add(target)
                if target not in parser.ids:
                    errors.append(f"{rel(page)}: <label for={target!r}> has no target")
        for control in parser.inputs:
            control_id = control.get("id", "")
            if control.get("type") == "hidden" or not control_id:
                continue
            if control_id not in label_targets:
                errors.append(f"{rel(page)}: <input id={control_id!r}> has no <label for>")
        if "filter" in parser.ids:
            counter = parser.by_id.get("counter")
            if counter is None:
                errors.append(f"{rel(page)}: filter has no #counter")
            elif not counter.get("aria-live", "").strip():
                errors.append(f"{rel(page)}: #counter has no aria-live")
    return errors


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify links, language, tables, manifest, checksums and a11y."
    )
    for mode in MODES:
        parser.add_argument("--" + mode, action="store_true", help=f"run the {mode} check")
    parser.add_argument(
        "--strict", action="store_true", help="run every check and print one summary line"
    )
    args = parser.parse_args(argv)

    if args.strict:
        for mode in MODES:
            setattr(args, mode, True)
    selected = [mode for mode in MODES if getattr(args, mode)]
    if not selected:
        parser.print_help()
        return 2

    errors: list[str] = []
    pages = len(html_files())
    tables = 0
    rows = 0
    manifest_entries = 0
    checksums = 0
    lang_ok = True

    if args.links:
        errors += check_links()
    if args.lang:
        lang_errors = check_lang()
        errors += lang_errors
        lang_ok = not lang_errors
    if args.tables:
        table_errors, tables, rows = check_tables()
        errors += table_errors
    if args.manifest:
        manifest_errors, manifest_entries = check_manifest()
        errors += manifest_errors
    if args.checksums:
        checksum_errors, checksums = check_checksums()
        errors += checksum_errors
    if args.a11y:
        errors += check_a11y()

    if errors:
        for message in errors:
            print(f"ERROR: {message}")

    if args.strict:
        status = "OK" if not errors else "FAIL"
        print(
            f"{status} pages={pages} tables={tables} rows={rows} "
            f"manifest={manifest_entries} checksums={checksums} "
            f"lang={'en' if lang_ok else 'fail'} errors={len(errors)}"
        )
    else:
        status = "OK" if not errors else "FAIL"
        print(f"{status} modes={','.join(selected)} errors={len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
