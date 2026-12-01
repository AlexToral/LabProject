"""Descarga el dataset desde un bucket de Cloudflare R2 a una carpeta local.

R2 es compatible con la API de S3, así que se usa boto3 con el endpoint de R2.

Configuración (variables de entorno o archivo .env en la raíz del repositorio):
    R2_ACCOUNT_ID         ID de la cuenta de Cloudflare
    R2_ACCESS_KEY_ID      Access Key ID de un token de R2 (solo lectura)
    R2_SECRET_ACCESS_KEY  Secret Access Key del mismo token
    R2_BUCKET             Nombre del bucket
    R2_PREFIX             (opcional) Subcarpeta del dataset dentro del bucket
    DATA_DIR              (opcional) Carpeta de destino, por defecto ./data

Uso:
    python ml/src/download_dataset.py            # descarga lo nuevo o modificado
    python ml/src/download_dataset.py --dry-run  # solo muestra qué descargaría

Volver a ejecutarlo solo descarga los objetos nuevos o modificados: el estado
(ETag y tamaño de cada objeto) se guarda en DATA_DIR/.r2_state.json y la lista
de archivos en DATA_DIR/MANIFEST.csv.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Iterable, Iterator

REPO_ROOT = Path(__file__).resolve().parents[2]
STATE_FILE = ".r2_state.json"
MANIFEST_FILE = "MANIFEST.csv"
REQUIRED_VARS = ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET")


@dataclass(frozen=True)
class RemoteObject:
    key: str
    size: int
    etag: str
    last_modified: str


def load_dotenv(path: Path) -> None:
    """Carga KEY=VALUE desde un .env sin sobrescribir variables ya definidas."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.split(" #", 1)[0].strip().strip('"').strip("'")
        os.environ.setdefault(key.strip(), value)


def make_client(account_id: str, access_key: str, secret_key: str):
    import boto3
    from botocore.config import Config

    return boto3.client(
        "s3",
        endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name="auto",
        config=Config(
            signature_version="s3v4",
            retries={"max_attempts": 5, "mode": "standard"},
            # Evita cabeceras de checksum por defecto que R2 no siempre acepta.
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
        ),
    )


def list_objects(client, bucket: str, prefix: str) -> Iterator[RemoteObject]:
    paginator = client.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get("Contents", []):
            if obj["Key"].endswith("/"):  # marcadores de "carpeta"
                continue
            yield RemoteObject(
                key=obj["Key"],
                size=int(obj["Size"]),
                etag=obj["ETag"].strip('"'),
                last_modified=obj["LastModified"].isoformat(),
            )


def local_path_for(key: str, prefix: str, dest: Path) -> Path:
    """Ruta local de un objeto, quitando el prefijo y sin salir de `dest`."""
    relative = key[len(prefix):] if prefix and key.startswith(prefix) else key
    parts = PurePosixPath(relative.lstrip("/")).parts
    if not parts or any(part in ("..", ".") for part in parts) or ":" in parts[0]:
        raise ValueError(f"Clave no válida o insegura: {key!r}")
    target = dest.joinpath(*parts).resolve()
    if not target.is_relative_to(dest.resolve()):
        raise ValueError(f"La clave sale de la carpeta de destino: {key!r}")
    return target


def is_up_to_date(obj: RemoteObject, target: Path, state: dict) -> bool:
    entry = state.get(obj.key)
    return (
        target.is_file()
        and target.stat().st_size == obj.size
        and entry is not None
        and entry.get("etag") == obj.etag
    )


def load_state(dest: Path) -> dict:
    try:
        return json.loads((dest / STATE_FILE).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_state(dest: Path, state: dict) -> None:
    tmp = dest / (STATE_FILE + ".tmp")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True), encoding="utf-8")
    tmp.replace(dest / STATE_FILE)


def write_manifest(dest: Path, objects: Iterable[RemoteObject], prefix: str) -> None:
    with (dest / MANIFEST_FILE).open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["path", "size", "etag", "last_modified"])
        for obj in sorted(objects, key=lambda o: o.key):
            rel = local_path_for(obj.key, prefix, dest).relative_to(dest.resolve())
            writer.writerow([rel.as_posix(), obj.size, obj.etag, obj.last_modified])


def download(client, bucket: str, obj: RemoteObject, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".part")
    try:
        client.download_file(bucket, obj.key, str(tmp))
        if tmp.stat().st_size != obj.size:
            raise OSError(f"tamaño inesperado ({tmp.stat().st_size} != {obj.size})")
        tmp.replace(target)
    finally:
        tmp.unlink(missing_ok=True)


def sync(client, bucket: str, prefix: str, dest: Path, dry_run: bool = False) -> dict:
    if not dry_run:
        dest.mkdir(parents=True, exist_ok=True)
    state = load_state(dest)
    stats = {"total": 0, "downloaded": 0, "skipped": 0, "failed": 0, "bytes": 0}
    seen: list[RemoteObject] = []

    for obj in list_objects(client, bucket, prefix):
        stats["total"] += 1
        stats["bytes"] += obj.size
        try:
            target = local_path_for(obj.key, prefix, dest)
        except ValueError as exc:
            print(f"  [error] {exc}", file=sys.stderr)
            stats["failed"] += 1
            continue
        if is_up_to_date(obj, target, state):
            stats["skipped"] += 1
            seen.append(obj)
            continue
        if dry_run:
            print(f"  [descargaría] {obj.key} ({format_size(obj.size)})")
            stats["downloaded"] += 1
            continue
        try:
            download(client, bucket, obj, target)
        except Exception as exc:  # noqa: BLE001 - se reporta y se sigue con el resto
            print(f"  [error] {obj.key}: {exc}", file=sys.stderr)
            stats["failed"] += 1
            continue
        state[obj.key] = {"etag": obj.etag, "size": obj.size}
        seen.append(obj)
        stats["downloaded"] += 1
        print(f"  [ok] {obj.key} ({format_size(obj.size)})")
        if stats["downloaded"] % 50 == 0:
            save_state(dest, state)  # permite reanudar si se interrumpe

    if not dry_run:
        save_state(dest, state)
        write_manifest(dest, seen, prefix)
    return stats


def format_size(num: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if num < 1024:
            return f"{num:.1f} {unit}"
        num /= 1024
    return f"{num:.1f} TB"


def main(argv: list[str] | None = None) -> int:
    load_dotenv(REPO_ROOT / ".env")

    parser = argparse.ArgumentParser(description="Descarga el dataset desde Cloudflare R2.")
    parser.add_argument("--prefix", default=os.environ.get("R2_PREFIX", ""),
                        help="subcarpeta del bucket (por defecto R2_PREFIX)")
    parser.add_argument("--dest", default=os.environ.get("DATA_DIR", str(REPO_ROOT / "data")),
                        help="carpeta de destino (por defecto DATA_DIR o ./data)")
    parser.add_argument("--dry-run", action="store_true",
                        help="mostrar qué se descargaría sin descargar nada")
    args = parser.parse_args(argv)

    missing = [name for name in REQUIRED_VARS if not os.environ.get(name)]
    if missing:
        print(f"Faltan variables de entorno: {', '.join(missing)}. "
              "Agrégalas a .env (ver .env.example).", file=sys.stderr)
        return 2

    dest = Path(args.dest)
    if not dest.is_absolute():
        dest = REPO_ROOT / dest
    bucket = os.environ["R2_BUCKET"]
    client = make_client(os.environ["R2_ACCOUNT_ID"], os.environ["R2_ACCESS_KEY_ID"],
                         os.environ["R2_SECRET_ACCESS_KEY"])

    print(f"Sincronizando r2://{bucket}/{args.prefix} -> {dest}")
    stats = sync(client, bucket, args.prefix, dest, dry_run=args.dry_run)
    verb = "por descargar" if args.dry_run else "descargados"
    print(f"\n{stats['total']} objetos ({format_size(stats['bytes'])}): "
          f"{stats['downloaded']} {verb}, {stats['skipped']} ya actualizados, "
          f"{stats['failed']} con error.")
    return 1 if stats["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
