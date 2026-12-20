# Third-party license files

This directory contains the license texts for third-party software distributed
inside the Windows executables. The files reflect the dependency versions used
for the UgoCraft 0.1.0 Windows build.

When a runtime dependency or Python version changes, update both this directory
and `THIRD_PARTY_NOTICES.md` before publishing a new binary release.

FFmpeg is not included in the standard UgoCraft distribution and is therefore
not covered by these files. A build produced with `-BundleFFmpeg` requires a
separate FFmpeg compliance review and must not be published as the standard
release archive.
