import sys

from PySide6.QtWidgets import QApplication, QMainWindow, QStyle, QDockWidget, QWidget, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem
from PySide6.QtCore import Qt, QSize, QTimer

from PIL import ImageGrab
import numpy as np

CELL_SIZE = 2
CELL_SPACING = 2
CELL_OFFSET = 2

def from_rgb(rgb):
    return (int(rgb[0]) << 16) + (int(rgb[1]) << 8) + int(rgb[2])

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

class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.image = None  # Placeholder for the image

        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.setGeometry(200, 200, 600, 400)
        self.setWindowTitle("Pixeler")

        self.infoWidget = InfoWidget(self)

        dockWidget = QDockWidget(self.tr("Dock Widget"), self)
        dockWidget.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        dockWidget.setWidget(self.infoWidget)
        dockWidget.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetMovable | QDockWidget.DockWidgetFeature.DockWidgetFloatable)
        self.addDockWidget(Qt.LeftDockWidgetArea, dockWidget)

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

        def updateInfo(name, index):
            pos = self.pixels[index]
            self.infoWidget.updateInfo(name, from_rgb(self.image[0][pos[1]]))

        updateInfo("level", 0)
        updateInfo("health", 1)
        updateInfo("health max", 2)
        updateInfo("power", 3)
        updateInfo("power max", 4)
        updateInfo("pos x", 5)
        updateInfo("pox y", 6)
        updateInfo("continent", 7)
        updateInfo("zone", 8)
        self.infoWidget.update()

    def mousePressEvent(self, event):
        QApplication.instance().quit()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = Window()
    window.show()
    app.exec()
