# Third-Party Notices

UgoCraft's standard Windows release includes third-party software. UgoCraft
itself is licensed under the MIT License in `LICENSE`; the components below
remain subject to their respective licenses.

The complete license texts are distributed in the `licenses` directory.

## Runtime components

| Component | Version | License | License file | Source |
|---|---:|---|---|---|
| CPython | 3.14.11 | PSF License and incorporated software licenses | `licenses/Python-3.14.11.txt` | <https://www.python.org/> |
| OpenSSL | 3.5.10 | Apache License 2.0 | `licenses/OpenSSL-3.5.10.txt` | <https://www.openssl.org/> |
| pywebview | 6.2.1 | BSD 3-Clause | `licenses/pywebview-6.2.1.txt` | <https://github.com/r0x0r/pywebview> |
| pythonnet | 3.2.1 | MIT | `licenses/pythonnet-3.2.1.txt` | <https://github.com/pythonnet/pythonnet> |
| clr-loader | 0.3.1 | MIT | `licenses/clr-loader-0.3.1.txt` | <https://github.com/pythonnet/clr-loader> |
| proxy_tools | 0.1.0 | BSD 2-Clause | `licenses/proxy-tools-0.1.0.txt` | <https://github.com/jtushman/proxy_tools> |
| Bottle | 0.13.5 | MIT | `licenses/bottle-0.13.5.txt` | <https://bottlepy.org/> |
| typing_extensions | 4.16.0 | PSF License | `licenses/typing-extensions-4.16.0.txt` | <https://github.com/python/typing_extensions> |
| CFFI | 2.1.1 | MIT-0 | `licenses/cffi-2.1.1.txt` | <https://cffi.readthedocs.io/> |
| pycparser | 3.12 | BSD 3-Clause | `licenses/pycparser-3.12.txt` | <https://github.com/eliben/pycparser> |
| packaging | 26.4 | Apache 2.0 or BSD 2-Clause | `licenses/packaging-26.4/` | <https://github.com/pypa/packaging> |
| setuptools | 84.2.1 | MIT | `licenses/setuptools-84.2.1.txt` | <https://github.com/pypa/setuptools> |
| Microsoft Edge WebView2 SDK | 1.0.3856.49 | BSD 3-Clause | `licenses/Microsoft-WebView2-1.0.3856.49.txt` | <https://www.nuget.org/packages/Microsoft.Web.WebView2/> |

Setuptools contains vendored libraries under additional permissive licenses.
Their license texts are provided in `licenses/setuptools-vendored/`.

## Build tooling

PyInstaller is used to create the executable but is not a runtime component
requiring attribution in the generated application. PyInstaller's bootloader
exception permits generated executables to be distributed under the
application's chosen license, subject to the licenses of bundled dependencies.

## FFmpeg

FFmpeg and ffprobe are not included in the standard UgoCraft executables or
release archive. Users install them separately. A non-standard build produced
with `scripts/build-exe.ps1 -BundleFFmpeg` has additional LGPL/GPL compliance
requirements and is not covered by this notice.
