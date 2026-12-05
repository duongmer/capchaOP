import importlib.util
import os
import subprocess
import sys

THU_MUC_DU_AN = os.path.dirname(os.path.abspath(__file__))


def lay_python_venv() -> str:
    venv_py = (
        os.path.join(THU_MUC_DU_AN, ".venv", "Scripts", "python.exe")
        if os.name == "nt"
        else os.path.join(THU_MUC_DU_AN, ".venv", "bin", "python")
    )
    return venv_py if os.path.exists(venv_py) else ""


def tu_dong_dung_venv(script_path: str, luon_uu_tien_venv: bool = False) -> None:
    if sys.prefix != getattr(sys, "base_prefix", sys.prefix):
        return

    venv_py = lay_python_venv()
    if not venv_py:
        return

    if os.path.abspath(sys.executable).lower() == os.path.abspath(venv_py).lower():
        return

    if luon_uu_tien_venv or importlib.util.find_spec("cv2") is None:
        ket_qua = subprocess.run([venv_py, os.path.abspath(script_path), *sys.argv[1:]])
        sys.exit(ket_qua.returncode)
