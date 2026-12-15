"""
bot_builder.so_compiler - Compiles Python (.py) modules into Cython (.so) binaries
on Linux hosts so source code cannot be read, while keeping launcher/config files editable.
"""
import os
import platform
import shutil
import subprocess
import tempfile
from typing import Optional


def make_build_so_script(module_name: str = "bot_core") -> str:
    """Returns a standalone build_so.py script that compiles <module_name>.py -> .so."""
    return (
        "import os\n"
        "from setuptools import setup\n"
        "from Cython.Build import cythonize\n\n"
        "setup(\n"
        f'    name="{module_name}",\n'
        f'    ext_modules=cythonize("{module_name}.py", compiler_directives={{"language_level": "3"}}),\n'
        ")\n"
    )


def can_compile_linux_so() -> bool:
    """Returns True if running on Linux with gcc and Cython available."""
    if platform.system().lower() != "linux":
        return False
    if not shutil.which("gcc"):
        return False
    try:
        import Cython  # noqa: F401
        return True
    except ImportError:
        return False


def compile_to_so(py_source: str, module_name: str = "bot_core") -> Optional[tuple]:
    """
    Attempts to compile `py_source` into a Linux `.so` binary.
    Returns `(so_filename, so_bytes)` on success, or `None` if not on a Linux+gcc+Cython host.
    """
    if not can_compile_linux_so():
        return None

    tmp = tempfile.mkdtemp()
    try:
        py_path = os.path.join(tmp, f"{module_name}.py")
        setup_path = os.path.join(tmp, "build_so.py")
        with open(py_path, "w", encoding="utf-8") as f:
            f.write(py_source)
        with open(setup_path, "w", encoding="utf-8") as f:
            f.write(make_build_so_script(module_name))

        subprocess.run(
            ["python", "build_so.py", "build_ext", "--inplace"],
            cwd=tmp,
            check=True,
            capture_output=True,
        )

        for fname in os.listdir(tmp):
            if fname.startswith(module_name) and fname.endswith(".so"):
                with open(os.path.join(tmp, fname), "rb") as sf:
                    return fname, sf.read()
    except Exception:
        return None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return None
