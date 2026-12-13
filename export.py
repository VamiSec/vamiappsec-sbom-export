"""Download an existing VamiAppSec release SBOM using its document ID."""

import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


FORMATS = {
    "spdx": ("application/spdx+json", "spdx.json"),
    "cyclonedx": ("application/vnd.cyclonedx+json", "cdx.json"),
}


def export():
    base = os.environ.get("VAMIAPPSEC_BASE_URL", "").rstrip("/")
    token = os.environ.get("VAMIAPPSEC_TOKEN", "")
    document_id = os.environ.get("VAMIAPPSEC_SBOM_ID", "")
    fmt = os.environ.get("VAMIAPPSEC_SBOM_FORMAT", "spdx")
    origin = urlsplit(base)
    if origin.scheme != "https" or not origin.hostname or origin.username is not None or origin.query or origin.fragment:
        raise ValueError("Set VAMIAPPSEC_BASE_URL to the HTTPS address of your VamiAppSec deployment.")
    if not token:
        raise ValueError("Set VAMIAPPSEC_TOKEN to a valid workspace bearer token with report export access.")
    if not re.fullmatch(r"[1-9][0-9]*", document_id):
        raise ValueError("Set VAMIAPPSEC_SBOM_ID to the positive numeric ID of an existing document.")
    if fmt not in FORMATS:
        raise ValueError("Choose spdx or cyclonedx for VAMIAPPSEC_SBOM_FORMAT.")

    media_type, extension = FORMATS[fmt]
    target_dir = Path("vamiappsec-sbom")
    if target_dir.is_symlink():
        raise ValueError("The SBOM output directory must be a regular directory in the job workspace.")
    target_dir.mkdir(exist_ok=True)
    target = target_dir / f"sbom-{document_id}.{extension}"
    url = f"{base}/api/sboms/{document_id}/export?format={fmt}"
    request = Request(url, headers={"Authorization": f"Bearer {token}", "Accept": media_type})
    opener = build_opener(NoRedirect())
    temporary = None
    try:
        with opener.open(request, timeout=60) as response:
            if response.headers.get_content_type() != media_type:
                raise ValueError("The server returned a different content type than the requested SBOM format.")
            with tempfile.NamedTemporaryFile(dir=target_dir, delete=False) as buffer:
                temporary = Path(buffer.name)
                shutil.copyfileobj(response, buffer)
        with temporary.open("rb") as buffer:
            document = json.load(buffer)
        if not isinstance(document, dict):
            raise ValueError("The downloaded SBOM is not a JSON object.")
        if fmt == "spdx" and not str(document.get("spdxVersion", "")).startswith("SPDX-"):
            raise ValueError("Missing SPDX version in the downloaded document.")
        if fmt == "cyclonedx" and document.get("bomFormat") != "CycloneDX":
            raise ValueError("Missing CycloneDX format marker in the downloaded document.")
        temporary.replace(target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return target


if __name__ == "__main__":
    try:
        print(export())
    except HTTPError as error:
        sys.exit(f"VamiAppSec export returned HTTP {error.code}.")
    except (OSError, URLError, ValueError) as error:
        sys.exit(f"VamiAppSec export failed. {error}")
