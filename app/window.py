from pathlib import Path
import shutil
from PySide6.QtCore import QTimer
import json
import zipfile
import xml.etree.ElementTree as ET

from PySide6.QtCore import QUrl
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton,
    QLabel, QFileDialog, QMessageBox, QFrame, QComboBox, QInputDialog
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineSettings
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtCore import QObject, Slot

BASE_DIR = Path(__file__).resolve().parent.parent
HTML_FILE = BASE_DIR / "app" / "map.html"
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
PROJECT_FILE = DATA_DIR / "projects.json"

class MapBridge(QObject):
    def __init__(self, window):
        super().__init__()
        self.window = window

    @Slot(str)
    def reportStatus(self, message):
        self.window.status_label.setText(message)

    @Slot(str)
    def exportGeoJson(self, data):
        self.window.save_geojson(data)

    @Slot()
    def clearSavedData(self):
        self.window.clear_saved_data()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MapPlus Windows")
        self.resize(1440, 900)
        self.setMinimumSize(1050, 650)
        self._build_ui()
        self._load_saved_projects()
        self._setup_map()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        outer = QHBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        sidebar = QFrame()
        sidebar.setFixedWidth(270)
        sidebar.setStyleSheet("QFrame{background:#17212b;color:#e8eef5;} QLabel{color:#e8eef5;} QPushButton{background:#263746;color:white;border:0;padding:10px;text-align:left;border-radius:5px;} QPushButton:hover{background:#36536b;}")
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(16, 18, 16, 16)
        side.setSpacing(10)

        brand = QLabel("MAP++  |  WINDOWS")
        brand.setStyleSheet("font-size:18px;font-weight:700;color:#ffffff;padding:8px 2px;")
        side.addWidget(brand)
        side.addWidget(QLabel("BẢN ĐỒ"))
        self.mode = QComboBox()
        self.mode.addItems(["Bản đồ trực tuyến", "Bản đồ offline (MBTiles)"])
        self.mode.setStyleSheet("padding:8px;background:#263746;color:white;border:0;")
        self.mode.currentIndexChanged.connect(self.change_map_mode)
        side.addWidget(self.mode)

        self._button(side, "＋  Thêm điểm", self.add_point)
        self._button(side, "⇧  Nhập KML / KMZ", self.import_kml)
        self._button(side, "⇩  Xuất GeoJSON", self.export_geojson)
        self._button(side, "⌖  Về vị trí mặc định", self.reset_view)
        self._button(side, "⌫  Xóa đối tượng", self.clear_features)

        side.addSpacing(12)
        side.addWidget(QLabel("LỚP DỮ LIỆU"))
        info = QLabel("• Đối tượng do bạn thêm\n• Dữ liệu KML/KMZ đã nhập")
        info.setStyleSheet("color:#b9c7d5;line-height:1.5;")
        side.addWidget(info)
        side.addStretch(1)
        self.status_label = QLabel("Sẵn sàng")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color:#9fb3c8;font-size:11px;")
        side.addWidget(self.status_label)

        self.map_view = QWebEngineView()
        outer.addWidget(sidebar)
        outer.addWidget(self.map_view, 1)

    def _button(self, layout, text, callback):
        btn = QPushButton(text)
        btn.clicked.connect(callback)
        layout.addWidget(btn)

    def _setup_map(self):
        # Cho phép JavaScript truy cập Internet từ file HTML nội bộ
        settings = self.map_view.settings()

        settings.setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls,
            True
        )

        settings.setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls,
            True
        )

        settings.setAttribute(
            QWebEngineSettings.WebAttribute.JavascriptEnabled,
            True
        )

        # Kết nối Python với JavaScript
        self.channel = QWebChannel(self.map_view.page())

        self.bridge = MapBridge(self)

        self.channel.registerObject("bridge", self.bridge)

        self.map_view.page().setWebChannel(self.channel)

        # Tải bản đồ
        self.map_view.loadFinished.connect(self._on_map_loaded)
        self.map_view.load(QUrl.fromLocalFile(str(HTML_FILE)))

        self.status_label.setText("Đang tải bản đồ...")

    def _load_saved_projects(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        if PROJECT_FILE.exists():
            try:
                saved = json.loads(PROJECT_FILE.read_text(encoding="utf-8"))
                if not isinstance(saved, list):
                    saved = []
            except Exception:
                saved = []
        else:
            saved = []
        self.saved_projects = saved

    def _save_projects_index(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        temp_file = PROJECT_FILE.with_suffix(".tmp")
        temp_file.write_text(json.dumps(self.saved_projects, ensure_ascii=False), encoding="utf-8")
        temp_file.replace(PROJECT_FILE)

    def _on_map_loaded(self, ok):
        if not ok:
            self.status_label.setText("Không tải được giao diện bản đồ.")
            return
        # Nạp lại các bộ dữ liệu đã lưu, giữ trạng thái ẩn như khi mới upload.
        self._restore_index = 0
        self._restore_next_project()

    def _restore_next_project(self):
        if self._restore_index >= len(self.saved_projects):
            count = len(self.saved_projects)
            self.status_label.setText(
                f"Đã khôi phục {count} file dữ liệu. Tick folder để hiển thị trên bản đồ."
                if count else "Sẵn sàng - chưa có dữ liệu đã lưu."
            )
            return
        item = self.saved_projects[self._restore_index]
        self._restore_index += 1
        features = item.get("features", [])
        name = item.get("name", "Dữ liệu đã lưu")
        payload = json.dumps(features, ensure_ascii=False)
        safe_name = json.dumps(name, ensure_ascii=False)
        self.map_view.page().runJavaScript(
            f"window.loadFeatures({payload}, {safe_name});",
            lambda _result: QTimer.singleShot(100, self._restore_next_project)
        )

    def _store_uploaded_file(self, source_path):
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        source = Path(source_path)
        destination = UPLOAD_DIR / source.name
        if destination.exists():
            stem, suffix = source.stem, source.suffix
            n = 2
            while (UPLOAD_DIR / f"{stem}_{n}{suffix}").exists():
                n += 1
            destination = UPLOAD_DIR / f"{stem}_{n}{suffix}"
        shutil.copy2(source, destination)
        return str(destination.relative_to(BASE_DIR))

    def clear_saved_data(self):
        self.saved_projects = []
        self._save_projects_index()
        # Xóa bản sao KMZ/KML trong thư mục dữ liệu cùng lúc xóa trên bản đồ.
        if UPLOAD_DIR.exists():
            for item in UPLOAD_DIR.iterdir():
                if item.is_file():
                    item.unlink()
        self.status_label.setText("Đã xóa dữ liệu trên bản đồ và dữ liệu đã lưu.")

    def add_point(self):
        name, ok = QInputDialog.getText(self, "Thêm điểm", "Tên điểm:")
        if ok and name.strip():
            safe = json.dumps(name.strip(), ensure_ascii=False)
            self.map_view.page().runJavaScript(
                f"window.addNamedPoint({safe});"
            )
            self.status_label.setText(f"Đã thêm điểm: {name}")

    def import_kml(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Chọn tệp KML/KMZ", "", "Bản đồ (*.kml *.kmz)"
        )
        if not path:
            return
        try:
            raw = self._read_kml(path)
            features = self._parse_kml(raw)
            stored_path = self._store_uploaded_file(path)
            record = {
                "name": Path(path).name,
                "stored_file": stored_path,
                "features": features,
            }
            self.saved_projects.append(record)
            self._save_projects_index()
            payload = json.dumps(features, ensure_ascii=False)
            safe_name = json.dumps(Path(path).name, ensure_ascii=False)
            self.map_view.page().runJavaScript(
                f"window.loadFeatures({payload}, {safe_name});"
            )
            self.status_label.setText(
                f"Đã lưu {len(features)} đối tượng từ {Path(path).name}. "
                "Dữ liệu đang ẩn; tick folder để hiển thị."
            )
        except Exception as exc:
            QMessageBox.critical(self, "Không đọc được tệp", str(exc))

    def _read_kml(self, path):
        p = Path(path)
        if p.suffix.lower() == ".kmz":
            with zipfile.ZipFile(p) as zf:
                kml_names = [n for n in zf.namelist() if n.lower().endswith(".kml")]
                if not kml_names:
                    raise ValueError("KMZ không chứa tệp KML.")
                return zf.read(kml_names[0])
        return p.read_bytes()

    def _parse_kml(self, raw):
        root = ET.fromstring(raw)
        features = []
        for placemark in root.iter():
            if placemark.tag.split("}")[-1] != "Placemark":
                continue
            name = ""
            geom = None
            for child in placemark:
                tag = child.tag.split("}")[-1]
                if tag == "name":
                    name = child.text or "Không tên"
                elif tag in ("Point", "LineString", "Polygon"):
                    geom = child
            if geom is None:
                continue
            kind = geom.tag.split("}")[-1]
            coord_el = next((e for e in geom.iter() if e.tag.split("}")[-1] == "coordinates"), None)
            if coord_el is None or not coord_el.text:
                continue
            coords = []
            for item in coord_el.text.strip().split():
                parts = item.split(",")
                if len(parts) >= 2:
                    coords.append([float(parts[0]), float(parts[1])])
            if not coords:
                continue
            if kind == "Point":
                geometry = {"type": "Point", "coordinates": coords[0]}
            elif kind == "LineString":
                geometry = {"type": "LineString", "coordinates": coords}
            else:
                geometry = {"type": "Polygon", "coordinates": [coords]}
            features.append({"type": "Feature", "properties": {"name": name}, "geometry": geometry})
        return features

    def export_geojson(self, data=None):
        self.map_view.page().runJavaScript(
            "JSON.stringify(window.getFeatureCollection())",
            self._handle_export
        )

    def _handle_export(self, data):
        if not data:
            QMessageBox.information(self, "Xuất dữ liệu", "Chưa có đối tượng để xuất.")
            return
        self.save_geojson(data)

    def save_geojson(self, data):
        path, _ = QFileDialog.getSaveFileName(
            self, "Lưu GeoJSON", "mapplus.geojson", "GeoJSON (*.geojson)"
        )
        if path:
            Path(path).write_text(data, encoding="utf-8")
            self.status_label.setText(f"Đã lưu: {path}")

    def reset_view(self):
        self.map_view.page().runJavaScript("window.resetMap();")

    def clear_features(self):
        reply = QMessageBox.question(
            self, "Xóa dữ liệu",
            "Xóa toàn bộ dữ liệu trên bản đồ và cả dữ liệu đã lưu để lần sau không khôi phục lại?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.map_view.page().runJavaScript("window.clearFeatures();")
        self.clear_saved_data()

    def change_map_mode(self, index):
        if index == 0:
            self.map_view.page().runJavaScript("window.setOnlineMode();")
            self.status_label.setText("Đang dùng bản đồ trực tuyến.")
        else:
            path, _ = QFileDialog.getOpenFileName(
                self, "Chọn cơ sở dữ liệu MBTiles", str(BASE_DIR / "data" / "maps"),
                "MBTiles (*.mbtiles *.sqlite *.db)"
            )
            if path:
                # Bản đầu tiên chỉ thiết lập giao diện chọn offline.
                # Máy chủ MBTiles nội bộ sẽ được bổ sung ở giai đoạn tiếp theo.
                QMessageBox.information(
                    self, "Bản đồ offline",
                    "Đã chọn tệp. Bộ đọc MBTiles và máy chủ tile nội bộ sẽ được hoàn thiện ở giai đoạn 2."
                )
                self.mode.setCurrentIndex(0)
            else:
                self.mode.setCurrentIndex(0)
