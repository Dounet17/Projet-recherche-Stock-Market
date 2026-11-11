"""Lance le seul --dry-run autorisé en redirigeant ses sorties vers l'audit.
Distinct du recalcul indépendant, ce contrôle importe volontairement le lanceur.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'reports'))
import run_night_study
run_night_study.OUT=Path(__file__).resolve().parent/'dry_run'
run_night_study.main(['--dry-run'])
