import sys
from pathlib import Path
import math

from PySide6.QtWidgets import QApplication, QMainWindow, QStyle, QDockWidget, QWidget, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem
from PySide6.QtCore import Qt, QSize, QTimer, QRect
from PySide6.QtGui import QPixmap, QPainter, QPen

from PIL import ImageGrab
import numpy as np
import pandas as pd

CELL_SIZE = 2
CELL_SPACING = 2
CELL_OFFSET = 2

map_folder = Path(__file__).parent / 'maps'
data_folder = Path(__file__).parent / 'data'
csv_file = data_folder / 'WorldMapArea.csv'
df_area = pd.read_csv(csv_file, sep=',', quotechar='"')

def from_rgb(rgb):
    return int((int(rgb[0]) << 16) + (int(rgb[1]) << 8) + int(rgb[2])) - 1

class InfoWidget(QTableWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.data = {}

    def updateInfo(self, name, value):
        self.data[name] = value

    def update(self):
        # print(self.data)
        self.setRowCount(len(self.data))
        self.setColumnCount(2)
        self.setHorizontalHeaderLabels(['Name', 'Value'])
        for row, (name, value) in enumerate(self.data.items()):
            self.setItem(row, 0, QTableWidgetItem(str(name)))
            self.setItem(row, 1, QTableWidgetItem(str(value)))

class MapWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.image_path = None
        self.image = None
        self.image_width = 0
        self.image_height = 0
        self.position = None
        self.target = None

    def setImage(self, image_path):
        if self.image_path == image_path:
            return
        self.image_path = image_path
        self.image = QPixmap(str(self.image_path))
        self.update()

    def setPosition(self, x, y):
        self.position = (x, y)
        self.update()

    def mousePressEvent(self, event):
        pos = event.position()
        if pos.x() < 0 or pos.y() < 0:
            self.target = None
        elif pos.x() >= self.image_width or pos.y() >= self.image_height:
            self.target = None
        else:
            self.target = (pos.x() * 100 / self.image_width, pos.y() * 100 / self.image_height)
            angle = math.atan2(self.target[1] - self.position[1], self.target[0] - self.position[0])
            if angle > 0:
                angle -= 2 * math.pi # Normalize angle to [0, 2π]
            angle = abs(angle)  # Make angle positive
            print(f"Target position: {self.target}, angle: {angle * 180 / math.pi} degrees")
        self.update()

    def paintEvent(self, event):
        if self.image is None:
            return

        painter = QPainter(self)

        self.image_width = self.rect().width()
        self.image_height = self.image.height() * self.image_width // self.image.width()
        painter.drawPixmap(QRect(0, 0, self.image_width, self.image_height), self.image)

        if self.position is not None:
            pen = QPen()
            pen.setWidth(4)
            pen.setColor(Qt.blue)
            painter.setPen(pen)
            x = self.image_width * self.position[0] // 100
            y = self.image_height * self.position[1] // 100
            painter.drawPoint(x, y)

        if self.target is not None:
            pen = QPen()
            pen.setWidth(4)
            pen.setColor(Qt.red)
            painter.setPen(pen)
            x = self.image_width * self.target[0] // 100
            y = self.image_height * self.target[1] // 100
            painter.drawPoint(x, y)

class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.image = None  # Placeholder for the image

        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.setGeometry(400, 400, 1200, 600)
        self.setWindowTitle("Pixeler")

        self.infoWidget = InfoWidget(self)
        self.infoWidget.setMinimumWidth(300)

        dockWidget = QDockWidget(self.tr("Dock Widget"), self)
        dockWidget.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        dockWidget.setWidget(self.infoWidget)
        dockWidget.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetMovable | QDockWidget.DockWidgetFeature.DockWidgetFloatable)
        self.addDockWidget(Qt.LeftDockWidgetArea, dockWidget)

        self.mapWidget = MapWidget(self)
        self.setCentralWidget(self.mapWidget)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(1000)

        self.pixels = []

    def update(self):
        img = ImageGrab.grab()
        self.image = np.array(img)

        # compute pixels' positions
        if len(self.pixels) == 0:
            prev_x = None
            for x in range(100 * (CELL_SIZE + CELL_SPACING + CELL_OFFSET)):
                pixel = self.image[0][x]
                if pixel[0] == 0 and pixel[1] == 0 and pixel[2] == 0:
                    if prev_x is not None:
                        self.pixels.append((0, prev_x))
                        prev_x = None
                else:
                    if prev_x is None:
                        prev_x = x

        def get_value(index):
            pos = self.pixels[index]
            return from_rgb(self.image[0][pos[1]])

        self.infoWidget.updateInfo("level", get_value(0))
        self.infoWidget.updateInfo("health", f'{get_value(1)} / {get_value(2)}')
        self.infoWidget.updateInfo("power", f'{get_value(3)} / {get_value(4)}')
        x = get_value(5) / 10
        y = get_value(6) / 10
        self.infoWidget.updateInfo("position", f'{x} / {y}')
        facing = get_value(10) / 1000
        facing = (facing + math.pi / 2) % (2 * math.pi)
        self.infoWidget.updateInfo("facing (degrees)", facing * 180 / math.pi)
        # updateInfo("continent", 7)
        # updateInfo("zone", 8)
        self.infoWidget.update()

        area_id = get_value(9)
        area_name = df_area.loc[df_area['AreaID'] == area_id, 'AreaName'].values
        if area_name.size > 0:
            area_name = area_name[0]
        else:
            area_name = "Unknown"
        self.infoWidget.updateInfo("area", f'{area_name} ({area_id})')
        map_path = map_folder / f'{area_name}.png'
        if map_path.exists():
            self.mapWidget.setImage(map_path)
        else:
            self.mapWidget.setImage(None)

        self.mapWidget.setPosition(x, y)

    def mousePressEvent(self, event):
        QApplication.instance().quit()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = Window()
    window.show()
    app.exec()
