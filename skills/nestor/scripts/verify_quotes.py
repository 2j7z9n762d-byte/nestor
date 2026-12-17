#!/usr/bin/env python3
"""Vérifier les citations d'un texte (mémoire, essai) dans l'index des sources.

Usage: verify_quotes.py INDEX_DB TEXTE.(md|txt) [--min-words 4] [--file NOM] [--html SORTIE.html --base "C:\\...\\dossier"]

Repère chaque citation entre « », “ ” ou " " (au moins 4 mots par défaut), la cherche
dans l'index et dit, pour chacune :
  OK        trouvée telle quelle : fichier, page du PDF, numéro imprimé probable
  PROCHE    début trouvé mais la suite diffère (mot changé, coupe non signalée…)
  ABSENTE   introuvable dans le dossier : citation de mémoire, autre édition ou source absente
Avec --html : une page « Citations » où chaque citation renvoie à sa page dans le PDF (voir links.py).
La référence écrite juste après la citation, par exemple (Warin, 2008, p. 14), est
rappelée pour comparer la page annoncée et la page trouvée.
Les coupes signalées par […] ou (…) sont gérées : chaque morceau est cherché.
"""
import re, sys, sqlite3, unicodedata, html
from links import file_url, page_html, link, INTRO


def norm(s):
    s = s.replace("­", "")
    s = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", s)  # mots coupés en fin de ligne
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("œ", "oe").replace("æ", "ae").replace("ß", "ss")
    s = re.sub(r"[^\w]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


QUOTE = re.compile(r"«\s*(.+?)\s*»|“(.+?)”|\"([^\"\n]+?)\"", re.S)
REF = re.compile(r"^\s*[,.;:]?\s*(\([^()]{2,80}\))")


def printed(text):
    nums = re.findall(r"(?m)^\s*(\d{1,4})\s*$", text)
    return nums[0] if nums else None


def find(db, piece, filt):
    words = norm(piece).split()
    if not words:
        return None
    head = words[:8]
    sql = "SELECT path, unit, page, text FROM chunks WHERE chunks MATCH ?"
    params = ['"' + " ".join(head) + '"']
    if filt:
        sql += " AND path LIKE ?"; params.append(f"%{filt}%")
    try:
        rows = db.execute(sql + " LIMIT 20", params).fetchall()
    except sqlite3.OperationalError:
        rows = []
    target = " ".join(words)
    best = None
    for path, unit, page, text in rows:
        t = norm(text)
        if target in t:
            return ("OK", path, unit, page, text)
        # la citation peut continuer sur la page suivante
        nxt = db.execute("SELECT text FROM chunks WHERE path=? AND page=?", (path, page + 1)).fetchone()
        if nxt and target in t + " " + norm(nxt[0]):
            return ("OK", path, unit, page, text)
        best = best or ("PROCHE", path, unit, page, text)
    return best


def main():
    args = [a for a in sys.argv[1:]]
    minw = 4
    filt = None
    if "--min-words" in args:
        i = args.index("--min-words"); minw = int(args[i + 1]); del args[i:i + 2]
    if "--file" in args:
        i = args.index("--file"); filt = args[i + 1]; del args[i:i + 2]
    out_html = base = None
    if "--html" in args:
        i = args.index("--html"); out_html = args[i + 1]; del args[i:i + 2]
    if "--base" in args:
        i = args.index("--base"); base = args[i + 1]; del args[i:i + 2]
    blocks = []
    if len(args) != 2:
        print(__doc__); sys.exit(1)
    db = sqlite3.connect(args[0])
    doc = open(args[1], encoding="utf-8", errors="replace").read()
    counts = {"OK": 0, "PROCHE": 0, "ABSENTE": 0}
    n = 0
    for m in QUOTE.finditer(doc):
        q = next(g for g in m.groups() if g)
        if len(norm(q).split()) < minw:
            continue
        n += 1
        ref = REF.match(doc[m.end():m.end() + 90])
        ref = ref.group(1) if ref else ""
        pieces = [p for p in re.split(r"\[\s*(?:…|\.\.\.)\s*\]|\(\s*(?:…|\.\.\.)\s*\)", q) if len(norm(p).split()) >= 2]
        results = [find(db, p, filt) for p in pieces]
        if results and all(r and r[0] == "OK" for r in results):
            status = "OK"
        elif any(r for r in results):
            status = "PROCHE"
        else:
            status = "ABSENTE"
        counts[status] += 1
        short = re.sub(r"\s+", " ", q)
        short = short if len(short) <= 90 else short[:87] + "…"
        print(f"[{status}] « {short} » {ref}")
        r = next((r for r in results if r), None)
        where = "<span class='m'>introuvable dans le dossier</span>"
        if r:
            _, path, unit, page, text = r
            pr = printed(text) if unit == "page" else None
            label = f"{path} | {unit} {page}" + (f" (numéro imprimé probable : {pr})" if pr else "")
            print(f"         → {label}")
            where = link(file_url(base or "", path, page, unit, pieces[0] if pieces else None), label)
        if out_html:
            blocks.append(f"<div class='r'><span class='{status.lower()} f'>{status}</span> "
                          f"<span class='q'>« {html.escape(short)} » {html.escape(ref)}</span><br>{where}</div>")
    if out_html:
        intro = (f"{n} citations : {counts['OK']} retrouvées, {counts['PROCHE']} proches, "
                 f"{counts['ABSENTE']} absentes. " + INTRO)
        open(out_html, "w", encoding="utf-8").write(page_html("Citations vérifiées", intro, "\n".join(blocks)))
    print(f"\n{n} citations : {counts['OK']} retrouvées, {counts['PROCHE']} proches (à relire), {counts['ABSENTE']} absentes du dossier.")


if __name__ == "__main__":
    main()
