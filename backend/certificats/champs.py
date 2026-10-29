"""
Catalogue des champs d'un certificat : statut, source, colonnes Excel.
Référence unique pour l'éditeur, l'import et le modèle Excel téléchargeable.
"""
import unicodedata
from datetime import date
from types import SimpleNamespace


COLONNES_EXCEL_OBLIGATOIRES = (
    {'cle': 'prenom', 'entete': 'Prénom', 'aliases': ('prenom',)},
    {'cle': 'nom', 'entete': 'Nom', 'aliases': ('nom',)},
    {'cle': 'email', 'entete': 'Email', 'aliases': ('email', 'mail', 'e-mail', 'courriel')},
)

COLONNES_EXCEL_OPTIONNELLES = (
    {
        'flag': 'afficher_note',
        'cle': 'note',
        'entete': 'Note',
        'aliases': ('note', 'score', 'note/score'),
        'exemple': '16/20',
    },
    {
        'flag': 'afficher_mention',
        'cle': 'mention',
        'entete': 'Mention',
        'aliases': ('mention', 'mention speciale', 'mention spéciale'),
        'exemple': 'Bien',
    },
    {
        'flag': 'afficher_date_naissance',
        'cle': 'date_naissance',
        'entete': 'Date de naissance',
        'aliases': ('date de naissance', 'datenaissance', 'naissance'),
        'exemple': '12/03/1998',
    },
)

MENTIONS_SUGGEREES = (
    'Assez bien',
    'Bien',
    'Très bien',
    'Excellent',
    'Félicitations du jury',
)


def normaliser_entete(valeur):
    texte = unicodedata.normalize('NFD', str(valeur or '').strip().lower())
    texte = ''.join(c for c in texte if unicodedata.category(c) != 'Mn')
    return ''.join(c for c in texte if c.isalnum())


def _aliases_normalises(aliases):
    return {normaliser_entete(a) for a in aliases}


def colonnes_excel_actives(template):
    """Colonnes du modèle Excel : obligatoires + optionnelles cochées."""
    colonnes = [{'cle': c['cle'], 'entete': c['entete'], 'obligatoire': True} for c in COLONNES_EXCEL_OBLIGATOIRES]
    for col in COLONNES_EXCEL_OPTIONNELLES:
        if getattr(template, col['flag'], False):
            colonnes.append({
                'cle': col['cle'],
                'entete': col['entete'],
                'obligatoire': False,
                'exemple': col.get('exemple', ''),
            })
    return colonnes


def mapper_entetes_excel(headers):
    """Associe chaque clé connue à l'index de colonne (ou None)."""
    index_par_alias = {}
    for idx, header in enumerate(headers):
        index_par_alias[normaliser_entete(header)] = idx

    mapping = {}
    for col in COLONNES_EXCEL_OBLIGATOIRES:
        mapping[col['cle']] = _trouver_index(index_par_alias, col)
    for col in COLONNES_EXCEL_OPTIONNELLES:
        mapping[col['cle']] = _trouver_index(index_par_alias, col)

    # Fichiers historiques : Prénom | Nom | Email en colonnes A-C
    if mapping['prenom'] is None and mapping['nom'] is None and mapping['email'] is None and len(headers) >= 3:
        mapping['prenom'], mapping['nom'], mapping['email'] = 0, 1, 2
    return mapping


def _trouver_index(index_par_alias, col):
    for alias in _aliases_normalises(col['aliases'] + (col['entete'],)):
        if alias in index_par_alias:
            return index_par_alias[alias]
    return None


def cellule(row, index):
    if index is None or index >= len(row) or row[index] is None:
        return ''
    return str(row[index]).strip()


def nom_organisme(formation):
    if getattr(formation, 'organisme', None):
        return formation.organisme.strip()
    formateur = getattr(formation, 'formateur', None)
    if formateur:
        nom = formateur.get_full_name() or ''
        if nom.strip():
            return nom.strip()
        return formateur.username
    return ''


def date_delivrance_effective(formation, date_generation=None):
    if getattr(formation, 'date_delivrance', None):
        return formation.date_delivrance
    if date_generation:
        return date_generation.date() if hasattr(date_generation, 'date') else date_generation
    return date.today()


def extraire_donnee(diplome, *cles):
    donnees = getattr(diplome, 'donnees', None) or {}
    if not isinstance(donnees, dict):
        return ''
    normalises = {normaliser_entete(k): v for k, v in donnees.items()}
    for cle in cles:
        valeur = donnees.get(cle)
        if valeur not in (None, ''):
            return str(valeur)
        valeur = normalises.get(normaliser_entete(cle))
        if valeur not in (None, ''):
            return str(valeur)
    return ''


def lignes_complementaires(diplome, formation, template):
    """Lignes visibles sous l'intitulé, selon les cases cochées."""
    lignes = []
    if getattr(template, 'afficher_duree', False) and getattr(formation, 'duree', ''):
        lignes.append({'label': 'Durée', 'valeur': formation.duree})
    if getattr(template, 'afficher_dates_session', False) and (formation.date_debut or formation.date_fin):
        debut = formation.date_debut.strftime('%d/%m/%Y') if formation.date_debut else '…'
        fin = formation.date_fin.strftime('%d/%m/%Y') if formation.date_fin else '…'
        lignes.append({'label': 'Session', 'valeur': f'{debut} – {fin}'})
    if getattr(template, 'afficher_note', False):
        note = extraire_donnee(diplome, 'Note', 'note', 'score')
        if note:
            lignes.append({'label': 'Note', 'valeur': note})
    if getattr(template, 'afficher_mention', False):
        mention = extraire_donnee(diplome, 'Mention', 'mention') or getattr(formation, 'mention_defaut', '')
        if mention:
            lignes.append({'label': 'Mention', 'valeur': mention})
    if getattr(template, 'afficher_date_naissance', False):
        naissance = extraire_donnee(diplome, 'Date de naissance', 'date_naissance', 'naissance')
        if naissance:
            lignes.append({'label': 'Né(e) le', 'valeur': naissance})
    if getattr(template, 'afficher_programme', False) and getattr(formation, 'programme', ''):
        lignes.append({'label': 'Programme', 'valeur': formation.programme})
    return lignes


def calculer_luminance(hex_color):
    """Calcule la luminance relative d'une couleur hex selon WCAG 2.1."""
    if not hex_color:
        return 1.0
    hex_color = hex_color.lstrip('#')
    if len(hex_color) == 3:
        hex_color = ''.join([c * 2 for c in hex_color])
    try:
        r, g, b = [int(hex_color[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
        r = r / 12.92 if r <= 0.03928 else ((r + 0.055) / 1.055) ** 2.4
        g = g / 12.92 if g <= 0.03928 else ((g + 0.055) / 1.055) ** 2.4
        b = b / 12.92 if b <= 0.03928 else ((b + 0.055) / 1.055) ** 2.4
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    except Exception:
        return 1.0


def couleur_texte_selon_fond(hex_color, couleur_sombre="#1E293B", couleur_claire="#F8FAFC"):
    """Retourne une couleur sombre ou claire garantissant un contraste WCAG AA."""
    lum = calculer_luminance(hex_color)
    return couleur_sombre if lum > 0.42 else couleur_claire


DUMMY_QR_SVG = """<svg class="qr-code-img dummy-qr-svg" width="48" height="48" viewBox="0 0 29 29" xmlns="http://www.w3.org/2000/svg" shape-rendering="crispEdges" style="display:inline-block; vertical-align:middle; border:1px solid rgba(0,0,0,0.1); border-radius:4px; padding:2px; background:#ffffff;">
<rect width="29" height="29" fill="#ffffff"/>
<rect x="2" y="2" width="7" height="7" fill="#111827"/><rect x="3" y="3" width="5" height="5" fill="#ffffff"/><rect x="4" y="4" width="3" height="3" fill="#111827"/>
<rect x="20" y="2" width="7" height="7" fill="#111827"/><rect x="21" y="3" width="5" height="5" fill="#ffffff"/><rect x="22" y="4" width="3" height="3" fill="#111827"/>
<rect x="2" y="20" width="7" height="7" fill="#111827"/><rect x="3" y="21" width="5" height="5" fill="#ffffff"/><rect x="4" y="22" width="3" height="3" fill="#111827"/>
<rect x="18" y="18" width="5" height="5" fill="#111827"/><rect x="19" y="19" width="3" height="3" fill="#ffffff"/><rect x="20" y="20" width="1" height="1" fill="#111827"/>
<rect x="10" y="4" width="1" height="1" fill="#111827"/><rect x="12" y="4" width="1" height="1" fill="#111827"/><rect x="14" y="4" width="1" height="1" fill="#111827"/><rect x="16" y="4" width="1" height="1" fill="#111827"/>
<rect x="4" y="10" width="1" height="1" fill="#111827"/><rect x="4" y="12" width="1" height="1" fill="#111827"/><rect x="4" y="14" width="1" height="1" fill="#111827"/><rect x="4" y="16" width="1" height="1" fill="#111827"/>
<rect x="10" y="2" width="1" height="1" fill="#111827"/><rect x="11" y="3" width="1" height="1" fill="#111827"/><rect x="14" y="2" width="1" height="1" fill="#111827"/><rect x="16" y="3" width="1" height="1" fill="#111827"/><rect x="17" y="2" width="1" height="1" fill="#111827"/><rect x="11" y="6" width="1" height="1" fill="#111827"/><rect x="13" y="6" width="1" height="1" fill="#111827"/><rect x="15" y="7" width="1" height="1" fill="#111827"/><rect x="17" y="6" width="1" height="1" fill="#111827"/>
<rect x="10" y="9" width="1" height="1" fill="#111827"/><rect x="12" y="10" width="1" height="1" fill="#111827"/><rect x="15" y="10" width="1" height="1" fill="#111827"/><rect x="2" y="10" width="1" height="1" fill="#111827"/><rect x="6" y="11" width="1" height="1" fill="#111827"/><rect x="8" y="10" width="1" height="1" fill="#111827"/>
<rect x="10" y="13" width="1" height="1" fill="#111827"/><rect x="11" y="14" width="1" height="1" fill="#111827"/><rect x="13" y="12" width="1" height="1" fill="#111827"/><rect x="16" y="13" width="1" height="1" fill="#111827"/><rect x="18" y="14" width="1" height="1" fill="#111827"/><rect x="22" y="10" width="1" height="1" fill="#111827"/><rect x="25" y="11" width="1" height="1" fill="#111827"/><rect x="27" y="10" width="1" height="1" fill="#111827"/><rect x="24" y="14" width="1" height="1" fill="#111827"/><rect x="26" y="13" width="1" height="1" fill="#111827"/><rect x="25" y="16" width="1" height="1" fill="#111827"/>
<rect x="11" y="18" width="1" height="1" fill="#111827"/><rect x="14" y="19" width="1" height="1" fill="#111827"/><rect x="10" y="22" width="1" height="1" fill="#111827"/><rect x="12" y="23" width="1" height="1" fill="#111827"/><rect x="15" y="22" width="1" height="1" fill="#111827"/><rect x="14" y="25" width="1" height="1" fill="#111827"/><rect x="16" y="26" width="1" height="1" fill="#111827"/><rect x="24" y="22" width="1" height="1" fill="#111827"/><rect x="26" y="24" width="1" height="1" fill="#111827"/><rect x="25" y="26" width="1" height="1" fill="#111827"/>
</svg>"""


def contexte_rendu(diplome, formation, template, request=None, is_preview=False, date_generation=None):
    from datetime import datetime
    maintenant = date_generation or datetime.now()

    # Calcul dynamique des contrastes selon le fond choisi
    couleur_fond = getattr(template, 'couleur_fond', '#ffffff') or '#ffffff'
    couleur_principale = getattr(template, 'couleur_principale', '#1e3a5f') or '#1e3a5f'
    couleur_entete = getattr(template, 'couleur_entete', '#1a1a2e') or '#1a1a2e'
    couleur_secondaire = getattr(template, 'couleur_secondaire', '#c9a84c') or '#c9a84c'

    lum_fond = calculer_luminance(couleur_fond)
    is_fond_sombre = lum_fond < 0.42

    texte_principal_fond = '#F8FAFC' if is_fond_sombre else '#1E293B'
    texte_secondaire_fond = '#CBD5E1' if is_fond_sombre else '#64748B'

    # Titre & nom adaptés si le fond est sombre
    titre_couleur = '#FFFFFF' if is_fond_sombre and calculer_luminance(couleur_principale) < 0.3 else couleur_principale
    nom_couleur = '#FFFFFF' if is_fond_sombre and calculer_luminance(couleur_entete) < 0.3 else couleur_entete

    return {
        'diplome': diplome,
        'formation': formation,
        'template': template,
        'request': request,
        'is_preview': is_preview,
        'date_generation': maintenant,
        'organisme': nom_organisme(formation),
        'date_delivrance': date_delivrance_effective(formation, maintenant),
        'lignes_complementaires': lignes_complementaires(diplome, formation, template),
        'is_fond_sombre': is_fond_sombre,
        'texte_fond': texte_principal_fond,
        'texte_fond_mute': texte_secondaire_fond,
        'titre_couleur_auto': titre_couleur,
        'nom_couleur_auto': nom_couleur,
        'dummy_qr_svg': DUMMY_QR_SVG,
    }


def diplome_apercu():
    return SimpleNamespace(
        etudiant_prenom='Prénom',
        etudiant_nom='Nom',
        etudiant_email='prenom.nom@email.com',
        donnees={
            'Note': '16/20',
            'Mention': 'Bien',
            'Date de naissance': '12/03/1998',
        },
        numero_serie='CERT-APERCU',
        numero_certificat='VP-2026-00001',
        qr_code=None,
        uuid_certificat=None,
    )
