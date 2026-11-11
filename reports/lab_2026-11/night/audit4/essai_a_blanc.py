"""Seul appel autorisé au lanceur : --dry-run, CSV redirigé dans audit4/."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sondes  # installe le garde-fou .env / données interdites / réseau

sondes.launcher.OUT = Path(__file__).resolve().parent / 'dry_run'
sondes.launcher.main(['--dry-run'])
