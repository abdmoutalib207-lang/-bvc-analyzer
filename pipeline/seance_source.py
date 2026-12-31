"""Dernière séance observée à l'extérieur du dépôt : la source de tête, ou le
site officiel de la Bourse quand elle refuse de répondre (31/12/2026).

Bibliothèque standard seulement : le contrôle du soir et la porte de rattrapage
tournent sans rien installer."""
import json
import ssl
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen
from bvc_config import IDB_TICKER_MAP, est_ferie_prevu, heure_maroc, seance_annulee
from pipeline import bourse_officielle

CANDLES = Path(__file__).resolve().parent / 'candles'
_DEPUIS_LA_BOURSE = {code: nous for nous, code in IDB_TICKER_MAP.items()}   # SNA y est Stokvis


def lire_date_cdg(lignes, aujourd_hui=None):
    aujourd_hui = aujourd_hui or heure_maroc().date().isoformat()
    dates = Counter()
    for r in lignes:
        try:
            d = datetime.strptime(str(r.get('DateDernierCours', ''))[:10], '%d/%m/%Y').date().isoformat()
            cote = float(r.get('Cours') or 0) > 0 and float(r.get('QteEchangee') or 0) > 0
        except (ValueError, TypeError):
            continue
        if cote and d <= aujourd_hui and not seance_annulee(d):
            dates[d] += 1
    recevables = [d for d, n in dates.items() if n >= 20]
    if not recevables:
        raise ValueError('Pas de séance CDG datée sur au moins 20 titres')
    return max(recevables)


def _seance_cdg():
    params = [('Lang_', 'S', 'fr'), ('Espace_', 'I', '1'), ('IdPartener_', 'I', '1'),
              ('TypeStocks_', 'S', '1'), ('TypeCotation_', 'S', '0')]
    body = {'ACTIONS': [{'ACTION': {'NAME': 'MARKET-RESUME', 'TYPE': 'SELECT', 'VALUE': 'MARKET-RESUME'},
                         'PARAMS': [dict(NAME=n, TYPE=t, VALUE=v) for n,t,v in params]}]}
    req = Request('https://www.cdgcapitalbourse.ma/api/', data=json.dumps(body).encode(),
                  headers={'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0',
                           'Referer': 'https://www.cdgcapitalbourse.ma/Bourse/market'})
    with urlopen(req, timeout=30) as response:
        bloc = json.load(response)[0]['MARKET-RESUME']
    if not bloc.get('Valid'):
        raise ValueError('Réponse CDG invalide')
    lignes = bloc['Data']
    if lignes and isinstance(lignes[0], list):
        lignes = lignes[0]
    return lire_date_cdg(lignes)


def _derniere_bougie(ticker):
    try:
        serie = json.loads((CANDLES / f'{ticker}.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return serie[-1] if isinstance(serie, list) and serie else None


def _sans_seance(jour):
    return (datetime.fromisoformat(jour).weekday() >= 5
            or bool(est_ferie_prevu(jour)) or bool(seance_annulee(jour)))


def _page_officielle():
    """La page des actions. La vérification TLS reste entière : on fournit
    seulement le certificat intermédiaire que le serveur n'envoie pas."""
    contexte = ssl.create_default_context()
    contexte.load_verify_locations(bourse_officielle.INTERMEDIAIRE)
    req = Request(bourse_officielle.BASE + 'actions',
                  headers={'User-Agent': 'Mozilla/5.0', 'Accept-Language': 'fr'})
    with urlopen(req, timeout=30, context=contexte) as reponse:
        return bourse_officielle.extraire(reponse.read().decode('utf-8'))


def lire_date_officielle(bloc, derniere_bougie=None):
    """La séance que montre la page officielle.

    La page ne dit pas sa séance. Nos bougies servent seulement à reconnaître
    une séance qu'elle montre ENCORE ; une page qui en diffère est une séance
    nouvelle, datée du jour de lecture — le moteur en retard est donc bien vu."""
    cotes, _ = bourse_officielle.cotations(
        _DEPUIS_LA_BOURSE, derniere_bougie or _derniere_bougie, _sans_seance, bloc)
    if len(cotes) < 20:
        raise ValueError('pas de séance établie sur au moins 20 titres')
    return next(iter(cotes.values()))['asof']


def derniere_seance_source():
    try:
        return _seance_cdg()
    except Exception as refus:
        print(f'Source de tête non lue ({refus}) : séance lue sur le site de la Bourse.',
              file=sys.stderr)
        try:
            return lire_date_officielle(_page_officielle())
        except Exception as err:
            raise ValueError(f'source de tête : {refus} ; site de la Bourse : {err}') from err
