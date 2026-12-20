UgoCraft v0.1.0
================

動画ファイルをアニメーションGIFへ変換するWindows 64-bit向けアプリケーションです。


【同梱ファイル】

UgoCraft.exe
  GUI版です。通常はこちらを使用してください。

UgoCraftCLI.exe
  コマンドライン版です。PowerShellまたはコマンドプロンプトから実行します。

LICENSE
  UgoCraft本体のMIT Licenseです。

THIRD_PARTY_NOTICES.md / licenses\
  同梱している第三者ソフトウェアの通知とライセンス原文です。


【動作要件】

- Windows 10／11 64-bit
- ffmpeg.exeとffprobe.exeをPATHから実行できる環境
- GUI版ではMicrosoft Edge WebView2 Runtime

この配布物にFFmpegとffprobeは含まれていません。
FFmpeg公式サイトから入手し、binフォルダーをWindowsのPATHへ追加してください。

https://ffmpeg.org/download.html

PowerShellまたはコマンドプロンプトで次のコマンドが成功すれば利用できます。

  ffmpeg -version
  ffprobe -version


【セキュリティソフトによる警告について】

Windows版はPyInstallerで作成した未署名の単一ファイルEXEです。
そのため、Microsoft Defender SmartScreenや一部のウイルス対策ソフトで、
未認識のアプリまたはマルウェアとして警告される場合があります。

VirusTotalの検出数や検出名は、リリースや検査時期によって変動します。
警告が表示された場合は無条件に無視せず、公式GitHub Releasesから
ダウンロードしたファイルであることを確認してください。

本アプリのソースコードとビルド手順は公開されています。
不安がある場合はEXEを実行せず、ソースコードを確認して自身でビルドしてください。


【GUI版の使い方】

1. UgoCraft.exeを起動します。
2. 入力動画を選択するか、入力動画欄へドラッグ＆ドロップします。
3. プリセットや変換範囲などを設定します。
4. 「GIFに変換」を押します。

入力形式はFFmpegが読み込める動画に対応します。
代表的な形式はMP4、MOV、MKV、WebM、AVIなどです。


【CLI版の使い方】

基本的な変換:

  UgoCraftCLI.exe "C:\Videos\input.mp4"

出力先を指定:

  UgoCraftCLI.exe "C:\Videos\input.mp4" -o "C:\Videos\output.gif"

高画質プリセット:

  UgoCraftCLI.exe "C:\Videos\input.mp4" --preset quality

元動画の75%で出力:

  UgoCraftCLI.exe "C:\Videos\input.mp4" --scale 75

開始位置と変換時間を指定:

  UgoCraftCLI.exe "C:\Videos\input.mp4" --start 1.5 --duration 5

既存のGIFを上書き:

  UgoCraftCLI.exe "C:\Videos\input.mp4" --force

出力先を省略すると、入力動画と同じフォルダーへ同名のGIFを作成します。
既存ファイルは--forceを指定しない限り上書きしません。

すべてのオプションを確認:

  UgoCraftCLI.exe --help

終了コード:

  0    正常終了
  1    入力、設定、FFmpegまたは変換処理のエラー
  130  Ctrl+Cによる中断


【設定ファイル】

GUIのウィンドウ位置、サイズなどは次のファイルへ保存されます。

  %APPDATA%\UgoCraft\window-state.json


【ライセンス】

UgoCraft is licensed under the MIT License.
Copyright (c) 2026 led-mirage

第三者ソフトウェアについてはTHIRD_PARTY_NOTICES.mdとlicensesフォルダーを
参照してください。
