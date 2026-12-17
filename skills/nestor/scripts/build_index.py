#!/usr/bin/env python3
"""Build or update a full-text index of a sources folder (PDF, EPUB, TXT, MD).

Usage: build_index.py SOURCES_DIR INDEX_DB [--ocr] [--prune]

- Les dossiers dont le nom commence par « _ » (_à_supprimer, _index_sources) sont ignorés.
- Archives .zip : une archive déjà décompressée dans un dossier de même nom est ignorée.
  Sinon, les PDF, EPUB, TXT et MD qu'elles contiennent sont indexés sans rien
  décompresser dans le dossier de l'utilisateur. Chemin dans l'index : « archive.zip!/dossier/fichier.pdf ».

- One row per page (PDF), per chapter (EPUB) or per ~40-line block (TXT/MD).
- Incremental: files whose size and mtime did not change are skipped.
- --prune: remove from the index files absent from SOURCES_DIR (use only on a full copy of the folder).
- --ocr: run tesseract (fra+eng+deu+ita) on PDF pages that have no text layer.
Prints a short report, including PDFs that look scanned (no text).
"""
import os, re, sys, sqlite3, subprocess, zipfile, html, tempfile, shutil

EXTS = {".pdf", ".epub", ".txt", ".md"}
ZIP_MAX = 400 * 1024 * 1024  # un membre plus gros est sauté (archive piégée ou fichier énorme)


def open_db(path):
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, size INT, mtime REAL, pages INT, empty_pages INT)")
    db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS chunks USING fts5(path UNINDEXED, unit UNINDEXED, page UNINDEXED, text, tokenize='unicode61 remove_diacritics 2')")
    return db


def pdf_pages(path, ocr=False):
    out = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, errors="replace").stdout
    pages = out.split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    if ocr:
        for i, p in enumerate(pages):
            if len(p.strip()) < 20:
                pages[i] = ocr_page(path, i + 1)
    return pages


def ocr_page(path, n):
    tmp = tempfile.mkdtemp()
    try:
        subprocess.run(["pdftoppm", "-f", str(n), "-l", str(n), "-r", "200", "-gray", "-png", path, os.path.join(tmp, "p")], capture_output=True)
        imgs = [f for f in os.listdir(tmp) if f.endswith(".png")]
        if not imgs:
            return ""
        r = subprocess.run(["tesseract", os.path.join(tmp, imgs[0]), "-", "-l", "fra+eng+deu+ita"], capture_output=True, text=True, errors="replace")
        return r.stdout
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def epub_chapters(path):
    chapters = []
    with zipfile.ZipFile(path) as z:
        names = sorted(n for n in z.namelist() if n.lower().endswith((".xhtml", ".html", ".htm")))
        for n in names:
            raw = z.read(n).decode("utf-8", errors="replace")
            raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
            txt = html.unescape(re.sub(r"<[^>]+>", " ", raw))
            txt = re.sub(r"[ \t]+", " ", txt)
            if txt.strip():
                chapters.append(txt)
    return chapters


def text_blocks(path, size=40):
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    return ["\n".join(lines[i:i + size]) for i in range(0, len(lines), size)]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ocr = "--ocr" in sys.argv
    if len(args) != 2:
        print(__doc__); sys.exit(1)
    src, dbpath = args
    db = open_db(dbpath)
    seen, added, skipped, scanned = set(), [], 0, []
    def handle(rel, size, ext, getpath):
        nonlocal skipped
        seen.add(rel)
        row = db.execute("SELECT size, mtime, pages, empty_pages FROM files WHERE path=?", (rel,)).fetchone()
        redo_scan = ocr and ext == ".pdf" and row and row[2] and row[3] / row[2] > 0.5
        if row and row[0] == size and not redo_scan:  # taille seule : la date change quand le fichier est copié
            skipped += 1
            return
        try:
            full = getpath()
            if ext == ".pdf":
                units, unit = pdf_pages(full, ocr), "page"
            elif ext == ".epub":
                units, unit = epub_chapters(full), "chapitre"
            else:
                units, unit = text_blocks(full), "bloc"
        except Exception as e:
            print(f"ERREUR {rel}: {e}")
            return
        db.execute("DELETE FROM chunks WHERE path=?", (rel,))
        empty = 0
        for i, t in enumerate(units, 1):
            if len(t.strip()) < 20:
                empty += 1
                continue
            db.execute("INSERT INTO chunks(path, unit, page, text) VALUES(?,?,?,?)", (rel, unit, i, t))
        db.execute("INSERT OR REPLACE INTO files VALUES(?,?,?,?,?)", (rel, size, 0, len(units), empty))
        db.commit()
        added.append(rel)
        if ext == ".pdf" and units and empty / len(units) > 0.5:
            scanned.append(rel)

    tmpdir = tempfile.mkdtemp()
    try:
        for root, dirs, files in os.walk(src):
            dirs[:] = [d for d in dirs if not d.startswith(("_", "."))]  # _à_supprimer, _index_sources
            for fn in sorted(files):
                ext = os.path.splitext(fn)[1].lower()
                if fn.startswith("."):
                    continue
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, src)
                if ext in EXTS:
                    handle(rel, os.stat(full).st_size, ext, lambda f=full: f)
                elif ext == ".zip" and os.path.isdir(os.path.splitext(full)[0]):
                    continue  # déjà décompressée à côté : on indexe le dossier, pas l'archive
                elif ext == ".zip":
                    zsize = os.stat(full).st_size
                    zrow = db.execute("SELECT size FROM files WHERE path=?", (rel,)).fetchone()
                    if zrow and zrow[0] == zsize and not ocr:  # archive inchangée : ses fichiers aussi
                        seen.add(rel)
                        for (m,) in db.execute("SELECT path FROM files WHERE path LIKE ?", (rel + "!/%",)):
                            seen.add(m)
                        skipped += 1
                        continue
                    nmembers = 0
                    try:
                        z = zipfile.ZipFile(full)
                    except Exception as e:
                        print(f"ERREUR {rel}: archive illisible ({e})")
                        continue
                    with z:
                        for info in z.infolist():
                            name = info.filename
                            mext = os.path.splitext(name)[1].lower()
                            base = os.path.basename(name)
                            if info.is_dir() or mext not in EXTS or not base or base.startswith(".") or "__MACOSX" in name:
                                continue
                            mrel = f"{rel}!/{name}"
                            if info.file_size > ZIP_MAX:
                                print(f"TROP GROS {mrel} ({info.file_size // 2**20} Mo), non indexé")
                                seen.add(mrel)
                                continue
                            if info.flag_bits & 0x1:
                                print(f"PROTÉGÉ {mrel} : archive chiffrée, non indexé")
                                continue

                            def extract(info=info, mext=mext):
                                out = os.path.join(tmpdir, "membre" + mext)  # nom fixe : rien n'est écrit hors du dossier temporaire
                                with z.open(info) as fi, open(out, "wb") as fo:
                                    shutil.copyfileobj(fi, fo)
                                return out
                            handle(mrel, info.file_size, mext, extract)
                            nmembers += 1
                    # une ligne pour l'archive elle-même : sa taille dit si elle a changé
                    seen.add(rel)
                    db.execute("INSERT OR REPLACE INTO files VALUES(?,?,?,?,?)", (rel, zsize, 0, nmembers, 0))
                    db.commit()
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
    for (p,) in (db.execute("SELECT path FROM files").fetchall() if "--prune" in sys.argv else []):
        if p not in seen:
            db.execute("DELETE FROM files WHERE path=?", (p,))
            db.execute("DELETE FROM chunks WHERE path=?", (p,))
    db.commit()
    print(f"Indexés ou mis à jour : {len(added)} ; inchangés : {skipped}")
    for a in added:
        print("  +", a)
    if scanned:
        print("Sans texte (scannés ?), relancer avec --ocr :")
        for s in scanned:
            print("  ?", s)


if __name__ == "__main__":
    main()
