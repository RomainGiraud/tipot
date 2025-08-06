import sys
from pathlib import Path
import math
import time

from PySide6.QtWidgets import QApplication, QMainWindow, QStyle, QDockWidget, QWidget, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem
from PySide6.QtCore import Qt, QSize, QTimer, QRect
from PySide6.QtGui import QPixmap, QPainter, QPen

from PIL import ImageGrab
import numpy as np
import pandas as pd
import win32gui, win32con, win32api

CELL_SIZE = 2
CELL_SPACING = 2
CELL_OFFSET = 2

map_folder = Path(__file__).parent / 'maps'
data_folder = Path(__file__).parent / 'data'
csv_file = data_folder / 'WorldMapArea.csv'
df_area = pd.read_csv(csv_file, sep=',', quotechar='"')

def from_rgb(rgb):
    return int((int(rgb[0]) << 16) + (int(rgb[1]) << 8) + int(rgb[2])) - 1

class Robot:
    def __init__(self, name):
        self.name = name
        self.data = {}
        self.window_handle = win32gui.FindWindow(None, "World of Warcraft")

    def get(self, key, default=None):
        return self.data.get(key, default)

    def update(self, data):
        self.data.update(data)

        area_id = self.get('area_id')
        area_name = df_area.loc[df_area['AreaID'] == area_id, 'AreaName'].values
        if area_name.size > 0:
            area_name = area_name[0]
        else:
            area_name = "Unknown"
        self.data['area_name'] = area_name

        map_path = map_folder / f'{area_name}.png'
        self.data['map_path'] = map_path if map_path.exists() else None

    def send_key(self, key, delay=0.005):
        win32api.PostMessage(self.window_handle, win32con.WM_KEYDOWN, key, 0)
        time.sleep(delay)
        win32api.PostMessage(self.window_handle, win32con.WM_KEYUP, key, 0)

    def step(self):
        # if self.get('in_combat'):
        #     self.attack()
        #     # print(f"{self.name} is in combat, skipping step.")
        #     return

        # self.send_key(win32con.VK_TAB, 0.01)

        # healt_pc = self.get('health') / self.get('max_health')
        # power_pc = self.get('power') / self.get('max_power')
        # if healt_pc < 0.8 or power_pc < 0.6:
        #     # wait
        #     time.sleep(1)
        #     return

        # level_delta = self.get('target_level') - self.get('level')
        # if level_delta <= 0 and abs(level_delta) < 5 and self.get('in_range') > 0:
        #     self.attack()
        #     return

        if self.get('target_position') is not None:
            self.move()

    def attack(self):
        print(f"Attacking target with level {self.get('target_level')}")
        self.send_key(ord('1'), 0.001)

    def move(self):
        position = self.get('position')
        target = self.get('target_position')
        targetAngle = math.atan2(target[1] - position[1], target[0] - position[0])
        if targetAngle > 0:
            targetAngle -= 2 * math.pi # Normalize angle to [0, 2π]
        targetAngle = abs(targetAngle)  # Make angle positive
        targetAngle = targetAngle * 180 / math.pi  # Convert to degrees

        delta = self.get('facing') - targetAngle
        if delta <= -180:
            delta += 360
        elif delta >= 180:
            delta -= 360
        # print(f"Target angle: {targetAngle}, Facing angle: {self.get('facing')}, Delta: {delta}")
        if abs(delta) >= 2:
            # delay: 2s for a full tour
            self.send_key(win32con.VK_RIGHT if delta > 0 else win32con.VK_LEFT, abs(delta) / 180)
            # return

        distance = math.sqrt((target[0] - position[0]) ** 2 + (target[1] - position[1]) ** 2)
        if distance > 0.2:
            delay = min(distance, 1) # Limit the distance to avoid too fast movement
            self.send_key(win32con.VK_UP, delay)

class InfoWidget(QTableWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.keys = [
            'level', 'health', 'max_health', 'power', 'max_power',
            'position', 'facing', 'area_id', 'area_name',
            'target_level', 'in_combat',
        ]

    def updateData(self, robot: Robot):
        self.setRowCount(len(self.keys))
        self.setColumnCount(2)
        self.setHorizontalHeaderLabels(['Name', 'Value'])
        for row, name in enumerate(self.keys):
            self.setItem(row, 0, QTableWidgetItem(str(name)))
            self.setItem(row, 1, QTableWidgetItem(str(robot.get(name, 'N/A'))))

class MapWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.image_path = None
        self.image = None
        self.image_width = 0
        self.image_height = 0
        self.position = None
        self.target = None

    def updateData(self, robot: Robot):
        image_path = robot.get('map_path')
        if image_path is not None:
            self.setImage(image_path)

        self.position = robot.get('position')
        robot.update({ 'target_position': self.target })
        self.update()

    def setImage(self, image_path):
        if self.image_path == image_path:
            return
        self.image_path = image_path
        self.image = QPixmap(str(self.image_path))

    def mousePressEvent(self, event):
        pos = event.position()
        if pos.x() < 0 or pos.y() < 0:
            self.target = None
        elif pos.x() >= self.image_width or pos.y() >= self.image_height:
            self.target = None
        else:
            self.target = (pos.x() * 100 / self.image_width, pos.y() * 100 / self.image_height)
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

        self.robot = Robot("Tipot")
        self.image = None  # Placeholder for the image

        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.setGeometry(400, 400, 1200, 600)
        self.setWindowTitle("Tipot")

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
        self.timer.start(500)

        self.pixels = []

    def update(self):
        img = ImageGrab.grab(bbox=(0, 0, 100 * (CELL_SIZE + CELL_SPACING + CELL_OFFSET), 5))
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

        x = get_value(5) / 10
        y = get_value(6) / 10
        facing = get_value(10) / 1000
        facing = (facing + math.pi / 2) % (2 * math.pi) # pivot to the right
        facing = facing * 180 / math.pi  # Convert to degrees
        self.robot.update({
            'level': get_value(0),
            'health': get_value(1),
            'max_health': get_value(2),
            'power': get_value(3),
            'max_power': get_value(4),
            'position': (x, y),
            'facing': facing,
            'area_id': get_value(9),
            'continent': get_value(7),
            'zone': get_value(8),
            'area_id': get_value(9),
            'target_level': get_value(11),
            'in_combat': bool(get_value(12)),
            'in_range': get_value(13),
        })

        self.infoWidget.updateData(self.robot)
        self.mapWidget.updateData(self.robot)
        self.robot.step()

    def mousePressEvent(self, event):
        QApplication.instance().quit()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = Window()
    window.show()
    app.exec()
