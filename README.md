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

## Azure Pipelines

In Azure DevOps Services, add a GitHub service connection with read access to `VamiSec/vamiappsec-sbom-export`. Replace `YOUR_GITHUB_CONNECTION` below with its name and authorize it for the pipeline. In the pipeline's **Variables** settings, enter your deployment URL as `VAMIAPPSEC_BASE_URL` and the existing release document ID as `VAMIAPPSEC_SBOM_ID`. Add the workspace token as `VAMIAPPSEC_TOKEN` and select **Keep this value secret**.

Save this as `azure-pipelines.yml` in your own repository. It checks out the public export client at the exact commit used for [v1.0.0](https://github.com/VamiSec/vamiappsec-sbom-export/commit/8c2800653e0e4483eaee8fa246a1ecf630186f53). Run the pipeline manually from a trusted branch. Select **spdx** or **cyclonedx** at queue time, then download **vamiappsec-release-sbom** under the run's published artifacts.

```yaml
trigger: none
pr: none

parameters:
  - name: sbomFormat
    displayName: SBOM format
    type: string
    default: spdx
    values: [spdx, cyclonedx]

resources:
  repositories:
    - repository: exportClient
      type: github
      name: VamiSec/vamiappsec-sbom-export
      endpoint: YOUR_GITHUB_CONNECTION
      ref: 8c2800653e0e4483eaee8fa246a1ecf630186f53

pool:
  vmImage: ubuntu-latest

steps:
  - checkout: exportClient
    path: s/vamiappsec-export
    persistCredentials: false
  - task: UsePythonVersion@0
    inputs:
      versionSpec: '3.12'
  - bash: python3 export.py
    displayName: Download existing release SBOM
    workingDirectory: $(Pipeline.Workspace)/s/vamiappsec-export
    env:
      VAMIAPPSEC_BASE_URL: $(VAMIAPPSEC_BASE_URL)
      VAMIAPPSEC_SBOM_ID: $(VAMIAPPSEC_SBOM_ID)
      VAMIAPPSEC_TOKEN: $(VAMIAPPSEC_TOKEN)
      VAMIAPPSEC_SBOM_FORMAT: ${{ parameters.sbomFormat }}
  - publish: $(Pipeline.Workspace)/s/vamiappsec-export/vamiappsec-sbom
    artifact: vamiappsec-release-sbom
```

## Permissions and data

VamiAppSec authenticates the bearer token against its workspace and requires report export access for the selected document. The token must still be valid when the job runs. Configure the base URL yourself. The client sends the token only to that HTTPS address, refuses redirects, and downloads the report with a single authenticated GET. The job reports the file path. Inventory contents and the token are not written to the log.

The requested format must already exist for the release. A missing file, an expired token, or insufficient workspace access makes the job fail. Access to a VamiAppSec workspace is required. [Deployment options](https://trust.vamiappsec.com/en/)

## Development

Run `python3 test_export.py` to exercise format handling, HTTP request construction, failure and redirect handling against offline fixtures. The package uses the Python standard library. The source of this GitHub Action is available under the MIT license. [MIT license](LICENSE)
