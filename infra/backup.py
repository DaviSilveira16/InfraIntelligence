"""Cópias completas do banco local para um arquivo novo."""

import argparse
import hashlib
import os
import sqlite3
from contextlib import closing, contextmanager
from getpass import getpass
from pathlib import Path
from tempfile import NamedTemporaryFile

from .server import DB


def verify(db):
    if (
        db.execute("PRAGMA user_version").fetchone()[0] not in (1, 2, 3, 4)
        or db.execute("PRAGMA integrity_check").fetchone()[0] != "ok"
        or db.execute("PRAGMA foreign_key_check").fetchone()
    ):
        raise ValueError("Esquema ou integridade inválidos.")
    for raw, digest in db.execute(
        "SELECT raw,json_extract(meta,'$.sha256') FROM datasets"
    ):
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Hash de origem divergente.")
    if db.execute("PRAGMA user_version").fetchone()[0] >= 2:
        for raw, digest in db.execute(
            "SELECT original,json_extract(snapshot,'$.sha256') FROM studies"
        ):
            if raw is None or hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError("Hash de estudo divergente.")


@contextmanager
def new_file(target):
    """Publique somente depois de fechar e conferir a cópia."""
    target.parent.mkdir(exist_ok=True, parents=True)
    if target.exists():
        raise FileExistsError(target)
    with NamedTemporaryFile(
        dir=target.parent, prefix=".infra-", suffix=".tmp", delete=False
    ) as handle:
        temporary = Path(handle.name)
    try:
        yield temporary
        os.link(temporary, target)
    finally:
        temporary.unlink()


def copy_database(source, target):
    with closing(
        sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)
    ) as src:
        verify(src)
        with new_file(target) as temporary, closing(sqlite3.connect(temporary)) as dst:
            src.backup(dst)
            verify(dst)


MAGIC = b"INFRABACKUP\x01"
MAX_SEALED = 128 * 1024**2


def cipher(password, salt):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

    if not 12 <= len(password) <= 1024:
        raise ValueError("Use uma frase-senha de 12 a 1.024 caracteres.")
    key = Scrypt(salt=salt, length=32, n=2**17, r=8, p=1).derive(
        password.encode("utf8")
    )
    return AESGCM(key)


def seal(source, target, password):
    with closing(
        sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)
    ) as src:
        pages = src.execute("PRAGMA page_count").fetchone()[0]
        size = src.execute("PRAGMA page_size").fetchone()[0]
        if pages * size > MAX_SEALED:
            raise ValueError("O limite de cópia criptografada em memória é 128 MiB.")
        with closing(sqlite3.connect(":memory:")) as snapshot:
            src.backup(snapshot)
            verify(snapshot)
            plain = snapshot.serialize()
    payload = encrypt_payload(plain, password)
    with new_file(target) as temporary, temporary.open("wb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def encrypt_payload(plain, password):
    if len(plain) > MAX_SEALED:
        raise ValueError("O limite de cópia criptografada em memória é 128 MiB.")
    salt, nonce = os.urandom(16), os.urandom(12)
    header = MAGIC + salt + nonce
    return header + cipher(password, salt).encrypt(nonce, plain, header)


def decrypt_payload(payload, password):
    from cryptography.exceptions import InvalidTag

    length = len(MAGIC) + 28
    if (
        not length + 16 < len(payload) <= MAX_SEALED + length + 16
        or payload[: len(MAGIC)] != MAGIC
    ):
        raise ValueError("Arquivo ou tamanho incompatível com esta versão do backup.")
    header = payload[:length]
    salt, nonce = header[len(MAGIC) : -12], header[-12:]
    try:
        return cipher(password, salt).decrypt(nonce, payload[length:], header)
    except InvalidTag as exc:
        raise ValueError("Senha incorreta ou cópia criptografada alterada.") from exc


def restore_payload(raw, target):
    with closing(sqlite3.connect(":memory:")) as snapshot:
        snapshot.deserialize(raw)
        verify(snapshot)
        with new_file(target) as temporary, closing(sqlite3.connect(temporary)) as dst:
            snapshot.backup(dst)
            verify(dst)


def unseal(source, target, password):
    with source.open("rb") as stream:
        payload = stream.read(MAX_SEALED + len(MAGIC) + 45)
    restore_payload(decrypt_payload(payload, password), target)


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("operation", choices=["backup", "restore", "seal", "unseal"])
    args.add_argument("file", type=Path)
    request = args.parse_args()
    if request.operation == "backup":
        copy_database(DB, request.file)
    elif request.operation == "restore":
        copy_database(request.file, DB)
    else:
        password = getpass("Frase-senha da cópia: ")
        if request.operation == "seal":
            if password != getpass("Confirme a frase-senha: "):
                args.error("As frases-senha diferem.")
            seal(DB, request.file, password)
        else:
            unseal(request.file, DB, password)
