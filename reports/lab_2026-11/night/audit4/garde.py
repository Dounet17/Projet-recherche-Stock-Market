"""Garde des scripts audit4 : aucune source interdite et aucun réseau."""
from pathlib import Path
import sys

def guard(event, args):
    if event == 'open' and isinstance(args[0], (str, bytes)):
        path = str(args[0]).lower()
        if Path(path).name.startswith('.env') or 'holdout' in path or ('/data/' in path and ('2025' in path or '2026' in path)):
            raise RuntimeError('Source interdite : ' + path)
    if event in ('socket.connect', 'socket.getaddrinfo'):
        raise RuntimeError('Réseau interdit dans cet audit')

sys.addaudithook(guard)
