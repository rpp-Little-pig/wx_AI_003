"""Simple desktop launcher for the WeChatBot configuration UI."""
import os
import signal
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QTextEdit, QVBoxLayout, QWidget

try:
    from config_editor import parse_config
except Exception:  # pragma: no cover - fallback if config_editor can't be imported
    parse_config = None

PROJECT_ROOT = Path(__file__).resolve().parent
BACKEND_SCRIPT = PROJECT_ROOT / "config_editor.py"

def _get_port() -> str:
    """Read the configured port from config.py, falling back to 5000."""
    if parse_config is None:
        return "5000"
    try:
        config = parse_config()
        return str(config.get("PORT", "5000"))
    except Exception:
        return "5000"


class Launcher(QWidget):
    def __init__(self):
        super().__init__()
        self.backend_process: Optional[subprocess.Popen] = None
        self.port = _get_port()
        self.setWindowTitle("WeChatBot 桌面版启动器")
        self.resize(420, 260)

        self.status_label = QLabel("后台未启动")
        self.status_label.setAlignment(Qt.AlignCenter)

        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setPlaceholderText("启动日志将显示在此处")

        self.start_button = QPushButton("启动后台")
        self.start_button.clicked.connect(self.start_backend)

        self.stop_button = QPushButton("停止后台")
        self.stop_button.clicked.connect(self.stop_backend)
        self.stop_button.setEnabled(False)

        self.open_button = QPushButton("打开桌面界面")
        self.open_button.clicked.connect(self.open_ui)

        layout = QVBoxLayout()
        layout.addWidget(self.status_label)
        layout.addWidget(self.log_view)
        layout.addWidget(self.start_button)
        layout.addWidget(self.stop_button)
        layout.addWidget(self.open_button)
        self.setLayout(layout)

        self.status_timer = QTimer(self)
        self.status_timer.timeout.connect(self.refresh_status)
        self.status_timer.start(1000)

        self.append_log(f"将使用端口 {self.port} 启动配置界面")
        self.start_backend()

    def append_log(self, message: str) -> None:
        self.log_view.append(message)

    def start_backend(self) -> None:
        if self.backend_process and self.backend_process.poll() is None:
            self.append_log("后台已在运行")
            return

        if not BACKEND_SCRIPT.exists():
            self.append_log("未找到 config_editor.py，无法启动后台")
            return

        self.append_log("正在启动后台服务...")
        try:
            self.backend_process = subprocess.Popen([
                sys.executable,
                str(BACKEND_SCRIPT),
            ])
            self.stop_button.setEnabled(True)
            self.start_button.setEnabled(False)
            self.append_log(f"后台已启动，PID: {self.backend_process.pid}")
            threading.Timer(1.5, self.open_ui).start()
        except OSError as exc:
            self.append_log(f"启动失败: {exc}")

    def stop_backend(self) -> None:
        if not self.backend_process:
            return

        process = self.backend_process
        self.backend_process = None

        if process.poll() is None:
            self.append_log("正在关闭后台服务...")
            try:
                if os.name == "nt":
                    process.send_signal(signal.CTRL_BREAK_EVENT)
                else:
                    process.terminate()
                process.wait(timeout=5)
            except Exception:
                process.kill()
            self.append_log("后台已关闭")

        self.stop_button.setEnabled(False)
        self.start_button.setEnabled(True)

    def open_ui(self) -> None:
        webbrowser.open(f"http://127.0.0.1:{self.port}/")

    def refresh_status(self) -> None:
        if self.backend_process and self.backend_process.poll() is None:
            self.status_label.setText(f"后台运行中 (PID: {self.backend_process.pid})")
        else:
            self.status_label.setText("后台未启动")
            self.stop_button.setEnabled(False)
            self.start_button.setEnabled(True)

    def closeEvent(self, event):  # noqa: N802
        self.stop_backend()
        event.accept()


def main() -> None:
    app = QApplication(sys.argv)
    launcher = Launcher()
    launcher.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
