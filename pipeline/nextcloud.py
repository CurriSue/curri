#!/usr/bin/env python3
import argparse
import base64
import json
import mimetypes
import os
import posixpath
import re
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

MATERIAL_TYPES = {"link", "pdf", "audio", "video"}


class NextcloudError(RuntimeError):
    pass


def normalise_remote_path(path):
    parts = []
    for part in path.replace("\\", "/").split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            raise ValueError("Remote-Pfade dürfen kein '..' enthalten.")
        parts.append(part)
    return "/".join(parts)


def material_url_is_safe(url):
    if re.match(r"^https?://", url, re.IGNORECASE):
        return True
    return re.match(r"^(?:\.\/|\.\.\/|material\/|files\/|\/(?!\/))", url) is not None


def validate_materialien(materials):
    if not isinstance(materials, list):
        raise ValueError("Materialien müssen eine JSON-Liste sein.")
    for entry in materials:
        if not isinstance(entry, dict):
            raise ValueError("Jedes Material muss ein JSON-Objekt sein.")
        for field in ("id", "blockId", "titel", "url"):
            if not isinstance(entry.get(field), str) or not entry[field]:
                raise ValueError(f"Materialfeld '{field}' fehlt oder ist ungültig.")
        if entry.get("typ") not in MATERIAL_TYPES:
            raise ValueError(f"Unbekannter Materialtyp: {entry.get('typ')!r}")
        if not material_url_is_safe(entry["url"]):
            raise ValueError(f"Unsichere Material-URL: {entry['url']!r}")
    return materials


def load_materialien(path):
    if not path.exists():
        return []
    return validate_materialien(json.loads(path.read_text(encoding="utf-8")))


def write_materialien(path, materials):
    validate_materialien(materials)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(materials, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def school_html(html, materials, fach_skripte=()):
    validate_materialien(materials)
    payload = json.dumps(materials, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    marker = '<div id="app"></div>'
    if marker not in html:
        raise ValueError("Der HTML-Marker für die Schulversion fehlt.")
    teile = [f"<script>window.SCHULVERSION = true; window.SCHULMATERIALIEN = {payload};</script>"]
    teile.extend(f"<script>{skript}</script>" for skript in fach_skripte)
    return html.replace(marker, marker + "".join(teile), 1)


def lade_fach_skripte(data_directory):
    """Liefert die gebauten Fachdaten (data/*.js) zum Einbetten in Ein-Datei-Exporte."""
    if not data_directory.exists():
        raise ValueError(
            f"Fachdaten fehlen: {data_directory} — bitte zuerst pipeline/build.py ausführen."
        )
    skripte = [path.read_text(encoding="utf-8") for path in sorted(data_directory.glob("*.js"))]
    if not skripte:
        raise ValueError(
            f"Keine Fachdaten in {data_directory} — bitte zuerst pipeline/build.py ausführen."
        )
    return skripte


def safe_filename(name):
    filename = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(name).name).strip("._")
    if not filename:
        raise ValueError("Der Dateiname ist ungültig.")
    return filename


class NextcloudClient:
    def __init__(self, base_url, username, password, root="/Lernpfad", opener=None, timeout=30):
        if not base_url.startswith("https://"):
            raise ValueError("NEXTCLOUD_URL muss mit https:// beginnen.")
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.root = normalise_remote_path(root)
        self.authorization = "Basic " + base64.b64encode(f"{username}:{password}".encode()).decode()
        self.opener = opener or urllib.request.build_opener()
        self.timeout = timeout

    def _full_path(self, remote_path):
        return posixpath.join(self.root, remote_path) if remote_path else self.root

    def _url(self, full_path):
        user = urllib.parse.quote(self.username, safe="")
        path = urllib.parse.quote(full_path, safe="/")
        return f"{self.base_url}/remote.php/dav/files/{user}/{path}"

    def _request(self, method, full_path, data=None, content_type=None):
        headers = {"Authorization": self.authorization}
        if data is not None:
            headers["Content-Type"] = content_type or "application/octet-stream"
        request = urllib.request.Request(
            self._url(full_path), data=data, headers=headers, method=method
        )
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as error:
            if method == "MKCOL" and error.code == 405:
                return 405, b""
            raise NextcloudError(f"Nextcloud {method} failed with HTTP {error.code}") from error
        except urllib.error.URLError as error:
            raise NextcloudError(f"Nextcloud {method} failed: {error.reason}") from error

    def _ensure_full_collection(self, full_path):
        if not full_path:
            return
        parent = posixpath.dirname(full_path)
        if parent and parent != full_path:
            self._ensure_full_collection(parent)
        status, _ = self._request("MKCOL", full_path)
        if status not in (201, 204, 405):
            raise NextcloudError(f"Nextcloud MKCOL failed with HTTP {status}")

    def ensure_collection(self, remote_path=""):
        self._ensure_full_collection(self._full_path(remote_path))

    def upload_bytes(self, remote_path, data, content_type="application/octet-stream"):
        full_path = self._full_path(remote_path)
        self._ensure_full_collection(posixpath.dirname(full_path))
        status, _ = self._request("PUT", full_path, data, content_type)
        if status not in (200, 201, 204):
            raise NextcloudError(f"Nextcloud PUT failed with HTTP {status}")

    def upload_file(self, local_path, remote_path):
        content_type = mimetypes.guess_type(local_path.name)[0] or "application/octet-stream"
        self.upload_bytes(remote_path, local_path.read_bytes(), content_type)

    def upload_directory(self, local_directory, remote_directory):
        if not local_directory.exists():
            return 0
        count = 0
        for path in sorted(local_directory.rglob("*")):
            if not path.is_file() or path.is_symlink():
                continue
            relative = path.relative_to(local_directory).as_posix()
            self.upload_file(path, posixpath.join(remote_directory, relative))
            count += 1
        return count


def client_from_env():
    names = ("NEXTCLOUD_URL", "NEXTCLOUD_USERNAME", "NEXTCLOUD_APP_PASSWORD")
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        raise NextcloudError("Fehlende Umgebungsvariablen: " + ", ".join(missing))
    return NextcloudClient(
        os.environ["NEXTCLOUD_URL"],
        os.environ["NEXTCLOUD_USERNAME"],
        os.environ["NEXTCLOUD_APP_PASSWORD"],
        os.environ.get("NEXTCLOUD_ROOT", "/Lernpfad"),
    )


def create_local_export(html_path, materials_path, output_path, material_directory=None, data_directory=None):
    materials = load_materialien(materials_path)
    fach_skripte = lade_fach_skripte(data_directory) if data_directory else []
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        school_html(html_path.read_text(encoding="utf-8"), materials, fach_skripte), encoding="utf-8"
    )
    if material_directory and material_directory.exists():
        target = output_path.parent / "material"
        if material_directory.resolve() != target.resolve():
            shutil.copytree(material_directory, target, dirs_exist_ok=True)
    return output_path


def add_export_arguments(parser):
    parser.add_argument("--html", type=Path, default=Path("pipeline/dist/lernpfad.html"))
    parser.add_argument("--materials", type=Path, default=Path("pipeline/dist/materialien.json"))
    parser.add_argument("--material-dir", type=Path, default=Path("pipeline/dist/material"))
    parser.add_argument("--data-dir", type=Path, default=Path("pipeline/dist/data"))


def build_parser():
    parser = argparse.ArgumentParser(description="Lernpfad-Schulversionen und Nextcloud-Export")
    commands = parser.add_subparsers(dest="command", required=True)

    local = commands.add_parser("local-export", help="Schulversion lokal ohne Nextcloud erstellen")
    add_export_arguments(local)
    local.add_argument("--output", type=Path, default=Path("pipeline/dist/lernpfad-schulversion.html"))

    export = commands.add_parser("export", help="Schulversion und Materialien nach Nextcloud hochladen")
    add_export_arguments(export)

    add_file = commands.add_parser("add-file", help="Mediendatei nach Nextcloud hochladen und verlinken")
    add_file.add_argument("--file", type=Path, required=True)
    add_file.add_argument("--block-id", required=True)
    add_file.add_argument("--title", required=True)
    add_file.add_argument("--type", choices=sorted(MATERIAL_TYPES), required=True)
    add_file.add_argument("--materials", type=Path, default=Path("pipeline/dist/materialien.json"))
    add_file.add_argument("--material-dir", type=Path, default=Path("pipeline/dist/material"))
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "local-export":
            output = create_local_export(args.html, args.materials, args.output, args.material_dir, args.data_dir)
            print(f"Lokale Schulversion geschrieben: {output}")
            return 0

        if args.command == "add-file":
            filename = safe_filename(args.file.name)
            remote_path = posixpath.join("material", filename)
            client_from_env().upload_file(args.file, remote_path)
            materials = load_materialien(args.materials)
            url = remote_path
            materials = [
                entry for entry in materials
                if not (entry["blockId"] == args.block_id and entry["url"] == url)
            ]
            materials.append({
                "id": uuid.uuid4().hex,
                "blockId": args.block_id,
                "typ": args.type,
                "titel": args.title,
                "url": url,
                "quelle": "nextcloud",
            })
            write_materialien(args.materials, materials)
            args.material_dir.mkdir(parents=True, exist_ok=True)
            local_target = args.material_dir / filename
            if args.file.resolve() != local_target.resolve():
                shutil.copy2(args.file, local_target)
            print(f"Material hochgeladen und verlinkt: {url}")
            return 0

        materials = load_materialien(args.materials)
        lade_fach_skripte(args.data_dir)  # prüft, dass die Fachdaten gebaut wurden
        html = school_html(args.html.read_text(encoding="utf-8"), materials)
        client = client_from_env()
        client.upload_bytes("lernpfad.html", html.encode("utf-8"), "text/html; charset=utf-8")
        anzahl_daten = client.upload_directory(args.data_dir, "data")
        client.upload_bytes(
            "materialien.json",
            json.dumps(materials, ensure_ascii=False, indent=2).encode("utf-8"),
            "application/json; charset=utf-8",
        )
        count = client.upload_directory(args.material_dir, "material")
        print(f"Nextcloud-Export abgeschlossen: lernpfad.html, data/ ({anzahl_daten} Dateien), materialien.json, {count} Mediendateien.")
        return 0
    except (NextcloudError, OSError, ValueError) as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
