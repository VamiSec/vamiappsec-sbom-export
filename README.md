# VamiAppSec Release SBOM Export

<img src="https://vamiappsec.com/assets/logo/logo-vamiappsec-symbol.png" alt="VamiAppSec" width="72">

Download the original software bill of materials retained for a VamiAppSec release into a GitHub Actions job. Choose SPDX JSON or CycloneDX JSON and pass the resulting file to the next step. [VamiAppSec SBOM documentation](https://vamiappsec.com/sbom)

## Use the action

Run the action on a trusted Linux runner with Bash and Python 3.8 or later. Set `VAMIAPPSEC_BASE_URL` as a repository or environment variable for your own VamiAppSec deployment. Store `VAMIAPPSEC_TOKEN` as a GitHub Actions secret and set `VAMIAPPSEC_SBOM_ID` to the numeric document ID of the release you want to retrieve.

```yaml
jobs:
  release-inventory:
    runs-on: ubuntu-latest
    permissions: {}
    steps:
      - name: Download the release SBOM
        id: inventory
        uses: VamiSec/vamiappsec-sbom-export@v1.0.0
        with:
          base-url: ${{ vars.VAMIAPPSEC_BASE_URL }}
          token: ${{ secrets.VAMIAPPSEC_TOKEN }}
          sbom-id: ${{ vars.VAMIAPPSEC_SBOM_ID }}
          format: spdx
```

The `file` output is a relative path such as `vamiappsec-sbom/sbom-17.spdx.json`. Later steps can pass `${{ steps.inventory.outputs.file }}` to their artifact storage or release process. The default format is `spdx`. Set `format: cyclonedx` for CycloneDX JSON.

## Permissions and data

VamiAppSec authenticates the bearer token against its workspace and requires report export access for the selected document. The token must still be valid when the job runs. Configure the base URL yourself. The client sends the token only to that HTTPS address, refuses redirects, and downloads the report with a single authenticated GET. The job reports the file path. Inventory contents and the token are not written to the log.

The requested format must already exist for the release. A missing file, an expired token, or insufficient workspace access makes the job fail. Access to a VamiAppSec workspace is required. [Deployment options](https://trust.vamiappsec.com/en/)

## Development

Run `python3 test_export.py` to exercise format handling, HTTP request construction, failure and redirect handling against offline fixtures. The package uses the Python standard library. The source of this GitHub Action is available under the MIT license. [MIT license](LICENSE)
