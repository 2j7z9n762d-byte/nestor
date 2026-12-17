#!/usr/bin/env python3
"""Liens cliquables vers la page d'une source, dans une page HTML locale.

Un document en ligne (doc Claude) ne peut pas ouvrir un fichier de l'ordinateur : les navigateurs
bloquent les liens file://. Une page HTML enregistrée DANS le dossier de l'utilisateur, ouverte d'un
double-clic, le peut : chaque lien ouvre le PDF à la bonne page dans le navigateur (Edge, Chrome, Firefox).

Usage:
  links.py sommaire INDEX_DB "C:\\Users\\...\\dossier" SORTIE.html
      Page « Sources » : tous les fichiers indexés, avec un champ pour ouvrir une page précise.
Module : search.py et verify_quotes.py s'en servent avec --html SORTIE.html --base "C:\\...".
"""
import html, os, sys, sqlite3
from urllib.parse import quote


def file_url(base, rel, page=None, unit="page", text=None):
    """Lien file:/// vers rel (relatif à base, chemin Windows ou POSIX), à la page voulue."""
    if "!/" in rel:  # fichier resté dans une archive : pas de lien direct
        return None
    b = base.replace("\\", "/").rstrip("/")
    parts = [p for p in (b + "/" + rel.replace("\\", "/")).split("/") if p]
    if parts and len(parts[0]) == 2 and parts[0][1] == ":":  # C:
        url = "file:///" + parts[0] + "/" + "/".join(quote(p) for p in parts[1:])
    else:
        url = "file:///" + "/".join(quote(p) for p in parts)
    ext = os.path.splitext(rel)[1].lower()
    if ext == ".pdf" and page and unit == "page":
        url += f"#page={page}"
    elif ext in (".txt", ".md") and text:
        words = " ".join(text.split()[:8])
        url += "#:~:text=" + quote(words, safe="")  # surligne le passage (Chrome, Edge)
    return url


STYLE = """<style>
body{font:15px/1.5 system-ui,sans-serif;max-width:900px;margin:2em auto;padding:0 1em;color:#222}
h1{font-size:1.4em} .r{border-top:1px solid #ddd;padding:.7em 0} .f{font-weight:600}
.q{color:#444} .ok{color:#1a7f37} .proche{color:#b35900} .absente{color:#c62828}
a{color:#0b57d0} .m{color:#666;font-size:.9em} input{width:4em}
</style>"""


def page_html(title, intro, rows_html):
    return (f"<!DOCTYPE html><html lang='fr'><meta charset='utf-8'><title>{html.escape(title)}</title>{STYLE}"
            f"<h1>{html.escape(title)}</h1><p class='m'>{intro}</p>{rows_html}</html>")


def link(url, label):
    if not url:
        return f"{html.escape(label)} <span class='m'>(dans une archive : la décompresser pour avoir le lien)</span>"
    return f"<a href='{html.escape(url, quote=True)}'>{html.escape(label)}</a>"


INTRO = ("Ouvrir cette page d'un double-clic depuis le dossier. Chaque lien ouvre le fichier à la page indiquée "
         "(page du PDF, qui peut différer du numéro imprimé). Si le PDF s'ouvre dans un autre logiciel au lieu "
         "du navigateur, la page n'est pas prise en compte : ouvrir la page avec Edge ou Chrome.")


def sommaire(db, base, out):
    rows = []
    for p, n, unit in db.execute(
            "SELECT f.path, f.pages, (SELECT unit FROM chunks c WHERE c.path=f.path LIMIT 1) "
            "FROM files f WHERE f.path NOT LIKE '%.zip' ORDER BY f.path"):
        url = file_url(base, p)
        go = ""
        if url and p.lower().endswith(".pdf"):
            go = (f" <span class='m'>page <input type='number' min='1' max='{n}' "
                  f"onkeydown=\"if(event.key==='Enter')location.href='{html.escape(url, quote=True)}#page='+this.value\"> "
                  f"(Entrée)</span>")
        rows.append(f"<div class='r'><span class='f'>{link(url, p)}</span> "
                    f"<span class='m'>{n} {unit or 'unités'}{'s' if unit and n > 1 else ''}</span>{go}</div>")
    open(out, "w", encoding="utf-8").write(page_html("Sources du dossier", INTRO, "\n".join(rows)))
    print(f"Page écrite : {out} ({len(rows)} fichiers)")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 4 and a[0] == "sommaire":
        sommaire(sqlite3.connect(a[1]), a[2], a[3])
    else:
        print(__doc__); sys.exit(1)
