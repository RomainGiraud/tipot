import sys
from pathlib import Path
import math
import time
from queue import PriorityQueue
import queue
from threading import Thread, Event

from PySide6.QtWidgets import QApplication, QMainWindow, QStyle, QDockWidget, QWidget, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem, QTextEdit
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

class Commander:
    def __init__(self):
        self.commands = PriorityQueue()
        self.window_handle = win32gui.FindWindow(None, "World of Warcraft")
        self.is_stopped = False
        self.sleeper = Event()

    def run(self):
        self.is_stopped = False
        current_tasks = []
        while not self.is_stopped:
            to_delete = []
            while True:
                try:
                    priority, command, key, delay = self.commands.get(block=False)
                except queue.Empty as e:
                    break

                if command == 'QUIT':
                    self.is_stopped = True
                    break

                ignore = False
                for index, task in enumerate(current_tasks):
                    if task['cmd'] == command:
                        if command == 'ROTATE' or command == 'MOVE':
                            ignore = True
                            continue
                        to_delete.append(index)
                        break

                    if priority > task['priority']:
                        to_delete.append(index)
                        break

                if ignore:
                    break

                if key is not None:
                    win32api.PostMessage(self.window_handle, win32con.WM_KEYDOWN, key, 0)

                if delay is None:
                    if key is not None:
                        win32api.PostMessage(self.window_handle, win32con.WM_KEYUP, key, 0)
                else:
                    current_tasks.append({
                        'cmd': command,
                        'key': key,
                        'delay': delay,
                        'priority': priority,
                        'start_time': time.monotonic(),
                    })

                break # run only once

            current_time = time.monotonic()
            for index, task in enumerate(current_tasks):
                if current_time - task['start_time'] > task['delay']:
                    to_delete.append(index)
                    break

            for i in reversed(to_delete):
                task = current_tasks[i]
                key = task['key']
                if key is not None:
                    win32api.PostMessage(self.window_handle, win32con.WM_KEYUP, key, 0)
                current_tasks.pop(i)

        # cleaning
        for task in current_tasks:
            win32api.PostMessage(self.window_handle, win32con.WM_KEYUP, task['key'], 0)

class Robot:
    def __init__(self, name):
        self.name = name
        self.data = {}
        self.commander = Commander()
        self.thread = Thread(target=self.commander.run)
        self.thread.start()
        self.logs = []
        self.lastJump = 0

    def close(self):
        self.sendCmd('QUIT', priority=0)
        self.thread.join()

    def get(self, key, default=None):
        return self.data.get(key, default)

    def sendCmd(self, cmd, key=None, delay=None, priority=99):
        self.commander.commands.put((priority, cmd, key, delay))
        self.logs.insert(0, f"{cmd}")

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

    def step(self):
        if self.get('channeling'):
            return

        if self.get('in_combat'):
            self.sendCmd('ATTACK', ord('1'), priority=2)
            return

        healt_pc = self.get('health') / self.get('max_health')
        power_pc = self.get('power') / self.get('max_power')
        if healt_pc < 0.8 or power_pc < 0.6:
            self.sendCmd('WAIT', priority=1)
            return

        level_delta = self.get('target_level') - self.get('level')
        target_valid = self.get('target_level') != 0 and level_delta <= 0 and abs(level_delta) < 5 and self.get('in_range') > 0
        if target_valid:
            self.sendCmd('ATTACK', ord('1'), priority=2)
            return

        if self.get('target_position') is not None:
            self.move()

        self.sendCmd('TARGET', win32con.VK_TAB)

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
            direction = win32con.VK_RIGHT if delta > 0 else win32con.VK_LEFT
            delay = abs(delta) / 180
            self.sendCmd('ROTATE', key=direction, delay=delay)
            # return

        distance = math.sqrt((target[0] - position[0]) ** 2 + (target[1] - position[1]) ** 2)
        if distance > 0.2:
            delay = min(distance, 3) # Limit the distance to avoid too fast movement
            self.sendCmd('MOVE', key=win32con.VK_UP, delay=delay)
            current = time.monotonic()
            if current - self.lastJump > 3:
                self.sendCmd('MOVE', key=win32con.VK_SPACE)
                self.lastJump = current

class InfoWidget(QTableWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.keys = [
            'level', 'health', 'max_health', 'power', 'max_power',
            'position', 'facing', 'area_id', 'area_name',
            'target_level', 'in_combat', 'channeling',
        ]

    def updateData(self, robot: Robot):
        self.setRowCount(len(self.keys))
        self.setColumnCount(2)
        self.setHorizontalHeaderLabels(['Name', 'Value'])
        for row, name in enumerate(self.keys):
            self.setItem(row, 0, QTableWidgetItem(str(name)))
            self.setItem(row, 1, QTableWidgetItem(str(robot.get(name, 'N/A'))))

class LogWidget(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)

    def updateData(self, robot: Robot):
        text = ""
        for log in robot.logs:
            text += log
            text += '\n'
        self.setText(text)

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
        dockWidget = QDockWidget(self.tr("Info"), self)
        dockWidget.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        dockWidget.setWidget(self.infoWidget)
        dockWidget.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetMovable | QDockWidget.DockWidgetFeature.DockWidgetFloatable)
        self.addDockWidget(Qt.LeftDockWidgetArea, dockWidget)

        self.logWidget = LogWidget(self)
        self.logWidget.setMinimumWidth(300)
        dockWidget = QDockWidget(self.tr("Log"), self)
        dockWidget.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        dockWidget.setWidget(self.logWidget)
        dockWidget.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetMovable | QDockWidget.DockWidgetFeature.DockWidgetFloatable)
        self.addDockWidget(Qt.LeftDockWidgetArea, dockWidget)

        self.mapWidget = MapWidget(self)
        self.setCentralWidget(self.mapWidget)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(500)

        self.pixels = []

    def closeEvent(self, event):
        self.robot.close()
        event.accept()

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
            'channeling': get_value(14),
        })

        self.infoWidget.updateData(self.robot)
        self.logWidget.updateData(self.robot)
        self.mapWidget.updateData(self.robot)
        self.robot.step()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = Window()
    window.show()
    app.exec()
