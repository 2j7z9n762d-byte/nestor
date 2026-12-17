#!/usr/bin/env python3
"""Décompresser une archive .zip de sources dans un sous-dossier à son nom.

Usage: extract_zip.py ARCHIVE.zip [DOSSIER_CIBLE]

- Cible par défaut : un dossier à côté de l'archive, du même nom sans .zip
  (« lot.zip » → « lot/ ») ; s'il existe déjà, « lot 2 », « lot 3 »…
- Ne garde que les PDF, EPUB, TXT et MD ; ignore __MACOSX et les fichiers cachés.
- N'écrase jamais un fichier ; refuse les chemins qui sortiraient du dossier cible,
  les fichiers de plus de 400 Mo et les fichiers chiffrés.
- Ne supprime ni ne déplace l'archive : c'est l'étape suivante, à faire à part.
Écrit en Python standard, pour tourner aussi sur l'ordinateur de l'utilisateur.
"""
import os, sys, shutil, zipfile

EXTS = {".pdf", ".epub", ".txt", ".md"}
MAX = 400 * 1024 * 1024


def main():
    if len(sys.argv) not in (2, 3):
        print(__doc__); sys.exit(1)
    arc = sys.argv[1]
    if len(sys.argv) == 3:
        dest = sys.argv[2]
    else:
        base = os.path.splitext(arc)[0]
        dest, n = base, 2
        while os.path.exists(dest):
            dest, n = f"{base} {n}", n + 1
    root = os.path.realpath(dest)
    kept, skipped = [], []
    with zipfile.ZipFile(arc) as z:
        for info in z.infolist():
            name = info.filename.replace("\\", "/")
            parts = [p for p in name.split("/") if p not in ("", ".")]
            if info.is_dir() or not parts:
                continue
            ext = os.path.splitext(parts[-1])[1].lower()
            if ext not in EXTS or "__MACOSX" in parts or any(p.startswith(".") for p in parts):
                continue
            if ".." in parts or ":" in parts[0]:
                skipped.append(f"{name} (chemin refusé)"); continue
            if info.flag_bits & 0x1:
                skipped.append(f"{name} (protégé par mot de passe)"); continue
            if info.file_size > MAX:
                skipped.append(f"{name} (plus de 400 Mo)"); continue
            out = os.path.realpath(os.path.join(root, *parts))
            if not out.startswith(root + os.sep):
                skipped.append(f"{name} (chemin refusé)"); continue
            if os.path.exists(out):
                skipped.append(f"{name} (existe déjà, non écrasé)"); continue
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with z.open(info) as fi, open(out, "wb") as fo:
                shutil.copyfileobj(fi, fo)
            kept.append(os.path.relpath(out, root))
    print(f"Dossier : {dest}")
    print(f"Extraits : {len(kept)}")
    for k in kept:
        print("  +", k)
    if skipped:
        print("Non extraits :")
        for s in skipped:
            print("  -", s)
    if not kept and os.path.isdir(root) and not os.listdir(root):
        os.rmdir(root)
        print("Aucun fichier utile : dossier vide retiré.")


if __name__ == "__main__":
    main()
