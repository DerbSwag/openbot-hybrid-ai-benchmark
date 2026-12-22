
# Licensing and dependency inventory

This project's MIT notice remains in `LICENSE`. Bootstrap downloads public wheels to ignored local storage. The repository does not vendor these packages or runtime images.

| Component | Pin | License / notice evidence |
| --- | --- | --- |
| attrs | 25.4.0 | Wheel metadata MIT; `licenses/LICENSE` |
| jsonschema | 4.25.1 | Wheel metadata MIT; `licenses/COPYING` |
| jsonschema-specifications | 2025.9.1 | Wheel metadata MIT; `licenses/COPYING` |
| referencing | 0.36.2 | Wheel metadata MIT; `licenses/COPYING` |
| rpds-py | 0.30.0 | Linux x86_64 CPython 3.14 wheel metadata MIT; `licenses/LICENSE` |
| pip (bootstrap / offline installer) | 25.2 | Wheel metadata MIT; retain bundled notices in `licenses/`, including notices for vendored components under their own licenses |
| actions/checkout | `11bd71901bbe5b1630ceea73d27597364c9af683` | MIT license at the pinned source |
| Docker Official Python image | Python 3.14.4 slim Bookworm, Linux amd64 digest in the workflow | CPython uses the PSF License Agreement and historical notices; all 97 Debian OS packages and `/usr/share/doc/*/copyright` references are inventoried in [os-package-licenses.md](os-package-licenses.md) |

The two lockfiles pin exact wheel hashes for the supported platform. Keep copyright and permission notices if redistributing MIT components, preserve the Python notices and Debian `/usr/share/doc/*/copyright` notices, and satisfy copyleft source-offer obligations documented in [os-package-licenses.md](os-package-licenses.md) before redistributing an image or wheelhouse. No redistribution is included in Phase 1B. Re-run the OS package inventory whenever the pinned image digest changes. This inventory is not a vulnerability audit or an independent acceptance review.
