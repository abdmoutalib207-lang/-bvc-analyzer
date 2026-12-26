"""Audit du 26/12/2026 (Mi10, Mi3) : une erreur large laisse une trace ; un dividende n'est pas un volume perdu."""
import ast
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))
from pipeline.recoupements import mouvement_sans_volume as mvt  # noqa: E402


def test_aucune_erreur_large_avalee():
    muets = []
    for f in [RACINE / "update_data.py", *(RACINE / "pipeline").rglob("*.py"), *(RACINE / "tools").glob("*.py")]:
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if (isinstance(n, ast.ExceptHandler) and len(n.body) == 1 and isinstance(n.body[0], (ast.Pass, ast.Continue))
                    and (n.type is None or ast.unparse(n.type) in ("Exception", "BaseException"))):
                muets.append(f"{f.relative_to(RACINE)}:{n.lineno}")
    assert not muets, muets


def test_fusion_echouee_conserve_l_historique():
    """L'historique du disque survit à une fusion qui échoue (generate_candles, voie Excel)."""
    for nom in ("generate_candles.py", "collect_history_bvcscrap.py"):
        s = (RACINE / "pipeline" / nom).read_text(encoding="utf-8")
        for bloc in s.split("fusion avec l'historique impossible")[1:]:
            assert bloc.split("\n")[1].strip() == "continue", nom


def _s(v, c=(100.0, 96.0)):
    return [{"d": "2026-09-07", "c": c[0], "v": 5}, {"d": "2026-09-08", "c": c[1], "v": v}]


def test_mouvement_sans_volume():
    div = [{"detachement": "2026-09-08", "montant": 4.0}]
    assert mvt(_s(0), [])                                   # volume perdu
    assert not mvt(_s(0), div) and not mvt(_s(9), [])       # dividende ; échange réel
    assert mvt(_s(0, (100.0, 90.0)), div)                   # la baisse dépasse le dividende
    assert mvt(_s(0), [{"detachement": "2026-09-01", "montant": 4.0}])
    assert not mvt(_s(0, (100.0, 100.0)), []) and not mvt([], [])
