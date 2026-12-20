param(
    [switch]$BundleFFmpeg
)

$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
$guiSpecPath = Join-Path $projectRoot 'packaging\ugocraft.spec'
$cliSpecPath = Join-Path $projectRoot 'packaging\ugocraft-cli.spec'
$distPath = Join-Path $projectRoot 'dist'
$projectLicensePath = Join-Path $projectRoot 'LICENSE'
$noticesPath = Join-Path $projectRoot 'THIRD_PARTY_NOTICES.md'
$licensesPath = Join-Path $projectRoot 'licenses'
$releaseReadmePath = Join-Path $projectRoot 'packaging\README.txt'
$distLicensePath = Join-Path $distPath 'LICENSE'
$distNoticesPath = Join-Path $distPath 'THIRD_PARTY_NOTICES.md'
$distLicensesPath = Join-Path $distPath 'licenses'
$distReadmePath = Join-Path $distPath 'README.txt'

if (-not (Test-Path -LiteralPath $pythonPath -PathType Leaf)) {
    throw 'The project virtual environment was not found. Create .venv first.'
}

foreach ($requiredFile in @(
    $guiSpecPath,
    $cliSpecPath,
    $projectLicensePath,
    $noticesPath,
    $releaseReadmePath
)) {
    if (-not (Test-Path -LiteralPath $requiredFile -PathType Leaf)) {
        throw "Required distribution file was not found: $requiredFile"
    }
}

if (-not (Test-Path -LiteralPath $licensesPath -PathType Container)) {
    throw "Third-party license directory was not found: $licensesPath"
}

$pyprojectPath = Join-Path $projectRoot 'pyproject.toml'
$versionMatch = [regex]::Match(
    (Get-Content -LiteralPath $pyprojectPath -Raw -Encoding UTF8),
    '(?m)^version\s*=\s*"([^"]+)"'
)
if (-not $versionMatch.Success) {
    throw 'Could not determine the application version from pyproject.toml.'
}
$projectVersion = $versionMatch.Groups[1].Value

$oldBundleValue = $env:UGOCRAFT_BUNDLE_FFMPEG
$oldFfmpegPath = $env:UGOCRAFT_FFMPEG_PATH
$oldFfprobePath = $env:UGOCRAFT_FFPROBE_PATH

try {
    if ($BundleFFmpeg) {
        $ffmpegCommand = Get-Command ffmpeg.exe -ErrorAction Stop
        $ffprobeCommand = Get-Command ffprobe.exe -ErrorAction Stop
        $env:UGOCRAFT_BUNDLE_FFMPEG = '1'
        $env:UGOCRAFT_FFMPEG_PATH = $ffmpegCommand.Source
        $env:UGOCRAFT_FFPROBE_PATH = $ffprobeCommand.Source
        Write-Warning 'Bundled FFmpeg has its own LGPL/GPL obligations. Verify the exact FFmpeg build before distribution.'
    }
    else {
        Remove-Item Env:UGOCRAFT_BUNDLE_FFMPEG -ErrorAction SilentlyContinue
        Remove-Item Env:UGOCRAFT_FFMPEG_PATH -ErrorAction SilentlyContinue
        Remove-Item Env:UGOCRAFT_FFPROBE_PATH -ErrorAction SilentlyContinue
    }

    Push-Location $projectRoot
    try {
        & $pythonPath -m PyInstaller --noconfirm --clean $guiSpecPath
        if ($LASTEXITCODE -ne 0) {
            throw "GUI PyInstaller build failed with exit code $LASTEXITCODE"
        }

        & $pythonPath -m PyInstaller --noconfirm --clean $cliSpecPath
        if ($LASTEXITCODE -ne 0) {
            throw "CLI PyInstaller build failed with exit code $LASTEXITCODE"
        }
    }
    finally {
        Pop-Location
    }

    Copy-Item -LiteralPath $projectLicensePath -Destination $distLicensePath -Force
    Copy-Item -LiteralPath $noticesPath -Destination $distNoticesPath -Force
    Copy-Item -LiteralPath $releaseReadmePath -Destination $distReadmePath -Force

    if (Test-Path -LiteralPath $distLicensesPath) {
        $distFullPath = [IO.Path]::GetFullPath($distPath).TrimEnd('\')
        $distLicensesFullPath = [IO.Path]::GetFullPath($distLicensesPath)
        if (-not $distLicensesFullPath.StartsWith($distFullPath + '\', [StringComparison]::OrdinalIgnoreCase)) {
            throw "Refusing to remove a license directory outside dist: $distLicensesFullPath"
        }
        Remove-Item -LiteralPath $distLicensesFullPath -Recurse -Force
    }
    Copy-Item -LiteralPath $licensesPath -Destination $distLicensesPath -Recurse -Force

    $guiExecutable = Get-Item -LiteralPath (Join-Path $distPath 'UgoCraft.exe')
    $cliExecutable = Get-Item -LiteralPath (Join-Path $distPath 'UgoCraftCLI.exe')
    Write-Output ("Built GUI: {0} ({1:N2} MiB)" -f $guiExecutable.FullName, ($guiExecutable.Length / 1MB))
    Write-Output ("Built CLI: {0} ({1:N2} MiB)" -f $cliExecutable.FullName, ($cliExecutable.Length / 1MB))
    if (-not $BundleFFmpeg) {
        $archivePath = Join-Path $distPath "UgoCraft-v$projectVersion-windows-x64.zip"
        Compress-Archive -LiteralPath @(
            $guiExecutable.FullName,
            $cliExecutable.FullName,
            $distReadmePath,
            $distLicensePath,
            $distNoticesPath,
            $distLicensesPath
        ) -DestinationPath $archivePath -CompressionLevel Optimal -Force
        Write-Output "Release archive: $archivePath"
        Write-Output 'Note: This build requires ffmpeg.exe and ffprobe.exe on PATH.'
    }
    else {
        Write-Warning 'No release archive was generated. Complete the FFmpeg license compliance review before distributing this build.'
    }
}
finally {
    if ($null -eq $oldBundleValue) { Remove-Item Env:UGOCRAFT_BUNDLE_FFMPEG -ErrorAction SilentlyContinue } else { $env:UGOCRAFT_BUNDLE_FFMPEG = $oldBundleValue }
    if ($null -eq $oldFfmpegPath) { Remove-Item Env:UGOCRAFT_FFMPEG_PATH -ErrorAction SilentlyContinue } else { $env:UGOCRAFT_FFMPEG_PATH = $oldFfmpegPath }
    if ($null -eq $oldFfprobePath) { Remove-Item Env:UGOCRAFT_FFPROBE_PATH -ErrorAction SilentlyContinue } else { $env:UGOCRAFT_FFPROBE_PATH = $oldFfprobePath }
}
