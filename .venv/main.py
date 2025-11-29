import sys
import numpy as np
import matplotlib.pyplot as plt
import math
import re
import itertools
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QGridLayout,
    QLineEdit, QPushButton, QTabWidget, QLabel, QMessageBox, QListWidget,
    QErrorMessage, QSizePolicy
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QKeyEvent
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar


# Grafik icin popup penceresi
class GrafikPenceresi(QMainWindow):

    def __init__(self, fig, title="Fonksiyon Grafiği"):
        super().__init__()
        self.setWindowTitle(title)
        self.setGeometry(100, 100, 900, 600)

        widget = QWidget()
        layout = QVBoxLayout()
        widget.setLayout(layout)
        self.setCentralWidget(widget)

        self.canvas = FigureCanvas(fig)

        # Grafigi incelemek icin 'toolbar' (Zoom, Pan, Save)
        self.toolbar = NavigationToolbar(self.canvas, self)

        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas)


# Grafigi cizilecek fonksiyonun inputu ve cizimi icin class
class Grapher(QWidget):
    # Kullanilacak matematiksel fonksiyonlarin 'math.' yazilmadan kullanilmasi icin tanim
    MATH_FUNCTIONS = ['sin', 'cos', 'tan', 'log', 'log10', 'exp', 'sqrt', 'pi', 'e']

    def __init__(self):
        super().__init__()
        self.figure = plt.figure()
        self.canvas = FigureCanvas(self.figure)

        # Varsayilan inputlar
        self.func_input = QLineEdit("sin(x), cos(x)")
        self.min_input = QLineEdit("-10")
        self.max_input = QLineEdit("10")

        self.plot_button = QPushButton("Grafiği Çiz ve Kesişimleri Göster")
        self.plot_button.setStyleSheet("background-color: #ff7675; color: white; font-weight: bold;")

        # Arayuz duzeni
        layout = QVBoxLayout()
        layout.addWidget(QLabel("'f(x)='den sonrasını yazınız, birden fazla fonksiyonu ',' ile ayırınız"))
        layout.addWidget(self.func_input)

        range_layout = QGridLayout()
        range_layout.addWidget(QLabel("Min X:"), 0, 0)
        range_layout.addWidget(self.min_input, 0, 1)
        range_layout.addWidget(QLabel("Max X:"), 1, 0)
        range_layout.addWidget(self.max_input, 1, 1)
        layout.addLayout(range_layout)

        layout.addWidget(self.plot_button)
        layout.addWidget(self.canvas)

        self.setLayout(layout)
        self.plot_button.clicked.connect(self.GrafikCiz)

    def FonksiyonStringiDuzenle(self, func_str):
        # Gizli Carpim Duzeltmesi (Implicit Multiplication)
        func_str = re.sub(r'(?<=\d)(?=[a-zA-Z(])', '*', func_str)
        func_str = re.sub(r'(?<=x)(?=[a-zA-Z(])', '*', func_str)
        func_str = re.sub(r'(?<=\))(?=[a-zA-Z0-9])', '*', func_str)

        # '^' sembolunun Python tarafindan islenebilmesi icin '**' sembollerine donusumu
        func_str = func_str.replace('^', '**')
        # Matematiksel fonksiyonlarin hesaplama yapilabilmesi icin 'math.' eklenmesi
        for item in self.MATH_FUNCTIONS:
            func_str = re.sub(r'\b' + item + r'\b', f'np.{item}', func_str)
        return func_str

    # Fonksiyonlarin kesisim noktalarini bulan fonksiyon
    def Kesisim(self, x, y1, y2):

        diff = y1 - y2
        sign_changes = np.where(np.diff(np.sign(diff)))[0]

        points = []
        for i in sign_changes:
            idx = i
            idx_next = i + 1
            x1, x2 = x[idx], x[idx_next]
            d1, d2 = diff[idx], diff[idx_next]

            if d2 - d1 == 0: continue

            # Lineer Interpolasyon
            x_int = x1 - d1 * ((x2 - x1) / (d2 - d1))
            y_start, y_end = y1[idx], y1[idx_next]
            y_int = y_start + (y_end - y_start) * ((x_int - x1) / (x2 - x1))

            points.append((x_int, y_int))
        return points

    # Grafigi cizen fonksiyon
    def GrafikCiz(self):
        try:
            raw_input = self.func_input.text()
            func_list = [f.strip() for f in raw_input.split(',') if f.strip()]

            x_min = float(self.min_input.text())
            x_max = float(self.max_input.text())

            # Logaritma ve karekokun negatif sinirlarla kullanilip kullanilmadiginin kontrolu
            if x_min <= 0 and any(f in raw_input for f in ['log', 'ln', 'sqrt']):
                QMessageBox.warning(self, "Tanım Aralığı Hatası",
                                    "Logaritmik fonksiyon veya karekök negatif sayıdan başlayan sınır tespıt edildi, grafik alt sınır olarak 0.01'den başlatılacak.",
                                    QMessageBox.Ok)
                x_min = 0.01

            x = np.linspace(x_min, x_max, 2000)
            env = {"x": x, "np": np}

            new_fig = plt.figure(figsize=(10, 6))
            ax = new_fig.add_subplot(111)

            y_values_list = []

            for func_str in func_list:
                processed_str = self.FonksiyonStringiDuzenle(func_str)
                y = eval(processed_str, env)

                # tan(x) gibi fonksiyonlarin olusturdugu asimptotlarin duzeltilmesi
                threshold = 100
                diff = np.diff(y)
                y[1:][np.abs(diff) > threshold] = np.nan

                y_values_list.append(y)
                ax.plot(x, y, label=f'f(x)={func_str}')

            # Duzeltilen asimptotlarin kesisimlerinin bulunmasi
            intersection_count = 0
            if len(y_values_list) >= 2:
                for (y1, y2) in itertools.combinations(y_values_list, 2):
                    points = self.Kesisim(x, y1, y2)
                    for px, py in points:
                        if abs(py) > 100 or np.isnan(py): continue
                        intersection_count += 1
                        ax.plot(px, py, 'ro', markersize=5, zorder=5)
                        ax.annotate(f"({px:.2f}, {py:.2f})",
                                    xy=(px, py),
                                    xytext=(px + 0.5, py + 0.5),
                                    arrowprops=dict(facecolor='black', shrink=0.05, width=1, headwidth=5),
                                    fontsize=9,
                                    bbox=dict(boxstyle="round,pad=0.3", fc="yellow", alpha=0.5))

            ax.set_title(f"Grafik: {raw_input}")
            ax.set_xlabel("x")
            ax.set_ylabel("f(x)")
            ax.grid(True)
            ax.legend()

            # Etiketlerin kesilmesini onler
            new_fig.tight_layout()

            self.graph_window = GrafikPenceresi(new_fig, title=f"Grafik ({intersection_count} adet kesişim)")
            self.graph_window.show()

        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Grafik Çizilemedi, girilen fonksiyonları kontrol edin.\nDetay: {e}",
                                 QMessageBox.Ok)


# Hesap Makinesi icin class
class HesapMak(QWidget):
    # Inputta kullanilabilecek semboller
    ALLOWED_CHARS = r"^[0-9+\-*/%.()\[\]\s a-z A-Z ^]+$"

    # Bazi klavye inputlarinin yapacagi ozel islemler icin map
    KEY_MAP = {
        Qt.Key_Return: '=',
        Qt.Key_Enter: '=',
        Qt.Key_Backspace: 'C',
        Qt.Key_AsciiCircum: '^'
    }

    def __init__(self):
        # Input ve gecmis alanindaki varsayilan degerler
        super().__init__()
        self.ifade = ""
        self.last_answer = "0"

        # Gecmis kismi
        self.history_list = QListWidget()
        self.history_list.setMaximumHeight(100)
        self.history_list.setStyleSheet("""
            QListWidget {
                background-color: #f0f0f0; 
                color: #333; 
                font-size: 10pt;
            }
            QListWidget::item:selected {
                background-color: #a29bfe;
                color: white;
            }
        """)
        self.history_list.addItem("Geçmiş - (Girilen işlemleri kullanmak için tıklayın)")

        # Gecmisteki ifadelerin tiklandiginda tekrar kullanilmasi icin signal satirlari
        self.history_list.itemClicked.connect(self.GecmisIfadesiAl)
        self.history_list.itemActivated.connect(self.GecmisIfadesiAl)

        # Main arayuz
        self.display = QLineEdit()
        self.display.setReadOnly(True)
        self.display.setFixedHeight(50)
        self.display.setStyleSheet("font-size: 20pt; padding: 5px;")
        self.display.mousePressEvent = self.EkranTiklama

        main_layout = QVBoxLayout()
        main_layout.addWidget(self.history_list)
        main_layout.addWidget(self.display)

        button_layout = QGridLayout()
        self.Butonlar(button_layout)
        main_layout.addLayout(button_layout)

        self.setLayout(main_layout)
        self.setFocusPolicy(Qt.StrongFocus)

    # Gecmisteki ifadelerin islem kisminin('=' solu) alinmasi icin fonksiyon
    def GecmisIfadesiAl(self, item):
        text = item.text()
        if "History" in text: return

        if "=" in text:
            past_expr = text.split('=')[0].strip()
            self.ifade += past_expr
            self.display.setText(self.ifade)
            self.setFocus()

    # Hesap Makinesindeki butonlarin olusturulmasi icin fonksiyon
    def Butonlar(self, layout):
        buttons = [
            ('sin', 1, 0), ('cos', 2, 0), ('tan', 3, 0),
            ('log', 4, 0), ('ln', 5, 0),
            ('AC', 0, 0), ('C', 0, 1), ('Ans', 0, 2), ('^', 0, 3), ('sqrt', 0, 4),
            ('(', 1, 1), (')', 1, 2), ('%', 1, 3), ('/', 1, 4),
            ('7', 2, 1), ('8', 2, 2), ('9', 2, 3), ('*', 2, 4),
            ('4', 3, 1), ('5', 3, 2), ('6', 3, 3), ('-', 3, 4),
            ('1', 4, 1), ('2', 4, 2), ('3', 4, 3), ('+', 4, 4),
            ('0', 5, 1, 1, 2), ('.', 5, 3), ('=', 5, 4)
        ]

        for item in buttons:
            text = item[0]
            row = item[1]
            col = item[2]
            row_span = item[3] if len(item) > 3 else 1
            col_span = item[4] if len(item) > 4 else 1

            button = QPushButton(text)

            # Butonlarin, pencere boyutuna duyarli olmasi icin satir
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

            # Styling
            if text in ['sin', 'cos', 'tan', 'log', 'ln', 'sqrt', '^', 'Ans']:
                button.setStyleSheet("background-color: #d1d8e0; font-weight: bold;")
            elif text in ['AC', 'C']:
                button.setStyleSheet("background-color: #ff7675; color: white; font-weight: bold;")
            elif text == '=':
                button.setStyleSheet("background-color: #74b9ff; font-weight: bold;")

            button.clicked.connect(lambda checked, t=text: self.buttonClicked(t))
            layout.addWidget(button, row, col, row_span, col_span)

    # Input ekranina tiklamayi yakalayan fonksiyon
    def EkranTiklama(self, event):
        if event.button() == Qt.LeftButton:
            self.display.setReadOnly(False)
            self.display.setFocus()
            self.display.setText(self.ifade)
            self.display.editingFinished.connect(self.InputDegistirme)

    # Input ekranina tikalndiginda islemin degistirilmesini saglayan fonksiyon
    def InputDegistirme(self):
        edited_text = self.display.text()
        self.ifade = edited_text
        self.display.setReadOnly(True)
        if '=' in edited_text:
            self.ifade = self.ifade.replace('=', '')
            self.Hesaplama()
        else:
            self.display.setText(self.ifade)
        try:
            self.display.editingFinished.disconnect(self.InputDegistirme)
        except:
            pass
        self.setFocus()

    # Input ekranina klavye ile yazarken hangi tuslara basildigini yakalayan fonksiyon
    def keyPressEvent(self, event: QKeyEvent):
        key = event.key()
        text = event.text()

        if key in self.KEY_MAP:
            self.buttonClicked(self.KEY_MAP[key])
        elif text and re.match(r"[0-9+\-*/%.()\[\]\s a-z A-Z ^]", text):
            self.buttonClicked(text)
        else:
            super().keyPressEvent(event)

    # Basilan bazi ozel amacli butonlar icin fonksiyon
    def buttonClicked(self, text):
        if text == '=':
            self.Hesaplama()
        elif text == 'AC':
            self.ifade = ""
            self.display.setText("")
        elif text == 'C':
            self.ifade = self.ifade[:-1]
            self.display.setText(self.ifade)
        elif text == 'Ans':
            self.ifade += str(self.last_answer)
            self.display.setText(self.ifade)
        elif text in ['sin', 'cos', 'tan', 'log', 'ln', 'sqrt']:
            self.ifade += text + "("
            self.display.setText(self.ifade)
        else:
            self.ifade += text
            self.display.setText(self.ifade)

    # Islemlerin hesaplandigi fonksiyon
    def Hesaplama(self):
        try:
            calc_str = self.ifade.strip()
            # Gizli Carpim Duzeltmesi
            calc_str = re.sub(r'(?<=\d)(?=[a-zA-Z(])', '*', calc_str)
            calc_str = re.sub(r'(?<=\))(?=[a-zA-Z0-9(])', '*', calc_str)

            # Hesaplamanin python ile yapilabilmesi icin gerekli sembollerin degisimi
            calc_str = calc_str.replace('^', '**')
            calc_str = re.sub(r'\bln\b', 'math.log', calc_str)
            calc_str = re.sub(r'(?<!\.)\blog\b', 'math.log10', calc_str)

            for func in ['sin', 'cos', 'tan', 'sqrt']:
                calc_str = re.sub(r'(?<!\.)\b' + func + r'\b', f'math.{func}', calc_str)

            if not re.match(r"^[0-9+\-*/%.()\[\]\s a-z A-Z _,^]+$", self.ifade):
                raise ValueError("Invalid Chars")

            env = {"math": math}

            # Floating point hatasi icin kodlar (0.1+0.2= 0.3000004 gibi)
            raw_result = eval(calc_str, env)

            if isinstance(raw_result, (float, complex)):
                result = f"{raw_result:.12g}"
            else:
                result = str(raw_result)

            self.history_list.addItem(f"{self.ifade} = {result}")
            self.history_list.scrollToBottom()
            self.last_answer = result

            self.display.setText(result)
            self.ifade = result

        # 0 ile bolum icin exception
        except ZeroDivisionError:
            self.display.setText("Hata: 0 ile bölünemez")
            self.ifade = ""
        # Genel hatalar icin exception
        except Exception as e:
            self.display.setText("Hata")
            print(f"Hata Ayrıntısı: {e}")
            self.ifade = ""


# Main Class
class App(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hesap Makinesi ve Fonksiyon Grafik Çizici")
        self.setGeometry(100, 100, 520, 700)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.calc_tab = HesapMak()
        self.tabs.addTab(self.calc_tab, "Hesap Makinesi")

        self.graph_tab = Grapher()
        self.tabs.addTab(self.graph_tab, "Fonksiyon Grafik Çizici")


# Pencerlerin ekranda gozukmesi ve acik kalmasi icin gerekli kodlar
if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = App()
    window.show()
    sys.exit(app.exec_())