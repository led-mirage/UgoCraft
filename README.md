# <img src="src/ugocraft/gui/assets/app-icon.ico" width="36"> UgoCraft

UgoCraftは、動画ファイルをアニメーションGIFへ変換するアプリケーションです。
PyWebView製のGUIとCLIの両方を利用できます。

[**Download v0.1.0 for Windows (x64)**](https://github.com/led-mirage/UgoCraft/releases/download/v0.1.0/UgoCraft-v0.1.0-windows-x64.zip)  
GUI版とCLI版を同梱しています。FFmpeg／ffprobeは別途必要です。

![UgoCraft GUI](docs/images/ugocraft-gui.png)

## 主な機能

- 動画ファイルの選択・ドラッグ＆ドロップ
- 入力動画の静止画プレビューとメタデータ表示
- 軽量・標準・高画質のプリセット
- 元動画に対する出力サイズ比率の指定
- 開始位置、変換時間、FPS、色数、最大フレーム数の調整
- FFmpegのパレット生成を利用したGIF変換
- ウィンドウの位置・サイズ・最大化状態の保存
- ブランドヘッダーの開閉状態の保存

## 動作要件

ソースコードから実行する場合は、次の環境が必要です。

- Python 3.11以降
- `ffmpeg`と`ffprobe`がPATHから実行できる環境

Windows向けEXEの通常ビルドにも、実行環境のPATH上に`ffmpeg.exe`と`ffprobe.exe`が必要です。
入力形式はFFmpeg／ffprobeが読み込める動画ファイルに対応します。代表的な形式はMP4、MOV、MKV、WebM、AVIなどです。

## セキュリティソフトによる警告について

Windows版はPyInstallerで作成した未署名の単一ファイルEXEです。そのため、Microsoft Defender SmartScreenや一部のウイルス対策ソフトで、未認識のアプリまたはマルウェアとして警告される場合があります。

VirusTotalの検出数や検出名は、リリースや検査時期によって変動します。警告が表示された場合は無条件に無視せず、公式GitHub Releasesからダウンロードしたファイルであることを確認してください。

本アプリのソースコードとビルド手順は公開されています。不安がある場合はEXEを実行せず、ソースコードを確認して自身でビルドしてください。

## セットアップ

仮想環境を作成し、GUI用の依存関係を含めてインストールします。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[gui]"
```

## GUI

次のコマンドで起動します。

```powershell
ugocraft-gui
```

入力動画は選択ボタン、または入力動画欄へのドラッグ＆ドロップで指定できます。
GUIはPyWebViewとバニラHTML/CSS/JavaScriptで構成されているため、Node.jsやフロントエンドのビルドは不要です。

## CLI

基本的な変換例:

```powershell
ugocraft path\to\video.ext
```

出力先を省略すると、入力動画と同じディレクトリに同名のGIFを作成します。

```powershell
ugocraft path\to\video.ext --output path\to\output.gif
ugocraft path\to\video.ext --preset balanced
ugocraft path\to\video.ext --scale 75
ugocraft path\to\video.ext --start 1.5 --duration 5 --fps 8 --width 480 --colors 128
```

既存ファイルを上書きする場合は`--force`を指定します。

```powershell
ugocraft path\to\video.ext --force
```

利用可能なオプションは次のコマンドで確認できます。

```powershell
ugocraft --help
```

## プリセット

| 名前 | GUI表示 | 元サイズ比 | 長辺上限 | FPS | 色数 | 最大フレーム数 |
|---|---|---:|---:|---:|---:|---:|
| `small` | 軽量 | 50% | 960px | 6 | 64 | 60 |
| `balanced` | 標準 | 75% | 1280px | 8 | 128 | 120 |
| `quality` | 高画質 | 100% | 1920px | 12 | 256 | 180 |

プリセットは元動画に対する比率で縦横を縮小し、長辺上限を超える場合はさらに縮小します。元動画より大きく拡大することはありません。
`--scale`は明示的な倍率、`--width`は最優先の固定幅指定です。

予定フレーム数が上限を超える場合は、指定範囲全体を収めるよう実効FPSを自動的に下げます。

## テスト

```powershell
python -m unittest discover -s tests -v
```

GUIの開発者ツールを有効にする場合:

```powershell
ugocraft-gui --debug
```

## Windows EXEのビルド

PyInstallerを含むビルド用依存関係をインストールし、ビルドスクリプトを実行します。

```powershell
python -m pip install -e ".[gui,build]"
.\scripts\build-exe.ps1
```

以下のファイルが生成されます。

- `dist\UgoCraft.exe`
- `dist\UgoCraftCLI.exe`
- `dist\README.txt`（Windows版利用者向け）
- `dist\LICENSE`
- `dist\THIRD_PARTY_NOTICES.md`
- `dist\licenses\`（第三者ライブラリのライセンス原文）
- `dist\UgoCraft-v0.1.0-windows-x64.zip`（配布用一式）

公開時はEXE単体ではなく、ライセンス関連ファイルを含むZIPを配布してください。通常ビルドにはFFmpegとffprobeは含まれないため、利用環境のPATH上に別途必要です。

`UgoCraft.exe`はGUI版、`UgoCraftCLI.exe`はコンソールから利用するCLI版です。配布用の`README.txt`は[`packaging/README.txt`](packaging/README.txt)を元に生成され、Pythonのセットアップ手順など開発者向け情報を含みません。

FFmpegとffprobeをEXEへ含める場合:

```powershell
.\scripts\build-exe.ps1 -BundleFFmpeg
```

FFmpeg同梱版を配布する場合は、使用したFFmpegバイナリのLGPL／GPL条件、ソース提供、著作権表示などを別途確認してください。誤配布を防ぐため、`-BundleFFmpeg`指定時は配布用ZIPを生成しません。

## ライセンス

UgoCraftは[MIT License](LICENSE)で公開されています。

Copyright (c) 2026 led-mirage

Windows EXEに含まれる第三者ソフトウェアについては、[Third-Party Notices](THIRD_PARTY_NOTICES.md)と[`licenses`](licenses/)を参照してください。

## バージョン履歴

### v0.1.0 (2026/12/20)

- 初回リリース
- FFmpegで読み込める動画ファイルからアニメーションGIFへの変換に対応
- CLIとPyWebView製GUIを追加
- 変換プリセット、詳細設定、ドラッグ＆ドロップに対応
- 入力動画の静止画プレビューに対応
- ウィンドウ状態とブランドヘッダーの開閉状態を保存
- PyInstallerによるWindows向けGUI／CLI単一ファイルEXEのビルドに対応
- 利用者向けREADMEと第三者ライセンスを含むリリースZIPの生成に対応
