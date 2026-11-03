"""
Service de conversion et gestion multi-devises pour CVPro.
Monnaie de référence centrale : GNF (Franc Guinéen).
Permet la conversion automatique et l'affichage multi-devises
pour les candidats de toute l'Afrique et de l'international.
"""

from decimal import Decimal, ROUND_HALF_UP


# ── Taux de référence (1 Unité de la devise = X GNF) ────────────────────────
# Exemple : 1 EUR = ~9 500 GNF, 1 FCFA (XOF/XAF) = ~14.5 GNF, 1 USD = ~8 700 GNF
TAUX_DEVISES_VERS_GNF = {
    'GNF': Decimal('1.0'),            # Base
    'FCFA': Decimal('14.5'),          # Franc CFA (Afrique de l'Ouest / Centrale)
    'XOF': Decimal('14.5'),           # Alias XOF
    'XAF': Decimal('14.5'),           # Alias XAF
    'EUR': Decimal('9500.0'),         # Euro (Europe & Diaspora)
    'USD': Decimal('8700.0'),         # Dollar US
    'CAD': Decimal('6400.0'),         # Dollar Canadien
    'GBP': Decimal('11200.0'),        # Livre Sterling
    'MAD': Decimal('870.0'),          # Dirham Marocain
    'NGN': Decimal('6.0'),            # Naira Nigérian
    'GHS': Decimal('560.0'),          # Cedi Ghanéen
}

# ── Métadonnées des devises (Symboles, Noms, Drapeaux) ──────────────────────
CATALOGUE_DEVISES = {
    'GNF': {
        'code': 'GNF',
        'nom': 'Franc Guinéen',
        'symbole': 'GNF',
        'drapeau': '🇬🇳',
        'pays': 'Guinée',
        'arrondi': 0,  # Pas de centimes
    },
    'FCFA': {
        'code': 'FCFA',
        'nom': 'Franc CFA (XOF / XAF)',
        'symbole': 'FCFA',
        'drapeau': '🇨🇮 🇸🇳 🇨🇲',
        'pays': 'UEMOA / CEMAC (Côte d\'Ivoire, Sénégal, Cameroun...)',
        'arrondi': 0,
    },
    'EUR': {
        'code': 'EUR',
        'nom': 'Euro',
        'symbole': '€',
        'drapeau': '🇪🇺',
        'pays': 'Europe / France',
        'arrondi': 2,
    },
    'USD': {
        'code': 'USD',
        'nom': 'Dollar Américain',
        'symbole': '$',
        'drapeau': '🇺🇸',
        'pays': 'International / USA',
        'arrondi': 2,
    },
    'CAD': {
        'code': 'CAD',
        'nom': 'Dollar Canadien',
        'symbole': 'CA$',
        'drapeau': '🇨🇦',
        'pays': 'Canada',
        'arrondi': 2,
    },
    'MAD': {
        'code': 'MAD',
        'nom': 'Dirham Marocain',
        'symbole': 'DH',
        'drapeau': '🇲🇦',
        'pays': 'Maroc',
        'arrondi': 1,
    },
    'NGN': {
        'code': 'NGN',
        'nom': 'Naira Nigérian',
        'symbole': '₦',
        'drapeau': '🇳🇬',
        'pays': 'Nigéria',
        'arrondi': 0,
    },
    'GHS': {
        'code': 'GHS',
        'nom': 'Cedi Ghanéen',
        'symbole': 'GH₵',
        'drapeau': '🇬🇭',
        'pays': 'Ghana',
        'arrondi': 1,
    },
}


def convertir_gnf_en(montant_gnf, devise_cible='FCFA'):
    """
    Convertit un montant exprimé en GNF vers la devise cible.
    Retourne la valeur convertie et arrondie selon la devise.
    """
    montant_dec = Decimal(str(montant_gnf))
    code = devise_cible.upper()
    taux = TAUX_DEVISES_VERS_GNF.get(code, Decimal('1.0'))
    
    if taux <= Decimal('0'):
        return montant_dec

    valeur = montant_dec / taux
    meta = CATALOGUE_DEVISES.get(code, {'arrondi': 2})
    nb_decimales = meta.get('arrondi', 2)

    if nb_decimales == 0:
        return valeur.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    elif nb_decimales == 1:
        return valeur.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
    else:
        return valeur.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def obtenir_tableau_conversions(montant_gnf):
    """
    Retourne la liste complète de toutes les devises avec leur équivalent
    pour un montant de référence en GNF donné.
    """
    resultats = []
    for code, info in CATALOGUE_DEVISES.items():
        valeur_convertie = convertir_gnf_en(montant_gnf, code)
        resultats.append({
            'code': code,
            'nom': info['nom'],
            'symbole': info['symbole'],
            'drapeau': info['drapeau'],
            'pays': info['pays'],
            'montant_converti': valeur_convertie,
            'affichage': f"{valeur_convertie} {info['symbole']}",
            'est_base': code == 'GNF',
        })
    return resultats
