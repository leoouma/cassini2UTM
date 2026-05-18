from qgis.PyQt.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                                 QLineEdit, QPushButton, QTextEdit, QGroupBox,
                                 QTabWidget, QWidget)
from qgis.gui import QgsProjectionSelectionWidget
from qgis.core import QgsCoordinateReferenceSystem

class CassiniShiftCalcDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cassini Tools")
        self.resize(650, 650)
        
        # Main layout holds the tab widget
        main_layout = QVBoxLayout()
        self.tabs = QTabWidget()
        
        # Create Tab Widgets
        self.tab_finder = QWidget()
        self.tab_converter = QWidget()
        
        self.tabs.addTab(self.tab_finder, "1. Datum Shift Finder")
        self.tabs.addTab(self.tab_converter, "2. Cassini Converter")
        
        # Build both tabs
        self.setup_finder_tab()
        self.setup_converter_tab()
        
        main_layout.addWidget(self.tabs)
        self.setLayout(main_layout)
        
    def setup_finder_tab(self):
        finder_layout = QVBoxLayout()
        
        finder_layout.addWidget(QLabel("<b>Cassini Base CRS String:</b>"))
        self.txt_cass_crs = QLineEdit("+proj=cass +lat_0=0 +lon_0=35 +x_0=0 +y_0=0 +a=6378350.87 +rf=294.26 +units=m +no_defs")
        finder_layout.addWidget(self.txt_cass_crs)
        
        finder_layout.addWidget(QLabel("<b>Control Points Reference CRS:</b>"))
        self.src_crs_widget = QgsProjectionSelectionWidget()
        self.src_crs_widget.setCrs(QgsCoordinateReferenceSystem.fromEpsgId(21037))
        finder_layout.addWidget(self.src_crs_widget)
        
        finder_layout.addWidget(QLabel("<br><b>Enter 4 Control Points (Format: Cassini_E, Cassini_N, Ref_E, Ref_N):</b>"))
        self.pts_inputs = []
        defaults = [
            ("12500.0", "-4500.0", "257000.0", "9862000.0"),
            ("13200.0", "-3100.0", "257710.0", "9863410.0"),
            ("11100.0", "-5200.0", "255590.0", "9861320.0"),
            ("14500.0", "-3900.0", "259010.0", "9862620.0"),
        ]
        for i in range(4):
            row = QHBoxLayout()
            row.addWidget(QLabel(f"Pt {i+1}:"))
            ce = QLineEdit(defaults[i][0]); cn = QLineEdit(defaults[i][1])
            ue = QLineEdit(defaults[i][2]); un = QLineEdit(defaults[i][3])
            row.addWidget(ce); row.addWidget(cn); row.addWidget(ue); row.addWidget(un)
            self.pts_inputs.append((ce, cn, ue, un))
            finder_layout.addLayout(row)
            
        self.btn_run = QPushButton("Compute Parameters")
        self.btn_run.setStyleSheet("font-weight: bold; background-color: #e1e1e1; min-height: 30px;")
        finder_layout.addWidget(self.btn_run)
        
        finder_layout.addWidget(QLabel("<b>Output Metrics & Generated Proj4:</b>"))
        self.txt_output = QTextEdit()
        self.txt_output.setReadOnly(True)
        finder_layout.addWidget(self.txt_output)
        
        self.tab_finder.setLayout(finder_layout)
        
    def setup_converter_tab(self):
        conv_layout = QVBoxLayout()
        
        conv_layout.addWidget(QLabel("<b>Source Cassini Proj4 String:</b>"))
        self.txt_conv_source_proj4 = QLineEdit("+proj=cass +lat_0=0 +lon_0=35 +x_0=0 +y_0=0 +a=6378350.87 +rf=294.26 +units=m +no_defs")
        self.txt_conv_source_proj4.setPlaceholderText("Paste Cassini Proj4 string here (with or without +towgs84)...")
        conv_layout.addWidget(self.txt_conv_source_proj4)
        
        conv_layout.addWidget(QLabel("<b>Target Output CRS:</b>"))
        self.target_crs_widget = QgsProjectionSelectionWidget()
        self.target_crs_widget.setCrs(QgsCoordinateReferenceSystem.fromEpsgId(21037))
        conv_layout.addWidget(self.target_crs_widget)
        
        # Side-by-Side Data Boxes Container
        row_io = QHBoxLayout()
        
        # Input Box Layout
        col_in = QVBoxLayout()
        col_in.addWidget(QLabel("<b>Input Coordinates (Easting Northing):</b>"))
        self.txt_batch_input = QTextEdit()
        self.txt_batch_input.setPlaceholderText("Paste rows here from Excel or plain text:\n12000.0  -4000.0\n12150.5  -3890.2")
        self.txt_batch_input.setText("12000.0\t-4000.0\n13000.0\t-3500.0\n11500.0\t-4800.0")
        col_in.addWidget(self.txt_batch_input)
        
        # Output Box Layout
        col_out = QVBoxLayout()
        col_out.addWidget(QLabel("<b>Converted Target Output:</b>"))
        self.txt_batch_output = QTextEdit()
        self.txt_batch_output.setReadOnly(True)
        self.txt_batch_output.setPlaceholderText("Converted coordinates will output here...")
        col_out.addWidget(self.txt_batch_output)
        
        row_io.addLayout(col_in)
        row_io.addLayout(col_out)
        conv_layout.addLayout(row_io)
        
        # Action Trigger Button
        self.btn_convert = QPushButton("Batch Convert to Target CRS")
        self.btn_convert.setStyleSheet("font-weight: bold; color: white; background-color: #2b8cbe; min-height: 35px;")
        conv_layout.addWidget(self.btn_convert)
        
        self.tab_converter.setLayout(conv_layout)