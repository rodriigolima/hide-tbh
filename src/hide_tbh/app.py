from pathlib import Path
import ctypes
import datetime
import socket
import sys
import threading
from typing import Optional

import keyboard

try:
    import pystray
    from pystray import MenuItem
    from PIL import Image, ImageDraw
except Exception:
    pystray = None
    MenuItem = None
    Image = None
    ImageDraw = None


SW_HIDE = 0
SW_SHOW = 5
WINDOW_TITLES = ["TaskBarHero"]
HOTKEY = "ctrl+shift+h"
EXIT_KEY = "esc"
MAX_LOG_LINES = 200
LOG_RETENTION_DAYS = 7
INSTANCE_LOCK_HOST = "127.0.0.1"
INSTANCE_LOCK_PORT = 47653

if getattr(sys, "frozen", False):
    PROJECT_ROOT = Path(sys.executable).resolve().parent
    BUNDLE_ROOT = Path(getattr(sys, "_MEIPASS", PROJECT_ROOT))
else:
    PROJECT_ROOT = Path(__file__).resolve().parents[2]
    BUNDLE_ROOT = PROJECT_ROOT

LOG_DIR = PROJECT_ROOT / "logs"
LOG_PATH = LOG_DIR / "hide_tbh.log"

is_window_visible = True
shutdown_event = threading.Event()
tray_icon: Optional["pystray.Icon"] = None
instance_lock_socket: Optional[socket.socket] = None


def sync_window_visibility_state() -> bool:
    global is_window_visible

    found_any = False
    any_visible = False

    for window_title in WINDOW_TITLES:
        hwnd = ctypes.windll.user32.FindWindowW(None, window_title)
        if not hwnd:
            continue

        found_any = True
        if ctypes.windll.user32.IsWindowVisible(hwnd):
            any_visible = True

    if found_any:
        is_window_visible = any_visible

    return found_any


def acquire_single_instance_lock() -> bool:
    global instance_lock_socket

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind((INSTANCE_LOCK_HOST, INSTANCE_LOCK_PORT))
        sock.listen(1)
        instance_lock_socket = sock
        return True
    except OSError:
        sock.close()
        return False


def release_single_instance_lock() -> None:
    global instance_lock_socket

    if instance_lock_socket is None:
        return

    try:
        instance_lock_socket.close()
    finally:
        instance_lock_socket = None


def parse_log_timestamp(line: str) -> Optional[datetime.datetime]:
    if not line.startswith("["):
        return None

    end_idx = line.find("]")
    if end_idx <= 1:
        return None

    timestamp_text = line[1:end_idx]
    try:
        return datetime.datetime.strptime(timestamp_text, "%d/%m/%Y %H:%M:%S")
    except ValueError:
        return None


def trim_log() -> None:
    if not LOG_PATH.exists():
        return

    lines = LOG_PATH.read_text(encoding="utf-8", errors="ignore").splitlines()
    cutoff = datetime.datetime.now() - datetime.timedelta(days=LOG_RETENTION_DAYS)
    recent_lines = []

    for line in lines:
        parsed_ts = parse_log_timestamp(line)
        if parsed_ts is None or parsed_ts >= cutoff:
            recent_lines.append(line)

    if len(recent_lines) > MAX_LOG_LINES:
        recent_lines = recent_lines[-MAX_LOG_LINES:]

    if recent_lines == lines:
        return

    if recent_lines:
        LOG_PATH.write_text("\n".join(recent_lines) + "\n", encoding="utf-8")
    else:
        LOG_PATH.write_text("", encoding="utf-8")


def write_log(message: str) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    trim_log()
    timestamp = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    with LOG_PATH.open("a", encoding="utf-8") as log_file:
        log_file.write(f"[{timestamp}] {message}\n")


def create_default_tray_image(size: int = 64):
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    # Base circular shape inspired by Steam tray icon.
    draw.ellipse((4, 4, size - 4, size - 4), fill=(26, 40, 58, 255))
    draw.ellipse((8, 8, size - 8, size - 8), fill=(19, 31, 46, 255))

    # Small top-right joint.
    draw.ellipse((size * 0.58, size * 0.14, size * 0.88, size * 0.44), fill=(245, 248, 252, 255))
    draw.ellipse((size * 0.64, size * 0.20, size * 0.82, size * 0.38), fill=(19, 31, 46, 255))

    # Main arm and center joint.
    draw.line((size * 0.34, size * 0.56, size * 0.68, size * 0.30), fill=(245, 248, 252, 255), width=6)
    draw.ellipse((size * 0.22, size * 0.50, size * 0.48, size * 0.76), fill=(245, 248, 252, 255))
    draw.ellipse((size * 0.28, size * 0.56, size * 0.42, size * 0.70), fill=(19, 31, 46, 255))

    return image


def get_tray_image():
    icon_candidates = [
        PROJECT_ROOT / "assets" / "HideTBH.ico",
        BUNDLE_ROOT / "assets" / "HideTBH.ico",
    ]
    for icon_path in icon_candidates:
        if icon_path.exists():
            return Image.open(icon_path)
    return create_default_tray_image()


def request_shutdown(reason: str) -> None:
    global tray_icon

    if shutdown_event.is_set():
        return

    # On close, restore TaskBarHero if currently hidden.
    if not is_window_visible:
        set_windows_visibility(True)

    write_log(f"Encerramento solicitado: {reason}")
    shutdown_event.set()
    if tray_icon is not None:
        tray_icon.stop()


def on_tray_close(icon, _item) -> None:
    request_shutdown("Menu da bandeja (Fechar)")


def on_tray_open(icon, _item) -> None:
    set_windows_visibility(True)


def on_tray_hide(icon, _item) -> None:
    set_windows_visibility(False)


def should_show_open(_item) -> bool:
    sync_window_visibility_state()
    return not is_window_visible


def should_show_hide(_item) -> bool:
    sync_window_visibility_state()
    return is_window_visible


def refresh_tray_menu() -> None:
    if tray_icon is None:
        return

    update_menu = getattr(tray_icon, "update_menu", None)
    if callable(update_menu):
        update_menu()


def run_hotkeys_loop() -> None:
    keyboard.add_hotkey(HOTKEY, toggle_windows)
    keyboard.add_hotkey(EXIT_KEY, lambda: request_shutdown("Tecla ESC"))
    shutdown_event.wait()
    keyboard.unhook_all_hotkeys()


def toggle_windows() -> None:
    set_windows_visibility(not is_window_visible)


def set_windows_visibility(make_visible: bool) -> None:
    global is_window_visible

    try:
        found_any = False
        for window_title in WINDOW_TITLES:
            hwnd = ctypes.windll.user32.FindWindowW(None, window_title)
            if not hwnd:
                write_log(f"Janela nao encontrada: {window_title}")
                continue

            found_any = True
            command = SW_SHOW if make_visible else SW_HIDE
            ctypes.windll.user32.ShowWindow(hwnd, command)

        if found_any:
            is_window_visible = make_visible
        refresh_tray_menu()
        write_log(f"Toggle executado. Visivel={is_window_visible}")
    except Exception as error:
        write_log(f"Erro ao alternar janela: {error}")


def main() -> None:
    global tray_icon

    if not acquire_single_instance_lock():
        write_log("Segunda instancia detectada. Encerrando nova execucao.")
        return

    try:
        trim_log()
        sync_window_visibility_state()
        write_log("Sistema iniciado.")

        if pystray is None or Image is None:
            write_log("Dependencias de bandeja nao encontradas. Executando modo sem bandeja.")
            run_hotkeys_loop()
            write_log("Sistema encerrado.")
            return

        hotkeys_thread = threading.Thread(target=run_hotkeys_loop, daemon=True)
        hotkeys_thread.start()

        tray_menu = pystray.Menu(
            MenuItem("Abrir", on_tray_open, visible=should_show_open),
            MenuItem("Esconder", on_tray_hide, visible=should_show_hide),
            MenuItem("Fechar", on_tray_close),
        )
        tray_icon = pystray.Icon("HideTBH", get_tray_image(), "HideTBH", tray_menu)
        tray_icon.run()

        shutdown_event.set()
        hotkeys_thread.join(timeout=2)
        write_log("Sistema encerrado.")
    except Exception as error:
        write_log(f"Erro fatal que derrubou o script: {error}")
    finally:
        release_single_instance_lock()
