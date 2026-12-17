#!/usr/bin/env python3
"""Search a sources index built by build_index.py.

Usage:
  search.py INDEX_DB "mots clés"            # tous les mots, accents ignorés
  search.py INDEX_DB '"phrase exacte"'      # phrase exacte
  search.py INDEX_DB "mots" --file Weber    # limiter aux fichiers dont le nom contient "Weber"
  search.py INDEX_DB --list                 # fichiers indexés
Options: --limit N (défaut 15), --context N caractères autour du passage (défaut 300).
  --html SORTIE.html --base "C:\\...\\dossier" : écrit aussi une page avec un lien vers chaque page trouvée
  (à ranger dans le dossier de l'utilisateur, voir links.py).
Résultat : fichier, page (page du PDF, pas forcément le numéro imprimé), extrait.
"""
import sys, sqlite3, re, html
from links import file_url, page_html, link, INTRO


def opt(name, default):
    if name in sys.argv:
        i = sys.argv.index(name)
        v = sys.argv[i + 1]
        del sys.argv[i:i + 2]
        return v
    return default


def main():
    limit = int(opt("--limit", 15))
    ctx = int(opt("--context", 300))
    filt = opt("--file", None)
    out_html = opt("--html", None)
    base = opt("--base", None)
    listing = "--list" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--list"]
    db = sqlite3.connect(args[0])
    if listing:
        for p, sz, n, e in db.execute("SELECT path, size, pages, empty_pages FROM files ORDER BY path"):
            print(f"{p}\t{sz} octets\t{n} unités\t{e} vides")
        return
    q = args[1]
    sql = "SELECT path, unit, page, text, bm25(chunks) FROM chunks WHERE chunks MATCH ?"
    params = [q]
    if filt:
        sql += " AND path LIKE ?"
        params.append(f"%{filt}%")
    sql += " ORDER BY bm25(chunks) LIMIT ?"
    params.append(limit)
    try:
        rows = db.execute(sql, params).fetchall()
    except sqlite3.OperationalError:
        params[0] = " ".join('"%s"' % w.replace('"', "") for w in q.split())
        rows = db.execute(sql, params).fetchall()
    words = [w.strip('"').lower() for w in re.findall(r'"[^"]+"|\S+', q)]
    blocks = []
    for path, unit, page, text, _ in rows:
        flat = re.sub(r"\s+", " ", text)
        low = flat.lower()
        pos = min([low.find(w) for w in words if low.find(w) >= 0] or [0])
        start = max(0, pos - ctx // 2)
        nums = re.findall(r"(?m)^\s*(\d{1,4})\s*$", text)
        printed = f" (numéro imprimé probable : {nums[0]})" if unit == "page" and nums else ""
        print(f"== {path} | {unit} {page}{printed}")
        print("   ..." + flat[start:start + ctx] + "...")
        if out_html:
            url = file_url(base or "", path, page, unit, flat[pos:pos + 80] if pos else None)
            blocks.append(f"<div class='r'><span class='f'>{link(url, f'{path} — {unit} {page}{printed}')}</span>"
                          f"<div class='q'>…{html.escape(flat[start:start + ctx])}…</div></div>")
    if out_html:
        open(out_html, "w", encoding="utf-8").write(page_html(f"Recherche : {q}", INTRO, "\n".join(blocks)))
        print(f"Page écrite : {out_html}")
    if not rows:
        print("Aucun résultat. Essayer moins de mots, un synonyme ou une autre langue (le texte peut être en anglais, allemand, italien).")


if __name__ == "__main__":
    main()
