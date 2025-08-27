import sys
import requests
import smtplib
import configparser
import logging
import socket
from datetime import datetime
from email.mime.text import MIMEText
from pathlib import Path
from PyQt5 import QtWidgets, QtGui, QtCore

import os

# PyInstallerでビルドされた場合のパス処理
if getattr(sys, 'frozen', False):
    # PyInstallerでビルドされた場合
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # Pythonスクリプトとして実行された場合
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CONFIG_FILE = os.path.join(BASE_DIR, "config.ini")
IP_FILE = Path(os.path.join(BASE_DIR, "last_ip.txt"))
LOG_FILE = os.path.join(BASE_DIR, "ip_watcher.log")

# ログ設定
def setup_logger():
    logger = logging.getLogger('ip_watcher')
    logger.setLevel(logging.INFO)
    
    # ファイルハンドラー
    try:
        file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        
        # フォーマッター
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        
        logger.addHandler(file_handler)
        
        # テスト書き込み
        logger.info("ログファイル初期化完了")
    except Exception as e:
        # コンソールに出力
        print(f"ログファイル作成エラー: {e}")
        print(f"ログファイルパス: {LOG_FILE}")
    
    return logger

logger = setup_logger()

# 設定読み込み
def load_config():
    config = configparser.ConfigParser()
    try:
        config.read(CONFIG_FILE, encoding="utf-8")
        logger.info(f"設定ファイルを読み込みました: {CONFIG_FILE}")
        return config
    except Exception as e:
        logger.error(f"設定ファイルの読み込みエラー: {e}")
        raise

# マシン名取得
def get_machine_name():
    try:
        machine_name = socket.gethostname()
        logger.info(f"マシン名取得成功: {machine_name}")
        return machine_name
    except Exception as e:
        logger.error(f"マシン名取得エラー: {e}")
        return "不明なマシン"

# グローバルIP取得
def get_global_ip(config):
    url = config["General"]["ip_service_url"]
    try:
        response = requests.get(url, timeout=10)
        ip = response.text.strip()
        logger.info(f"グローバルIP取得成功: {ip}")
        return ip
    except Exception as e:
        logger.error(f"グローバルIP取得エラー: {e}")
        raise

# メール送信
def send_mail(config, new_ip, old_ip):
    try:
        smtp_server = config["Email"]["smtp_server"]
        smtp_port = int(config["Email"]["smtp_port"])
        from_addr = config["Email"]["from_addr"]
        password = config["Email"]["password"]
        to_addr = config["Email"]["to_addr"]

        machine_name = get_machine_name()
        subject = f"グローバルIP変更通知 - {machine_name}"
        body = f"マシン名: {machine_name}\n新しいIP: {new_ip}\n以前のIP: {old_ip}"

        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = from_addr
        msg["To"] = to_addr

        logger.info(f"メール送信開始: {to_addr}")
        with smtplib.SMTP_SSL(smtp_server, smtp_port) as server:
            server.login(from_addr, password)
            server.send_message(msg)
        logger.info(f"メール送信成功: {new_ip} -> {to_addr}")
    except Exception as e:
        logger.error(f"メール送信エラー: {e}")
        raise

# タスクトレイ常駐アプリ
class TrayApp(QtWidgets.QSystemTrayIcon):
    def __init__(self, config, icon, parent=None):
        super().__init__(icon, parent)
        self.config = config
        self.setToolTip("IP監視アプリ")
        
        logger.info("IP監視アプリを開始")
        
        menu = QtWidgets.QMenu(parent)

        check_action = menu.addAction("今すぐ確認")
        check_action.triggered.connect(self.check_ip)

        quit_action = menu.addAction("終了")
        quit_action.triggered.connect(self.quit_app)

        self.setContextMenu(menu)
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.check_ip)

        interval_sec = int(self.config["General"]["check_interval"])
        logger.info(f"監視間隔: {interval_sec}秒")
        self.timer.start(interval_sec * 1000)  # msに変換

        self.check_ip()  # 起動時に一度チェック

    def check_ip(self):
        logger.info("IP確認開始")
        try:
            current_ip = get_global_ip(self.config)
            last_ip = IP_FILE.read_text().strip() if IP_FILE.exists() else ""
            
            logger.info(f"現在のIP: {current_ip}, 前回のIP: {last_ip if last_ip else '(初回)'}")
            
            if current_ip != last_ip:
                IP_FILE.write_text(current_ip)
                logger.info(f"IPが変更されました: {last_ip} -> {current_ip}")
                
                if last_ip:  # 初回は送らない
                    try:
                        send_mail(self.config, current_ip, last_ip)
                        if self.config["General"].getboolean("notify"):
                            self.showMessage("IP変更検出",
                                             f"新しいIP: {current_ip}",
                                             self.Information)
                    except Exception as e:
                        logger.error(f"IP変更通知エラー: {e}")
                        if self.config["General"].getboolean("notify"):
                            self.showMessage("メール送信エラー", str(e), self.Critical)
                else:
                    logger.info("初回起動のためメール送信をスキップ")
            else:
                logger.info("IPに変更なし")
        except Exception as e:
            logger.error(f"IP確認エラー: {e}")
            if self.config["General"].getboolean("notify"):
                self.showMessage("エラー", str(e), self.Critical)
    
    def quit_app(self):
        logger.info("IP監視アプリを終了")
        QtWidgets.qApp.quit()

def main():
    try:
        logger.info("=== IP監視アプリケーション開始 ===")
        config = load_config()
        app = QtWidgets.QApplication(sys.argv)
        app.setQuitOnLastWindowClosed(False)
        
        # デフォルトアイコンを作成
        icon = QtGui.QIcon()
        if icon.isNull():
            # 16x16の青い四角形アイコンを作成
            pixmap = QtGui.QPixmap(16, 16)
            pixmap.fill(QtGui.QColor(0, 100, 200))
            icon = QtGui.QIcon(pixmap)
        
        tray_icon = TrayApp(config, icon)
        tray_icon.show()
        logger.info("GUI起動完了")
        sys.exit(app.exec_())
    except Exception as e:
        logger.error(f"アプリケーション起動エラー: {e}")
        raise

if __name__ == "__main__":
    main()
