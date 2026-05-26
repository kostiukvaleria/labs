import importlib.util
import pathlib


def load_25_11_server():
    root = pathlib.Path(__file__).resolve().parent
    path = root / "25.11" / "server.py"
    spec = importlib.util.spec_from_file_location("lab25_11_server", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Failed to load 25.11/server.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_25_6_server():
    root = pathlib.Path(__file__).resolve().parent
    path = root / "25.6" / "server.py"
    spec = importlib.util.spec_from_file_location("lab25_6_server", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Failed to load 25.6/server.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_25_6_client():
    root = pathlib.Path(__file__).resolve().parent
    path = root / "25.6" / "client.py"
    spec = importlib.util.spec_from_file_location("lab25_6_client", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Failed to load 25.6/client.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
