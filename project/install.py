"""Install the two supplied wheels offline into an isolated environment."""

import os
from pathlib import Path
import platform
import subprocess
import sys
import venv
import zipfile


def main() -> int:
    """Create a venv without pip and extract unchanged pure-Python wheels."""
    root = Path(__file__).resolve().parent
    try:
        if sys.version_info < (3, 10):
            raise RuntimeError('Python 3.10 or later is required.')
        if sys.platform != 'linux' or platform.machine() != 'x86_64':
            raise RuntimeError('Bundled MLX binaries require Linux x86_64.')
        distro = os.environ.get('MLX_DISTRO', 'ubuntu')
        if distro not in ('ubuntu', 'fedora'):
            raise ValueError('MLX_DISTRO must be ubuntu or fedora.')
        target = root / '.venv'
        python = target / 'bin' / 'python'
        if not python.exists():
            venv.EnvBuilder(with_pip=False).create(target)
        site = subprocess.check_output([
            str(python), '-c',
            'import sysconfig; print(sysconfig.get_path("purelib"))'],
            text=True).strip()
        dependencies = root / 'maze'
        if not dependencies.is_dir():
            dependencies = root.parent / 'maze'
        wheels = [dependencies / 'mazegenerator-2.1.0-py3-none-any.whl',
                  dependencies / 'mlx-2.2' / distro
                  / 'mlx-2.2-py3-none-any.whl']
        for wheel in wheels:
            with zipfile.ZipFile(wheel) as archive:
                archive.extractall(site)
        print('Installed supplied wheels offline. Run: make run')
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError,
            zipfile.BadZipFile) as exc:
        print(f'Installation failed: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
