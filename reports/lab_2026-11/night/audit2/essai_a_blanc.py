"""Lancer uniquement --dry-run, en redirigeant aussi son CSV hors des suivis."""
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[4]
main = runpy.run_path(str(ROOT/'reports/run_night_study.py'),run_name='audit2_launcher')['main']
main.__globals__['OUT'] = Path(__file__).resolve().parent/'dry_run'
main(['--dry-run'])
