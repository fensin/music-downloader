import sys
import os
import re
from pathlib import Path
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtWebEngineWidgets import *

# Импортируем библиотеку yandex-music
from yandex_music import Client

# Подавляем предупреждения WebEngine
import warnings
warnings.filterwarnings("ignore")
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--disable-logging --disable-gpu"
os.environ["QT_LOGGING_RULES"] = "*.debug=false;*.warning=false"

class YandexMusicDownloader(QMainWindow):
    def __init__(self):
        super().__init__()
        self.token = None
        self.client = None
        self.download_folder = str(Path.home() / "Music" / "YandexMusic")
        self.init_ui()
        self.load_saved_token()
        
    def init_ui(self):
        self.setWindowTitle("🎵 Яндекс Музыка Downloader")
        self.setGeometry(100, 100, 950, 750)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(15)
        
        # Верхняя панель
        top_panel = QHBoxLayout()
        
        self.auth_btn = QPushButton("🔑 Авторизация")
        self.auth_btn.setFixedHeight(40)
        self.auth_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                border-radius: 5px;
                font-size: 13px;
            }
            QPushButton:hover { background-color: #45a049; }
            QPushButton:disabled { background-color: #cccccc; }
        """)
        self.auth_btn.clicked.connect(self.auth)
        top_panel.addWidget(self.auth_btn)
        
        self.auth_status = QLabel("❌ Не авторизован")
        self.auth_status.setStyleSheet("font-weight: bold; color: #ff4444;")
        top_panel.addWidget(self.auth_status)
        
        top_panel.addStretch()
        
        self.check_token_btn = QPushButton("🔍 Проверить токен")
        self.check_token_btn.setFixedHeight(40)
        self.check_token_btn.clicked.connect(self.check_token)
        top_panel.addWidget(self.check_token_btn)
        
        self.folder_btn = QPushButton("📁 Папка загрузки")
        self.folder_btn.setFixedHeight(40)
        self.folder_btn.clicked.connect(self.select_folder)
        top_panel.addWidget(self.folder_btn)
        
        layout.addLayout(top_panel)
        
        # Папка загрузки
        folder_layout = QHBoxLayout()
        folder_layout.addWidget(QLabel("📂 Сохранять в:"))
        self.folder_label = QLabel(self.download_folder)
        self.folder_label.setStyleSheet("color: #666; background: #f0f0f0; padding: 5px; border-radius: 3px;")
        self.folder_label.setWordWrap(True)
        folder_layout.addWidget(self.folder_label)
        layout.addLayout(folder_layout)
        
        # Ввод ссылки
        input_layout = QHBoxLayout()
        input_layout.addWidget(QLabel("🔗 Ссылка:"))
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Вставьте ссылку на трек или плейлист")
        self.url_input.setMinimumHeight(35)
        input_layout.addWidget(self.url_input)
        layout.addLayout(input_layout)
        
        # Кнопки загрузки
        download_layout = QHBoxLayout()
        
        self.download_btn = QPushButton("⬇️ Скачать трек")
        self.download_btn.setFixedHeight(40)
        self.download_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                font-weight: bold;
                border-radius: 5px;
                font-size: 14px;
            }
            QPushButton:hover { background-color: #1976D2; }
            QPushButton:disabled { background-color: #cccccc; }
        """)
        self.download_btn.clicked.connect(self.download_track)
        self.download_btn.setEnabled(False)
        download_layout.addWidget(self.download_btn)
        
        self.download_playlist_btn = QPushButton("📋 Скачать плейлист")
        self.download_playlist_btn.setFixedHeight(40)
        self.download_playlist_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                font-weight: bold;
                border-radius: 5px;
                font-size: 14px;
            }
            QPushButton:hover { background-color: #F57C00; }
            QPushButton:disabled { background-color: #cccccc; }
        """)
        self.download_playlist_btn.clicked.connect(self.download_playlist)
        self.download_playlist_btn.setEnabled(False)
        download_layout.addWidget(self.download_playlist_btn)
        
        layout.addLayout(download_layout)
        
        # Настройки качества
        quality_layout = QHBoxLayout()
        quality_layout.addWidget(QLabel("🎚️ Качество:"))
        
        self.quality_combo = QComboBox()
        self.quality_combo.addItems(["192 kbps (MP3)", "320 kbps (MP3)", "Lossless (FLAC)"])
        self.quality_combo.setCurrentIndex(1)
        quality_layout.addWidget(self.quality_combo)
        
        quality_layout.addStretch()
        
        self.cover_check = QCheckBox("🎨 Встраивать обложку")
        self.cover_check.setChecked(True)
        quality_layout.addWidget(self.cover_check)
        
        self.tags_check = QCheckBox("🏷️ Добавить теги")
        self.tags_check.setChecked(True)
        quality_layout.addWidget(self.tags_check)
        
        layout.addLayout(quality_layout)
        
        # Прогресс-бар
        self.progress = QProgressBar()
        self.progress.setValue(0)
        self.progress.setVisible(False)
        self.progress.setStyleSheet("""
            QProgressBar {
                border: 2px solid #ddd;
                border-radius: 5px;
                text-align: center;
                height: 20px;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
                border-radius: 5px;
            }
        """)
        layout.addWidget(self.progress)
        
        # Лог
        log_label = QLabel("📝 Лог операций:")
        log_label.setStyleSheet("font-weight: bold; margin-top: 10px;")
        layout.addWidget(log_label)
        
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                font-family: 'Consolas', monospace;
                font-size: 12px;
                border-radius: 5px;
                padding: 10px;
            }
        """)
        self.log.setMinimumHeight(200)
        layout.addWidget(self.log)
        
        clear_btn = QPushButton("🗑️ Очистить лог")
        clear_btn.setFixedHeight(30)
        clear_btn.clicked.connect(lambda: self.log.clear())
        layout.addWidget(clear_btn)
        
        # WebView
        self.webview = QWebEngineView()
        self.webview.urlChanged.connect(self.on_url_changed)
        self.webview.hide()
        
        self.statusBar().showMessage("✅ Готов к работе")
        
        self.setStyleSheet("""
            QMainWindow { background-color: #f5f5f5; }
            QLabel { font-size: 13px; }
            QLineEdit {
                border: 2px solid #ddd;
                border-radius: 5px;
                padding: 5px;
                font-size: 13px;
            }
            QLineEdit:focus { border: 2px solid #2196F3; }
            QComboBox {
                padding: 5px;
                border: 1px solid #ddd;
                border-radius: 3px;
                min-width: 150px;
            }
            QCheckBox { font-size: 13px; }
        """)
        
    def load_saved_token(self):
        try:
            with open("token.txt", "r") as f:
                self.token = f.read().strip()
                if self.token:
                    self.init_client()
                    self.download_btn.setEnabled(True)
                    self.download_playlist_btn.setEnabled(True)
                    self.auth_status.setText("✅ Авторизован")
                    self.auth_status.setStyleSheet("font-weight: bold; color: #4CAF50;")
                    self.log.append("✅ Токен загружен из файла")
                    self.statusBar().showMessage("✅ Авторизован")
        except:
            pass
    
    def init_client(self):
        try:
            self.client = Client(self.token).init()
            self.log.append("✅ Клиент Яндекс Музыки инициализирован")
        except Exception as e:
            self.log.append(f"❌ Ошибка инициализации клиента: {str(e)}")
            self.client = None
            
    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Выберите папку для загрузки", self.download_folder)
        if folder:
            self.download_folder = folder
            self.folder_label.setText(folder)
            self.log.append(f"📁 Папка загрузки изменена: {folder}")
            
    def check_token(self):
        if not self.token:
            self.log.append("❌ Токен не найден. Авторизуйтесь!")
            return
        try:
            if self.client:
                account = self.client.account_status()
                self.log.append("✅ Токен валидный")
                if account:
                    self.log.append(f"👤 Пользователь: {account.display_name}")
        except Exception as e:
            self.log.append(f"❌ Ошибка проверки токена: {str(e)}")
            self.token = None
            self.auth_status.setText("❌ Токен устарел")
            self.auth_status.setStyleSheet("font-weight: bold; color: #ff4444;")
            self.download_btn.setEnabled(False)
            self.download_playlist_btn.setEnabled(False)
            
    def auth(self):
        self.auth_btn.setEnabled(False)
        self.log.append("🔄 Открываем страницу авторизации...")
        
        if self.webview.isVisible():
            self.webview.close()
            self.webview.hide()
        
        auth_url = "https://oauth.yandex.ru/authorize?response_type=token&client_id=23cabbbdc6cd418abb4b39c32c41195d"
        
        self.webview.show()
        self.webview.setWindowTitle("🔑 Войдите в Яндекс Музыку")
        self.webview.resize(700, 800)
        self.webview.load(QUrl(auth_url))
        
        x = self.x() + (self.width() - 700) // 2
        y = self.y() + (self.height() - 800) // 2
        self.webview.move(x, y)
        
    def on_url_changed(self, url):
        url_str = url.toString()
        
        if "access_token" in url_str:
            token = url_str.split("access_token=")[1].split("&")[0]
            self.token = token
            
            self.log.append("✅ Токен получен успешно!")
            self.auth_status.setText("✅ Авторизован")
            self.auth_status.setStyleSheet("font-weight: bold; color: #4CAF50;")
            self.statusBar().showMessage("✅ Авторизован")
            self.auth_btn.setEnabled(True)
            self.download_btn.setEnabled(True)
            self.download_playlist_btn.setEnabled(True)
            
            with open("token.txt", "w") as f:
                f.write(token)
            
            self.init_client()
            
            self.webview.close()
            self.webview.hide()
            
    def download_track(self):
        """Скачивание трека"""
        if not self.client:
            self.log.append("❌ Клиент не инициализирован. Авторизуйтесь!")
            return
            
        url = self.url_input.text().strip()
        if not url:
            self.log.append("❌ Введите ссылку на трек!")
            return
            
        try:
            if "/track/" in url:
                track_id = url.split("/track/")[1].split("/")[0].split("?")[0]
            else:
                track_id = url.strip()
                
            if not track_id.isdigit():
                raise Exception("Неверный ID трека")
                
        except Exception as e:
            self.log.append(f"❌ Ошибка: {str(e)}")
            return
            
        self.log.append(f"🎵 ID трека: {track_id}")
        self.download_btn.setEnabled(False)
        self.download_playlist_btn.setEnabled(False)
        
        try:
            self.log.append("📡 Получение информации о треке...")
            track = self.client.tracks([track_id])[0]
            
            artist = track.artists[0].name if track.artists else "Unknown"
            title = track.title
            self.log.append(f"📀 {artist} - {title}")
            
            self.log.append("📡 Получение ссылки для скачивания...")
            
            bitrate_map = {0: 192, 1: 320, 2: None}
            bitrate = bitrate_map.get(self.quality_combo.currentIndex())
            
            ext = ".flac" if bitrate is None else ".mp3"
            filename = f"{artist} - {title}{ext}"
            invalid_chars = '<>:"/\\|?*'
            for char in invalid_chars:
                filename = filename.replace(char, '')
                
            filepath = os.path.join(self.download_folder, filename)
            os.makedirs(self.download_folder, exist_ok=True)
            
            self.log.append(f"⬇️ Скачивание...")
            
            if bitrate is None:
                # Lossless
                full_track = self.client.tracks([track_id])[0]
                for info in full_track.download_info:
                    if info.codec == 'flac':
                        info.download(filepath)
                        break
                else:
                    raise Exception("Flac версия не найдена")
            else:
                track.download(filepath, bitrate_in_kbps=bitrate)
            
            self.log.append(f"✅ Сохранено: {filepath}")
            self.statusBar().showMessage(f"✅ Скачано: {filename}")
            
            self.url_input.clear()
            
        except Exception as e:
            self.log.append(f"❌ Ошибка: {str(e)}")
            self.statusBar().showMessage("❌ Ошибка загрузки")
            
        self.download_btn.setEnabled(True)
        self.download_playlist_btn.setEnabled(True)
        
    def download_playlist(self):
        """Скачивание плейлиста"""
        if not self.client:
            self.log.append("❌ Клиент не инициализирован. Авторизуйтесь!")
            return
            
        url = self.url_input.text().strip()
        if not url:
            self.log.append("❌ Введите ссылку на плейлист!")
            return
            
        try:
            match = re.search(r'users/([^/]+)/playlists/([0-9]+)', url)
            if not match:
                self.log.append("❌ Неверный формат ссылки на плейлист")
                return
                
            username = match.group(1)
            playlist_id = match.group(2)
            
        except Exception as e:
            self.log.append(f"❌ Ошибка: {str(e)}")
            return
            
        self.log.append(f"📋 Получение плейлиста {playlist_id}...")
        self.download_btn.setEnabled(False)
        self.download_playlist_btn.setEnabled(False)
        
        try:
            playlist = self.client.users_playlists(playlist_id, username)
            
            self.log.append(f"🎵 Найдено треков: {len(playlist.tracks)}")
            
            success_count = 0
            fail_count = 0
            
            bitrate_map = {0: 192, 1: 320, 2: None}
            bitrate = bitrate_map.get(self.quality_combo.currentIndex())
            
            for i, track_short in enumerate(playlist.tracks, 1):
                track = track_short.track
                artist = track.artists[0].name if track.artists else "Unknown"
                title = track.title
                
                self.log.append(f"\n[{i}/{len(playlist.tracks)}] {artist} - {title}")
                
                try:
                    ext = ".flac" if bitrate is None else ".mp3"
                    filename = f"{artist} - {title}{ext}"
                    invalid_chars = '<>:"/\\|?*'
                    for char in invalid_chars:
                        filename = filename.replace(char, '')
                        
                    filepath = os.path.join(self.download_folder, filename)
                    os.makedirs(self.download_folder, exist_ok=True)
                    
                    self.log.append(f"⬇️ Скачивание...")
                    
                    if bitrate is None:
                        for info in track.download_info:
                            if info.codec == 'flac':
                                info.download(filepath)
                                break
                        else:
                            track.download(filepath, bitrate_in_kbps=320)
                    else:
                        track.download(filepath, bitrate_in_kbps=bitrate)
                    
                    success_count += 1
                    self.log.append(f"✅ Трек {i} скачан")
                    
                except Exception as e:
                    fail_count += 1
                    self.log.append(f"❌ Ошибка загрузки трека {i}: {str(e)}")
                    
            self.log.append(f"\n✅ Загрузка плейлиста завершена!")
            self.log.append(f"📊 Успешно: {success_count}, Ошибок: {fail_count}")
            self.statusBar().showMessage(f"✅ Плейлист загружен: {success_count} треков")
            
            self.url_input.clear()
            
        except Exception as e:
            self.log.append(f"❌ Ошибка: {str(e)}")
            
        self.download_btn.setEnabled(True)
        self.download_playlist_btn.setEnabled(True)

def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    window = YandexMusicDownloader()
    window.show()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()