import numpy as np
import re
from qgis.PyQt.QtWidgets import QAction
from qgis.core import QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsProject, QgsPointXY

class CassiniShiftCalcPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.action = None

    def initGui(self):
        self.action = QAction("Cassini Tools", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.iface.addVectorToolBarIcon(self.action)
        self.iface.addPluginToVectorMenu("Cassini Tools", self.action)

    def unload(self):
        self.iface.removePluginVectorMenu("Cassini Tools", self.action)
        self.iface.removeVectorToolBarIcon(self.action)

    def run(self):
        from .dialog import CassiniShiftCalcDialog
        dlg = CassiniShiftCalcDialog()
        
        def calculate():
            try:
                cass_crs = QgsCoordinateReferenceSystem.fromProj(dlg.txt_cass_crs.text())
                utm_crs = dlg.src_crs_widget.crs()
                wgs84_xyz_crs = QgsCoordinateReferenceSystem.fromEpsgId(4978)
                
                ctx = QgsProject.instance().transformContext()
                utm_to_wgs_xyz = QgsCoordinateTransform(utm_crs, wgs84_xyz_crs, ctx)
                cass_to_cass_xyz = QgsCoordinateTransform(cass_crs, wgs84_xyz_crs, ctx)
                
                wgs84_xyz = []
                cassini_xyz = []
                
                for ce, cn, ue, un in dlg.pts_inputs:
                    p_wgs = utm_to_wgs_xyz.transform(QgsPointXY(float(ue.text()), float(un.text())))
                    wgs84_xyz.append([p_wgs.x(), p_wgs.y(), p_wgs.z()])
                    
                    p_cass = cass_to_cass_xyz.transform(QgsPointXY(float(ce.text()), float(cn.text())))
                    cassini_xyz.append([p_cass.x(), p_cass.y(), p_cass.z()])
                
                wgs84_xyz = np.array(wgs84_xyz)
                cassini_xyz = np.array(cassini_xyz)
                
                n = len(cassini_xyz)
                A = np.zeros((3 * n, 7))
                L = np.zeros((3 * n, 1))
                
                for i in range(n):
                    X, Y, Z = cassini_xyz[i]
                    Xt, Yt, Zt = wgs84_xyz[i]
                    A[3*i]     = [1, 0, 0,  0,  Z, -Y,  X]
                    A[3*i + 1] = [0, 1, 0, -Z,  0,  X,  Y]
                    A[3*i + 2] = [0, 0, 1,  Y, -X,  0,  Z]
                    L[3*i]     = Xt - X
                    L[3*i + 1] = Yt - Y
                    L[3*i + 2] = Zt - Z

                X_param, _, _, _ = np.linalg.lstsq(A, L, rcond=None)
                
                dx, dy, dz = X_param[0][0], X_param[1][0], X_param[2][0]
                ex = np.degrees(X_param[3][0]) * 3600.0
                ey = np.degrees(X_param[4][0]) * 3600.0
                ez = np.degrees(X_param[5][0]) * 3600.0
                ppm = X_param[6][0] * 1e6
                
                v = np.dot(A, X_param) - L
                rmse = np.sqrt(np.mean(v**2))
                
                generated_proj4 = f"+proj=cass +lat_0=0 +lon_0=35 +x_0=0 +y_0=0 +a=6378350.87 +rf=294.26 +towgs84={dx:.3f},{dy:.3f},{dz:.3f},{ex:.5f},{ey:.5f},{ez:.5f},{ppm:.6f} +units=m +no_defs +type=crs"
                
                report = (
                    f"--- CALCULATED TRANSFORMATION ---\n"
                    f"dX: {dx:+.3f} m | dY: {dy:+.3f} m | dZ: {dz:+.3f} m\n"
                    f"eX: {ex:+.4f}\" | eY: {ey:+.4f}\" | eZ: {ez:+.4f}\"\n"
                    f"Scale Factor: {ppm:+.5f} ppm\n"
                    f"Model Fit Precision (RMSE): {rmse:.3f} meters\n\n"
                    f"--- READY FOR QGIS (CUSTOM CRS PROJ4) ---\n"
                    f"{generated_proj4}"
                )
                dlg.txt_output.setText(report)
                
                # Push the parameters straight to the text field in the other tab
                dlg.txt_conv_source_proj4.setText(generated_proj4)
                
            except Exception as error:
                dlg.txt_output.setText(f"Processing Failure: Check coordinate formats.\nError details: {str(error)}")

        def convert_coordinates():
            try:
                source_proj4_str = dlg.txt_conv_source_proj4.text().strip()
                if not source_proj4_str:
                    dlg.txt_batch_output.setText("Error: Source Proj4 text field is empty.")
                    return

                source_crs = QgsCoordinateReferenceSystem.fromProj(source_proj4_str)
                target_crs = dlg.target_crs_widget.crs()
                if not source_crs.isValid() or not target_crs.isValid():
                    dlg.txt_batch_output.setText("Error: Verify both projection definitions are valid.")
                    return
                
                ctx = QgsProject.instance().transformContext()
                transformer = QgsCoordinateTransform(source_crs, target_crs, ctx)
                
                input_text = dlg.txt_batch_input.toPlainText().strip()
                if not input_text:
                    dlg.txt_batch_output.setText("No input coordinate rows detected.")
                    return
                
                lines = input_text.split('\n')
                output_rows = []
                
                if len(lines) > 100:
                    dlg.txt_batch_output.setText("Warning: Processing load limit exceeded. Please limit batch size to around 50-100 entries.")
                    return

                for index, line in enumerate(lines):
                    line = line.strip()
                    if not line:
                        continue
                    
                    tokens = re.split(r'[\s,;\t]+', line)
                    if len(tokens) < 2:
                        output_rows.append(f"Row {index+1}: Parsing error (Missing coordinate column split)")
                        continue
                        
                    try:
                        east = float(tokens[0])
                        north = float(tokens[1])
                        
                        pt_out = transformer.transform(QgsPointXY(east, north))
                        output_rows.append(f"{pt_out.x():.3f}\t{pt_out.y():.3f}")
                    except ValueError:
                        output_rows.append(f"Row {index+1}: Invalid numerical value entry.")
                
                dlg.txt_batch_output.setText("\n".join(output_rows))
                
            except Exception as error:
                dlg.txt_batch_output.setText(f"Batch transformation crashed.\nDetails: {str(error)}")

        dlg.btn_run.clicked.connect(calculate)
        dlg.btn_convert.clicked.connect(convert_coordinates)
        dlg.exec_()