"""Build a Linux source distribution with offline dependencies and launcher."""

from pathlib import Path
import tarfile


def main() -> None:
    """Package only runtime sources, instructions, and original wheels."""
    root = Path(__file__).resolve().parent
    output = root / 'dist' / 'pac-maze-linux-x86_64.tar.gz'
    output.parent.mkdir(exist_ok=True)
    files = ['pac-man.py', 'config.json', 'install.py', 'Makefile',
             'README.md', 'mlx.md', 'play.sh', 'package.py',
             '.flake8', 'mypy.ini', 'requirements-dev.txt',
             'project_management/STATUS.md', 'licenses/MLX.txt']
    files += [str(p.relative_to(root))
              for p in (root / 'pacman').rglob('*.py')]
    files += [str(p.relative_to(root))
              for p in (root / 'verification').glob('*.py')]
    dependencies = root / 'maze'
    if not dependencies.is_dir():
        dependencies = root.parent / 'maze'
    wheels = ['mazegenerator-2.1.0-py3-none-any.whl',
              'mlx-2.2/ubuntu/mlx-2.2-py3-none-any.whl',
              'mlx-2.2/fedora/mlx-2.2-py3-none-any.whl']
    with tarfile.open(output, 'w:gz') as archive:
        for file in files:
            archive.add(root / file, arcname=f'pac-maze/{file}')
        for wheel in wheels:
            archive.add(dependencies / wheel,
                        arcname=f'pac-maze/maze/{wheel}')
    print(output)


if __name__ == '__main__':
    main()
