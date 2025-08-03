import sys

from PySide6.QtWidgets import QApplication, QMainWindow, QStyle, QDockWidget, QWidget, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem
from PySide6.QtCore import Qt, QSize, QTimer

from PIL import ImageGrab
import numpy as np

def from_rgb(rgb):
    return (int(rgb[0]) << 16) + (int(rgb[1]) << 8) + rgb[2]

class InfoWidget(QTableWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.data = {}

    def updateInfo(self, name, value):
        self.data[name] = value

    def update(self):
        print(self.data)
        self.setRowCount(len(self.data))
        self.setColumnCount(2)
        self.setHorizontalHeaderLabels(['Name', 'Value'])
        for row, (name, value) in enumerate(self.data.items()):
            print(row, name, value)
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
        self.addDockWidget(Qt.LeftDockWidgetArea, dockWidget)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(1000)

    def update(self):
        img = ImageGrab.grab()
        self.image = np.array(img)

        self.infoWidget.updateInfo("level", from_rgb(self.image[0][1]))
        self.infoWidget.updateInfo("health", from_rgb(self.image[0][2]))
        self.infoWidget.updateInfo("health max", from_rgb(self.image[0][3]))
        self.infoWidget.updateInfo("power", from_rgb(self.image[0][4]))
        self.infoWidget.updateInfo("power max", from_rgb(self.image[0][5]))
        self.infoWidget.update()

    def mousePressEvent(self, event):
        QApplication.instance().quit()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = Window()
    window.show()
    app.exec()
