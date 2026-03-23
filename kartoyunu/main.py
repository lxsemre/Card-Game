import sys
import json
import random
import time
from collections import defaultdict
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QListWidget, QGroupBox, QMessageBox, QInputDialog, QLineEdit
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt

class AnimeCardGame(QWidget):
    def __init__(self):
        super().__init__()
        self.print_counts = defaultdict(int)
        self.wishlist = defaultdict(int)
        self.total_wishes = 0
        self.drop_count = 0
        self.grab_count = 0
        self.sushi = 0
        self.gems = 0  # İleride gerçek parayla satın alınacak
        self.last_vote_time = None
        self.start_time = None
        self.current_drops = []
        self.num_cards = 3  # İleride 4'e çıkabilir
        self.servers = {}  # server_name: {'channels': {channel_name: []}}
        self.current_server = None
        self.current_channel = None
        self.registered = False  # Kayıt sistemi
        self.inventory = []  # Envanter
        self.userid = str(random.randint(1000, 9999))  # Benzersiz userid
        self.trade_history = []  # Takas geçmişi
        self.grabbed = False  # !sr için sadece bir kart alma
        self.initUI()
        self.load_data()
        self.create_default_server()

    def create_default_server(self):
        self.add_server("Ana Sunucu")
        self.add_channel("Ana Sunucu", "genel")
        self.select_server("Ana Sunucu")
        self.select_channel("genel")

    def initUI(self):
        self.setWindowTitle('Anime Card Game - Discord Style')
        self.setGeometry(100, 100, 1200, 700)

        # --- TASARIM KODLARI BAŞLANGICI ---
        self.setStyleSheet("""
            QWidget {
                background-color: #36393f;  /* Discord Arka Planı */
                color: #dcddde;             /* Yazı Rengi */
                font-family: 'Segoe UI', Arial;
                font-size: 14px;
            }
            
            QListWidget {
                background-color: #2f3136;  /* Liste Arka Planı */
                border: none;
                border-radius: 8px;
                padding: 5px;
            }

            QListWidget::item:selected {
                background-color: #393c43;  /* Seçili Öğe Rengi */
                color: white;
            }

            QPushButton {
                background-color: #5865F2;  /* Discord Mavisi (Buton) */
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #4752C4;  /* Butonun üzerine gelince koyulaşsın */
            }

            QLineEdit {
                background-color: #40444b;  /* Mesaj yazma kutusu */
                border: none;
                border-radius: 5px;
                padding: 8px;
                color: white;
            }

            QLabel {
                font-weight: bold;
                padding: 2px;
            }
            
            QGroupBox {
                border: 2px solid #202225;
                border-radius: 10px;
                margin-top: 10px;
                background-color: #2f3136;
            }
            
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
                color: #5865F2;
            }
        """)
        # --- TASARIM KODLARI BİTİŞİ ---

        main_layout = QHBoxLayout()

        # Sol: Sunucu listesi
        server_layout = QVBoxLayout()
        server_layout.addWidget(QLabel("Sunucular"))
        self.server_list = QListWidget()
        self.server_list.itemClicked.connect(self.on_server_click)
        server_layout.addWidget(self.server_list)

        add_server_btn = QPushButton("Sunucu Ekle")
        add_server_btn.clicked.connect(self.add_new_server)
        server_layout.addWidget(add_server_btn)

        main_layout.addLayout(server_layout, 1)

        # Orta: Kanal listesi
        channel_layout = QVBoxLayout()
        channel_layout.addWidget(QLabel("Kanallar"))
        self.channel_list = QListWidget()
        self.channel_list.itemClicked.connect(self.on_channel_click)
        channel_layout.addWidget(self.channel_list)

        add_channel_btn = QPushButton("Kanal Ekle")
        add_channel_btn.clicked.connect(self.add_new_channel)
        channel_layout.addWidget(add_channel_btn)

        main_layout.addLayout(channel_layout, 1)

        # Sağ: Ana alan
        right_layout = QVBoxLayout()

        # Kart display
        self.cards_layout = QVBoxLayout()
        right_layout.addLayout(self.cards_layout)

        # Chat
        chat_layout = QVBoxLayout()
        chat_layout.addWidget(QLabel("Chat"))
        self.chat_list = QListWidget()
        chat_layout.addWidget(self.chat_list)

        input_layout = QHBoxLayout()
        self.chat_input = QLineEdit()
        self.chat_input.returnPressed.connect(self.send_message)
        input_layout.addWidget(self.chat_input)

        send_btn = QPushButton("Gönder")
        send_btn.clicked.connect(self.send_message)
        input_layout.addWidget(send_btn)

        chat_layout.addLayout(input_layout)
        right_layout.addLayout(chat_layout)

        main_layout.addLayout(right_layout, 3)

        self.setLayout(main_layout)

    def load_data(self):
        with open('anime_data.json', 'r', encoding='utf-8') as f:
            self.anime_data = json.load(f)
        self.all_characters = []
        for anime, chars in self.anime_data.items():
            for char in chars:
                char['full_name'] = f"{anime} - {char['name']}"
                self.all_characters.append(char)

    def add_server(self, name):
        if name not in self.servers:
            self.servers[name] = {'channels': {}}
            self.server_list.addItem(name)

    def add_channel(self, server, channel):
        if server in self.servers and channel not in self.servers[server]['channels']:
            self.servers[server]['channels'][channel] = []
            if self.current_server == server:
                self.channel_list.addItem(channel)

    def add_new_server(self):
        name, ok = QInputDialog.getText(self, "Sunucu Ekle", "Sunucu adı:")
        if ok and name:
            self.add_server(name)

    def add_new_channel(self):
        if self.current_server:
            name, ok = QInputDialog.getText(self, "Kanal Ekle", "Kanal adı:")
            if ok and name:
                self.add_channel(self.current_server, name)

    def on_server_click(self, item):
        self.select_server(item.text())

    def select_server(self, server):
        self.current_server = server
        self.channel_list.clear()
        if server in self.servers:
            for channel in self.servers[server]['channels']:
                self.channel_list.addItem(channel)
        self.current_channel = None
        self.chat_list.clear()

    def on_channel_click(self, item):
        self.select_channel(item.text())

    def select_channel(self, channel):
        self.current_channel = channel
        self.chat_list.clear()
        if self.current_server and channel in self.servers[self.current_server]['channels']:
            for msg in self.servers[self.current_server]['channels'][channel]:
                self.chat_list.addItem(msg)

    def start_drop(self):
        self.start_time = time.time()
        self.drop_card(use_timer=True)

    def drop_card(self, use_timer=True):
        duration = 0
        if use_timer and self.start_time is not None:
            end_time = time.time()
            duration = end_time - self.start_time
            self.start_time = None
        self.drop_count += 1

        # Clear previous cards
        self.clear_cards()

        # Generate cards
        self.current_drops = []
        for i in range(self.num_cards):
            # Select character
            anime = random.choice(list(self.anime_data.keys()))
            character = random.choice(self.anime_data[anime])

            # Assign print number
            print_num = self.get_random_print()
            self.print_counts[print_num] += 1

            # Determine stat
            if use_timer:
                stat = self.get_stat(duration)
            else:
                stat = "Normal"
                self.grabbed = False  # !sr için reset

            card_data = {
                'character': character,
                'anime': anime,
                'print_num': print_num,
                'stat': stat,
                'duration': duration
            }
            self.current_drops.append(card_data)

            # Create card widget
            self.create_card_widget(card_data, i)

    def get_stat(self, duration):
        if duration < 1:
            return "Mükemmel"
        elif duration < 2:
            return "Harika"
        elif duration < 3:
            return "İdare eder"
        else:
            return "Kötü"

    def create_card_widget(self, card_data, index):
        group = QGroupBox(f"Kart {index+1}")
        card_layout = QVBoxLayout()

        # Image
        image_label = QLabel()
        pixmap = QPixmap(card_data['character']['image'])
        if pixmap.isNull():
            image_label.setText("Resim bulunamadı")
        else:
            image_label.setPixmap(pixmap.scaled(150, 150, Qt.KeepAspectRatio))
        image_label.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(image_label)

        # Text
        text = f"{card_data['anime']} - {card_data['character']['name']}\n{card_data['character']['description']}\nEdition: {card_data['character']['edition']}\nStat: {card_data['stat']} (Süre: {card_data['duration']:.2f}s)\nPrint: {card_data['print_num']}"
        text_label = QLabel(text)
        text_label.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(text_label)

        # Grab button
        grab_button = QPushButton('Al')
        grab_button.clicked.connect(lambda: self.grab_card(index))
        card_layout.addWidget(grab_button)

        group.setLayout(card_layout)
        self.cards_layout.addWidget(group)

    def clear_cards(self):
        while self.cards_layout.count():
            child = self.cards_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

    def grab_card(self, index):
        if 0 <= index < len(self.current_drops):
            if not self.grabbed or self.current_drops[index]['stat'] != "Normal":  # Buton drop için her zaman, !sr için sadece bir kez
                self.grab_count += 1
                card_data = self.current_drops.pop(index)
                self.inventory.append(card_data)
                if card_data['stat'] == "Normal":  # !sr için
                    self.grabbed = True
                self.clear_cards()
                # Recreate remaining cards
                for i, card in enumerate(self.current_drops):
                    self.create_card_widget(card, i)
            else:
                self.add_message("!sr ile sadece bir kart alabilirsiniz.")

    def get_random_print(self):
        while True:
            print_num = random.randint(1, 5000)
            prob = self.get_probability(print_num)
            if random.random() < prob:
                limit = self.get_print_limit(print_num)
                if self.print_counts[print_num] < limit:
                    return print_num

    def get_probability(self, print_num):
        if self.total_wishes == 0:
            return 0.01  # %1
        if print_num < 10:
            return 0.01 / (self.total_wishes * 1000)
        elif print_num < 100:
            return 0.01 / (self.total_wishes * 100)
        else:
            return 0.01 / self.total_wishes

    def get_print_limit(self, print_num):
        if print_num <= 9:
            return 1
        elif print_num < 100:
            return 5
        else:
            return float('inf')

    def send_message(self):
        message = self.chat_input.text().strip()
        if message and self.current_server and self.current_channel:
            if message == "!sregister":
                self.registered = True
                self.add_message("Kayıt başarılı! Artık oyun oynayabilirsiniz.")
            elif not self.registered:
                self.add_message("Önce !sregister ile kayıt olmalısınız.")
            elif message == "!sr":
                self.drop_card(use_timer=False)
            elif message == "sui":
                self.show_userinfo()
            elif message == "!strade":
                self.add_message("Trade modu açıldı. (Şimdilik simüle edilmiş)")
                self.trade_history.append(f"Trade at {time.time()}")  # Basit
            elif message == "!admin":
                history = "\n".join(self.trade_history) if self.trade_history else "Takas geçmişi yok"
                self.add_message(f"Takas Geçmişi:\n{history}")
            elif message.startswith("!sc"):
                self.show_collection()
            elif message.startswith("!sci "):
                parts = message.split(" ", 1)
                if len(parts) > 1:
                    self.show_char_info(parts[1])
                else:
                    self.add_message("Kullanım: !sci <kart adı>")
            elif message == "svote":
                current_time = time.time()
                cooldown = 12 * 3600  # 12 saat
                if self.last_vote_time is None or current_time - self.last_vote_time >= cooldown:
                    self.sushi += 1
                    self.last_vote_time = current_time
                    self.add_message("1 sushi kazandınız!")
                else:
                    remaining = int(cooldown - (current_time - self.last_vote_time))
                    hours = remaining // 3600
                    minutes = (remaining % 3600) // 60
                    self.add_message(f"Henüz vote atamazsınız. Kalan süre: {hours} saat {minutes} dakika.")
            else:
                self.add_message(message)
            self.chat_input.clear()

    def add_message(self, msg):
        if self.current_server and self.current_channel:
            self.servers[self.current_server]['channels'][self.current_channel].append(msg)
            self.chat_list.addItem(msg)

    def show_userinfo(self):
        msg = QMessageBox()
        msg.setWindowTitle("Userinfo")
        msg.setText(f"UserID: {self.userid}\nDrop Sayısı: {self.drop_count}\nGrab Sayısı: {self.grab_count}\nSushi: {self.sushi}\nGems: {self.gems}")
        msg.exec_()

    def show_collection(self):
        if not self.inventory:
            self.add_message("Koleksiyonunuz boş.")
        else:
            collection = "\n".join([f"{i+1}. {card['anime']} - {card['character']['name']} (Edition: {card['character']['edition']}, Stat: {card['stat']}, Print: {card['print_num']})" for i, card in enumerate(self.inventory)])
            self.add_message(f"Koleksiyonunuz:\n{collection}")

    def show_char_info(self, char_name):
        for card in self.inventory:
            if card['character']['name'].lower() == char_name.lower():
                info = f"Kart Bilgileri:\nAnime: {card['anime']}\nİsim: {card['character']['name']}\nAçıklama: {card['character']['description']}\nEdition: {card['character']['edition']}\nStat: {card['stat']}\nPrint: {card['print_num']}\nAlma Süresi: {card['duration']:.2f}s"
                self.add_message(info)
                return
        self.add_message("Kart bulunamadı.")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = AnimeCardGame()
    ex.show()
    sys.exit(app.exec_())