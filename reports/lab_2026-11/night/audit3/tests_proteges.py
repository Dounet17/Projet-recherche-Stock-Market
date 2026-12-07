"""Suite officielle synthétique avec collect neutralisé et garde-fou sur les sources."""
from pathlib import Path
import runpy
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sondes

original_main = sondes.launcher.main
def dry_only(argv=None):
    if argv != ['--dry-run']:
        raise RuntimeError('Audit : tout appel non --dry-run au point d’entrée est interdit')
    return original_main(argv)
sondes.launcher.main = dry_only
runpy.run_path(str(sondes.ROOT / 'tests/test_night_study.py'), run_name='__main__')
