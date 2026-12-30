import sys
from PySide6.QtWidgets import QApplication
from app.window import MainWindow

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("MapPlus Windows")
    app.setOrganizationName("MapPlus")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
