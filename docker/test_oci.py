"""Negative tests for the release gate. Run with python3 docker/test_oci.py."""
import json
import tempfile
import unittest
from pathlib import Path

from oci import digest, layout, validate


class Attestations(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "blobs/sha256").mkdir(parents=True)
        platform = {"os": "linux", "architecture": "amd64"}
        self.image = self.blob({"config": self.blob(platform)})
        self.image["platform"] = platform
        subject = [{"digest": {"sha256": self.image["digest"].split(":")[1]}}]
        self.sbom = dict(subject=subject, predicateType="https://spdx.dev/Document",
                         predicate={"packages": [{"name": "wkhtmltox"}]})
        self.provenance = dict(subject=subject, predicateType="https://slsa.dev/provenance/v1",
                               predicate={"buildDefinition": {"resolvedDependencies": [{"uri": "debian"}]}})

    def blob(self, obj):
        data = json.dumps(obj).encode()
        sha = digest(data)
        (self.root / "blobs" / sha.replace(":", "/")).write_bytes(data)
        return {"digest": sha, "mediaType": "application/vnd.oci.image.manifest.v1+json"}

    def check_layout(self, *statements):
        proof = self.blob({"layers": [self.blob(s) for s in statements]})
        proof["annotations"] = {"vnd.docker.reference.digest": self.image["digest"]}
        layout(self.root, [self.image, proof])
        validate(self.root, "amd64")

    def test_valid(self):
        self.check_layout(self.sbom, self.provenance)

    def test_missing_provenance(self):
        with self.assertRaisesRegex(ValueError, "missing SBOM or provenance"):
            self.check_layout(self.sbom)

    def test_unrelated_subject(self):
        self.sbom["subject"] = [{"digest": {"sha256": "0" * 64}}]
        with self.assertRaisesRegex(ValueError, "wrong attestation subject"):
            self.check_layout(self.sbom, self.provenance)

    def test_missing_package(self):
        self.sbom["predicate"]["packages"] = []
        with self.assertRaisesRegex(ValueError, "missing wkhtmltox"):
            self.check_layout(self.sbom, self.provenance)


if __name__ == "__main__":
    unittest.main()
