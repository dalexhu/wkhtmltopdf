"""Validate BuildKit output and assemble OCI layouts without rebuilding layers."""
import hashlib
import json
import os
from pathlib import Path
import sys

INDEX = "application/vnd.oci.image.index.v1+json"
REF = "org.opencontainers.image.ref.name"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def read(root, descriptor):
    data = (root / "blobs" / descriptor["digest"].replace(":", "/")).read_bytes()
    check(digest(data) == descriptor["digest"], "invalid blob digest")
    return json.loads(data)


def validate(root, arch):
    index = json.loads((root / "index.json").read_bytes())
    entries = index["manifests"]
    if len(entries) == 1 and entries[0]["mediaType"] == INDEX:
        entries = read(root, entries[0])["manifests"]
    image, = [m for m in entries if m.get("platform", {}).get("architecture") == arch]
    check(image["platform"]["os"] == "linux", "wrong OS")
    proof, = [m for m in entries if m != image]
    check(proof["annotations"]["vnd.docker.reference.digest"] == image["digest"], "wrong attachment")
    manifest = read(root, image)
    config = read(root, manifest["config"])
    check(config["architecture"] == arch and config["os"] == "linux", "wrong config")
    found = set()
    for layer in read(root, proof)["layers"]:
        statement = read(root, layer)
        check(any("sha256:" + s["digest"].get("sha256", "") == image["digest"]
                  for s in statement["subject"]), "wrong attestation subject")
        kind = statement["predicateType"]
        predicate = statement["predicate"]
        if kind == "https://spdx.dev/Document":
            check(any(p["name"] == "wkhtmltox" for p in predicate["packages"]), "missing wkhtmltox")
            found.add("SPDX")
        if kind in ("https://slsa.dev/provenance/v0.2", "https://slsa.dev/provenance/v1"):
            materials = predicate.get("materials") or predicate.get("buildDefinition", {}).get("resolvedDependencies")
            check(materials, "empty build provenance")
            found.add("SLSA")
    check(found == {"SPDX", "SLSA"}, "missing SBOM or provenance")
    print(arch, image["digest"], "SPDX + SLSA verified", file=sys.stderr)
    return [image, proof]


def layout(root, entries):
    data = json.dumps(dict(schemaVersion=2, mediaType=INDEX, manifests=entries)).encode()
    sha = digest(data)
    (root / "blobs" / sha.replace(":", "/")).write_bytes(data)
    descriptor = dict(mediaType=INDEX, digest=sha, size=len(data), annotations={REF: "bundle"})
    (root / "index.json").write_text(json.dumps(dict(schemaVersion=2, manifests=[descriptor])))
    print(sha)


if __name__ == "__main__":
    variant, *arches = sys.argv[1:]
    if len(arches) == 1:
        root = Path(f"{variant}-{arches[0]}")
        layout(root, validate(root, arches[0]))
    else:
        check(arches == ["amd64", "arm64"], "expected both architectures")
        root = Path(variant)
        (root / "blobs/sha256").mkdir(parents=True)
        (root / "oci-layout").write_text('{"imageLayoutVersion":"1.0.0"}')
        entries = []
        for arch in arches:
            source = Path(f"{variant}-{arch}")
            entries.extend(validate(source, arch))
            for blob in (source / "blobs/sha256").iterdir():
                dest = root / "blobs/sha256" / blob.name
                if not dest.exists():
                    os.link(blob, dest)
        layout(root, entries)
