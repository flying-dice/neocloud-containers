#!/usr/bin/env python3
"""Build the qualified Linux Containers archive with its pinned Hyper client."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

from package_release import VERSION_TAG

SOURCE = Path(__file__).resolve().parents[1] / "app"
HYPER_ASSET = "neoc-hyper-0.1.0-x86_64-unknown-linux-gnu.tar.gz"
HYPER_SHA256 = "1bb54da5e7732fcd7923b17d533c26acd584360c941a377031ef414850f6811d"
NATIVE = "native/hyper.so"
TARGET = "linux_x64"


def public_assets() -> list[str]:
    """The built Svelte window (`npm run build`): its page, notices and hashed assets, relative to public/."""
    public = SOURCE / "public"
    assets = sorted(path.relative_to(public).as_posix() for path in public.rglob("*")
                    if path.is_file() and not any(part.startswith(".") for part in path.relative_to(public).parts))
    if "index.html" not in assets or not any(name.startswith("assets/") and name.endswith(".js") for name in assets):
        raise ValueError("Build the Containers window first (npm run build): app/public has no index.html and module.")
    return assets


def hyper_library(release: Path) -> bytes:
    if release.name != HYPER_ASSET or hashlib.sha256(release.read_bytes()).hexdigest() != HYPER_SHA256:
        raise ValueError(f"Expected the pinned Hyper release {HYPER_ASSET} ({HYPER_SHA256}).")
    with tarfile.open(release, "r:gz") as archive:
        manifest = json.load(archive.extractfile("manifest.json"))
        identity = manifest["name"], manifest["target"], manifest["abi"]
        if identity != ("hyper", "x86_64-unknown-linux-gnu", "neoc-module/1 luau/740 mlua/0.12.2"):
            raise ValueError("The Hyper release does not match the Containers runtime ABI.")
        member = archive.getmember(manifest["library"])
        if not member.isfile():
            raise ValueError("Expected a regular Hyper library file.")
        library = archive.extractfile(member).read()
    if not library.startswith(b"\x7fELF"):
        raise ValueError("Expected an ELF Hyper library.")
    return library


def build(tag: str, output: Path, neoc: str, release: Path) -> Path:
    if not VERSION_TAG.fullmatch(tag):
        raise ValueError("Use a version tag such as v1.2.3 or v1.2.3-rc.1.")
    version = tag[1:]
    assets = public_assets()
    library = hyper_library(release)
    digest = hashlib.sha256(library).hexdigest()
    archive_name = f"containers-{version}-{TARGET}.app.ntar"
    with tempfile.TemporaryDirectory(prefix="containers-release-") as scratch:
        root = Path(scratch)
        project = root / "containers"
        (project / "native").mkdir(parents=True)
        (project / "public").mkdir()
        (project / NATIVE).write_bytes(library)
        for filename in ("main.luau", "image_reference.luau", ".luaurc"):
            shutil.copyfile(SOURCE / filename, project / filename)
        for filename in assets:
            (project / "public" / filename).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(SOURCE / "public" / filename, project / "public" / filename)
        manifest = json.loads((SOURCE / "neocloud.json").read_text(encoding="utf-8"))
        source_version = manifest["version"]
        manifest["version"] = version
        (project / "neocloud.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        config = (SOURCE / "loom.config.luau").read_text(encoding="utf-8")
        version_field = f'version = "{source_version}"'
        if config.count(version_field) != 1:
            raise ValueError("The source manifests must agree on the Containers version.")
        config = config.replace(version_field, f'version = "{version}"', 1)
        (project / "loom.config.luau").write_text(config, encoding="utf-8")
        subprocess.run([
            neoc, "build", "--project", str(project), "--target", TARGET, "--out", str(root),
            "--sha256", f"{TARGET}:{NATIVE}={digest}",
        ], check=True)
        with tarfile.open(root / archive_name, "r:*") as archive:
            required = {NATIVE, "main.luau", "image_reference.luau", "neocloud.json", ".luaurc", *(f"public/{name}" for name in assets)}
            if missing := required.difference(archive.getnames()):
                raise ValueError(f"The sealed Containers archive is missing {', '.join(sorted(missing))}.")
            for name in sorted(required):
                if archive.extractfile(name).read() != (project / name).read_bytes():
                    raise ValueError(f"The sealed Containers archive changed {name}.")
        output.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / archive_name, output / archive_name)
    return (output / archive_name).resolve()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("output", type=Path)
    parser.add_argument("--neoc", default="neoc")
    parser.add_argument("--hyper", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(build(args.tag, args.output, args.neoc, args.hyper))
    except (OSError, ValueError, tarfile.TarError, subprocess.CalledProcessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
