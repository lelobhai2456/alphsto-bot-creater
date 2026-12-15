"""
Prepares standalone, pip-installable GitHub repositories for fasttelebot, fast_aiogram, fast_pyrogram, and fastmon.
"""
import os
import shutil
import subprocess

BASE = r"d:\mera\mymodules"
OUT = os.path.join(BASE, "github_repos")
GITHUB_USER = "lelobhai2456"

REPOS = {
    "fasttelebot": {
        "pkg": "fasttg",
        "name": "fasttelebot",
        "desc": "High-Speed TeleBot Framework with 1-line Keyboards, Roles, and Protected Content",
        "deps": ["pyTelegramBotAPI>=4.21.0"],
    },
    "fast_aiogram": {
        "pkg": "fast_aiogram",
        "name": "fast-aiogram",
        "desc": "High-Speed Aiogram 3 Framework with 1-line Keyboards, Roles, and Protected Content",
        "deps": ["aiogram>=3.3.0"],
    },
    "fast_pyrogram": {
        "pkg": "fast_pyrogram",
        "name": "fast-pyrogram",
        "desc": "High-Speed Pyrogram MTProto Framework with 1-line Keyboards, Roles, and Protected Content",
        "deps": ["pyrogram>=2.0.106", "tgcrypto>=1.2.5"],
    },
    "fastmon": {
        "pkg": "fastmon",
        "name": "fastmon",
        "desc": "Ultra-fast Sync & Async MongoDB wrapper for Telegram Bots",
        "deps": ["pymongo>=4.6.0", "motor>=3.3.0"],
    },
    "fastpdf": {
        "pkg": "fastpdf",
        "name": "fastpdf",
        "desc": "Ultra-fast PDF watermarking, watermark removal, formatting, compression & security toolkit",
        "deps": ["pypdf>=4.0.0", "reportlab>=4.0.0", "pillow>=10.0.0"],
    },
}

GITIGNORE = """__pycache__/
*.py[cod]
*.egg-info/
dist/
build/
.env
*.session
*.json
"""


def main():
    os.makedirs(OUT, exist_ok=True)
    for repo_dir, info in REPOS.items():
        rpath = os.path.join(OUT, repo_dir)
        os.makedirs(rpath, exist_ok=True)
        pkg = info["pkg"]
        src_pkg = os.path.join(BASE, pkg)
        dst_pkg = os.path.join(rpath, pkg)

        if os.path.exists(dst_pkg):
            shutil.rmtree(dst_pkg)
        shutil.copytree(src_pkg, dst_pkg, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

        setup_code = f'''from setuptools import setup, find_packages

setup(
    name="{info['name']}",
    version="1.1.0",
    description="{info['desc']}",
    author="{GITHUB_USER}",
    packages=find_packages(),
    install_requires={info['deps']},
    python_requires=">=3.8",
)
'''
        with open(os.path.join(rpath, "setup.py"), "w", encoding="utf-8") as f:
            f.write(setup_code)

        with open(os.path.join(rpath, ".gitignore"), "w", encoding="utf-8") as f:
            f.write(GITIGNORE)

        readme_src = os.path.join(src_pkg, "README.md")
        if os.path.exists(readme_src):
            shutil.copy2(readme_src, os.path.join(rpath, "README.md"))
        else:
            with open(os.path.join(rpath, "README.md"), "w", encoding="utf-8") as f:
                f.write(
                    f"# {repo_dir}\n\n{info['desc']}\n\n"
                    f"## Install\n```bash\npip install git+https://github.com/{GITHUB_USER}/{repo_dir}.git\n```\n"
                )

        if not os.path.exists(os.path.join(rpath, ".git")):
            subprocess.run(["git", "init"], cwd=rpath, check=True)
            subprocess.run(["git", "branch", "-M", "main"], cwd=rpath, check=True)

        subprocess.run(["git", "add", "."], cwd=rpath, check=True)
        subprocess.run(["git", "commit", "-m", f"Initial commit for {repo_dir}"], cwd=rpath, check=False)

        remote_url = f"https://github.com/{GITHUB_USER}/{repo_dir}.git"
        remotes = subprocess.run(["git", "remote"], cwd=rpath, capture_output=True, text=True).stdout.splitlines()
        if "origin" not in remotes:
            subprocess.run(["git", "remote", "add", "origin", remote_url], cwd=rpath, check=True)

        print(f"Prepared: {rpath} -> {remote_url}")


if __name__ == "__main__":
    main()
