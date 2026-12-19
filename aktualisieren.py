"""Ein neues lokales Update prüfen, als ZIP sichern und als eigene Runde öffnen."""

VERSION="13"
TITEL=f"Inselwelt {VERSION} · Unter dem Sternenhimmel"


def update():
    from pathlib import Path
    import subprocess
    import sys
    import time
    from zipfile import ZipFile, ZIP_DEFLATED

    folder=Path(__file__).resolve().parent
    python=Path(sys.executable)
    subprocess.run([python,"-B","-m","unittest","-q"],cwd=folder,check=True)

    # Nur die Spieldateien einpacken. Bereits gespeicherte Runden und Pakete bleiben bestehen.
    files=[p for p in folder.iterdir() if p.is_file() and p.suffix in (".py",".cmd",".md")]
    for subdir in ("assets","art"):
        files.extend(p for p in (folder/subdir).rglob("*")
                     if p.is_file() and "__pycache__" not in p.parts and p.suffix!=".pyc")
    archive=folder.parent/f"Inselwelt-{VERSION}.zip"
    revision=1
    while archive.exists():
        revision+=1
        archive=folder.parent/f"Inselwelt-{VERSION}-{revision}.zip"
    with ZipFile(archive,"x",ZIP_DEFLATED) as package:
        for path in sorted(files):
            package.write(path,path.relative_to(folder.parent).as_posix())
    with ZipFile(archive) as package:
        for path in files:
            if package.read(path.relative_to(folder.parent).as_posix())!=path.read_bytes():
                raise ValueError(f"{path.name} stimmt im ZIP nicht mit der Spieldatei überein.")
    print(f"{archive.name} · {len(files)} Dateien geprüft.",flush=True)

    # Ein Fenster pro fertigem Update. Keine laufenden Spiele schließen oder neu laden.
    window=python.with_name("pythonw.exe")
    start=[window if window.exists() else python,"-B","spiel.py"]
    if "--erde" in sys.argv:
        start.append("--erde")
    game=subprocess.Popen(start,
                          cwd=folder,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL)
    time.sleep(3)
    if game.poll() is not None:
        raise RuntimeError("Das neue Spielfenster wurde vorzeitig geschlossen.")
    print(f"{TITEL} · Prozess {game.pid}",flush=True)


if __name__=="__main__":
    update()
