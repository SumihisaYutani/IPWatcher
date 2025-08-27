# IP監視アプリケーション

グローバルIPアドレスの変更を監視し、変更時にメール通知を送信するWindowsアプリケーションです。

## 機能

- グローバルIPアドレスの定期的な監視
- IP変更時の自動メール通知
- マシン名を含む通知機能
- タスクトレイ常駐
- システム通知（オプション）
- 設定ファイルによる柔軟な設定

## 使用方法

### 1. 設定ファイル (config.ini) の編集

```ini
[General]
; チェック間隔（秒単位）
check_interval = 600

; グローバルIP確認用のURL
ip_service_url = https://api.ipify.org

; Windows通知を出すかどうか
notify = true

[Email]
; SMTPサーバ設定
smtp_server = smtp.gmail.com
smtp_port = 465

; 送信元アドレス
from_addr = youraddress@gmail.com

; アプリパスワード
password = your_app_password

; 通知を受け取るアドレス
to_addr = notifyaddress@example.com
```

### 2. アプリケーションの実行

- `ip_watcher.exe` を実行
- タスクトレイにアイコンが表示されます
- 右クリックメニューから「今すぐ確認」または「終了」が選択できます

## 通知内容

IP変更時に以下の内容でメールが送信されます：

- **件名**: `グローバルIP変更通知 - [マシン名]`
- **本文**: 
  ```
  マシン名: [マシン名]
  新しいIP: [新IP]
  以前のIP: [旧IP]
  ```

## ファイル構成

- `ip_watcher.py` - メインプログラム
- `config.ini` - 設定ファイル
- `build_config.spec` - PyInstallerビルド設定
- `last_ip.txt` - 前回のIP記録（自動生成）
- `ip_watcher.log` - ログファイル（自動生成）

## ビルド方法

```bash
pyinstaller build_config.spec
```

実行ファイルは `dist/ip_watcher.exe` に生成されます。

## 更新履歴

### v1.1
- マシン名を通知に含める機能を追加
- メール件名と本文にマシン名を表示

### v1.0
- 初回リリース
- IP監視とメール通知機能