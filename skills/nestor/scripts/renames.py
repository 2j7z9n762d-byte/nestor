#!/usr/bin/env python3
"""Renommer proprement les fichiers de sources, sans perdre l'index.

Usage:
  renames.py infos INDEX_DB [--all]        fichiers aux noms peu lisibles, avec leurs premières lignes
  renames.py check PLAN.tsv                vérifie le plan et affiche les commandes « mv »
  renames.py index INDEX_DB PLAN.tsv       reporte les nouveaux noms dans l'index (après les « mv »)

PLAN.tsv : une ligne par fichier, « ancien chemin<TAB>nouveau chemin », relatifs au dossier.
Forme des noms : « Auteur - Titre court - année.ext » (voir SKILL.md). Caractères admis :
lettres (accents compris), chiffres, espaces et . _ -
"""
import os, re, sys, sqlite3

OK_CHARS = re.compile(r"^[\w .\-]+$")
CLEAN = re.compile(r"^[^\W\d_][\w'’ ,.\-]*? - .+ - \d{4}")


def looks_messy(path):
    base = os.path.splitext(os.path.basename(path))[0]
    return not CLEAN.match(base)


def read_plan(p):
    plan = []
    for n, line in enumerate(open(p, encoding="utf-8"), 1):
        line = line.rstrip("\n")
        if not line.strip() or line.startswith("#"):
            continue
        if line.count("\t") != 1:
            sys.exit(f"Ligne {n} : il faut « ancien<TAB>nouveau »")
        plan.append(tuple(x.strip() for x in line.split("\t")))
    return plan


def check(plan):
    errors, seen = [], set()
    olds = {o for o, _ in plan}
    for old, new in plan:
        if "!/" in old:
            errors.append(f"{old} : fichier dans une archive, décompresser d'abord"); continue
        if os.path.dirname(old) != os.path.dirname(new):
            errors.append(f"{old} : le renommage ne doit pas changer de dossier")
        if os.path.splitext(old)[1].lower() != os.path.splitext(new)[1].lower():
            errors.append(f"{new} : l'extension change")
        base = os.path.basename(new)
        if not OK_CHARS.match(base) or base.startswith((".", " ")) or base.endswith((" ", ".")):
            errors.append(f"{new} : caractère non admis (garder lettres, chiffres, espaces, . _ -)")
        if len(base) > 120:
            errors.append(f"{new} : nom trop long ({len(base)} caractères, 120 au plus)")
        key = new.lower()
        if key in seen:
            errors.append(f"{new} : deux fichiers auraient le même nom")
        seen.add(key)
    return errors


def q(s):
    return "'" + s.replace("'", "'\\''") + "'"


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(1)
    cmd = a[0]
    if cmd == "infos" and len(a) >= 2:
        db = sqlite3.connect(a[1])
        for (p,) in db.execute("SELECT path FROM files WHERE path NOT LIKE '%.zip' ORDER BY path"):
            if "--all" not in a and not looks_messy(p):
                continue
            row = db.execute("SELECT text FROM chunks WHERE path=? ORDER BY page LIMIT 1", (p,)).fetchone()
            head = re.sub(r"\s+", " ", row[0])[:500] if row else "(pas de texte)"
            print(f"== {p}\n   {head}\n")
    elif cmd == "check" and len(a) == 2:
        plan = read_plan(a[1])
        errs = check(plan)
        if errs:
            print("Plan refusé :"); [print("  -", e) for e in errs]; sys.exit(2)
        print(f"Plan correct : {len(plan)} fichiers. Commandes à lancer dans le dossier (mv -n n'écrase rien) :")
        for old, new in plan:
            if old != new:
                print(f"mv -n -- {q(old)} {q(new)}")
    elif cmd == "index" and len(a) == 3:
        db = sqlite3.connect(a[1])
        plan = read_plan(a[2])
        errs = check(plan)
        if errs:
            print("Plan refusé :"); [print("  -", e) for e in errs]; sys.exit(2)
        done = 0
        for old, new in plan:
            if old == new:
                continue
            if db.execute("SELECT 1 FROM files WHERE path=?", (new,)).fetchone():
                print(f"  ! {new} existe déjà dans l'index, ligne sautée"); continue
            n = db.execute("UPDATE files SET path=? WHERE path=?", (new, old)).rowcount
            db.execute("UPDATE chunks SET path=? WHERE path=?", (new, old))
            if n:
                done += 1
            else:
                print(f"  ? {old} absent de l'index (il sera indexé sous son nouveau nom)")
        db.commit()
        print(f"Index mis à jour : {done} fichiers renommés.")
    else:
        print(__doc__); sys.exit(1)


if __name__ == "__main__":
    main()
