"""
Service IA pour l'Assistant de Création de Certificats & Formations
===================================================================
Gère la validation intelligente des listes Excel, la proposition de formation,
la recommandation de modèles graphiques et la génération de variantes textuelles.

Respect strict de la confidentialité :
- Aucune adresse email ni coordonnée personnelle n'est transmise à l'IA externe.
- Seuls les en-têtes de colonnes, statistiques de volume et intitulés pédagogiques
  sont analysés.
"""

import json
import logging
import os
import re
import urllib.request
import urllib.error
from datetime import date, timedelta
from django.conf import settings

from certificats.champs import (
    COLONNES_EXCEL_OBLIGATOIRES,
    COLONNES_EXCEL_OPTIONNELLES,
    normaliser_entete,
    mapper_entetes_excel
)

logger = logging.getLogger(__name__)


def _appeler_gemini_json(system_prompt: str, user_prompt: str) -> dict:
    """
    Appelle Gemini pour obtenir une réponse strictement au format JSON.
    Retourne None si l'API n'est pas disponible ou échoue.
    """
    gemini_key = getattr(settings, 'GEMINI_API_KEY', '') or os.environ.get('GEMINI_API_KEY', '')
    if not gemini_key:
        return None

    for model in ["gemini-2.0-flash", "gemini-1.5-flash-latest", "gemini-1.5-flash", "gemini-1.5-pro"]:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gemini_key}"
            payload = {
                "contents": [
                    {
                        "role": "user",
                        "parts": [{"text": f"{system_prompt}\n\n{user_prompt}\n\nIMPORTANT: Réponds UNIQUEMENT avec un objet JSON valide, sans texte d'introduction ni balises markdown markdown si possible."}]
                    }
                ],
                "generationConfig": {
                    "temperature": 0.7,
                    "responseMimeType": "application/json"
                }
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode('utf-8'),
                headers={'Content-Type': 'application/json'}
            )
            with urllib.request.urlopen(req, timeout=8) as response:
                res_data = json.loads(response.read().decode('utf-8'))
                raw_text = res_data['candidates'][0]['content']['parts'][0]['text'].strip()
                if raw_text.startswith("```"):
                    raw_text = re.sub(r"^```(?:json)?\s*", "", raw_text)
                    raw_text = re.sub(r"\s*```$", "", raw_text)
                return json.loads(raw_text)
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403):
                logger.warning("Gemini API %d pour le modèle %s.", e.code, model)
                break
            elif e.code == 429:
                logger.info("Gemini API rate limit 429 sur %s, tentative suivante.", model)
                continue
            else:
                logger.warning("Gemini API HTTPError %d sur %s.", e.code, model)
                continue
        except Exception as e:
            logger.warning("Erreur appel Gemini JSON (%s) : %s", model, e)
            continue
    return None


# ==============================================================================
# 1. VÉRIFICATION ET CONTRÔLE DE LA LISTE EXCEL (ÉTAPE 2)
# ==============================================================================

EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$')

def analyser_et_controler_excel(headers: list, rows: list) -> dict:
    """
    Contrôle local exhaustif de la liste d'étudiants + suggestions de corrections.
    Aucune donnée personnelle n'est envoyée à l'extérieur.
    
    Retourne :
    {
        'valide': bool (True si aucune erreur bloquante),
        'total_lignes': int,
        'nb_erreurs': int,
        'nb_avertissements': int,
        'mapping_colonnes': dict,
        'colonnes_manquantes': list,
        'colonnes_optionnelles_trouvees': list,
        'anomalies': list[dict] # {id, ligne, champ, type, motif, valeur_originale, valeur_suggeree, bloquant}
    }
    """
    mapping = mapper_entetes_excel(headers)
    anomalies = []
    colonnes_manquantes = []

    for col in COLONNES_EXCEL_OBLIGATOIRES:
        if mapping.get(col['cle']) is None:
            colonnes_manquantes.append(col['entete'])
            anomalies.append({
                'id': f"manquante_{col['cle']}",
                'ligne': 1,
                'champ': col['entete'],
                'type': 'erreur',
                'motif': f"La colonne obligatoire « {col['entete']} » est absente du fichier.",
                'valeur_originale': '',
                'valeur_suggeree': col['entete'],
                'bloquant': True
            })

    colonnes_optionnelles_trouvees = []
    for col in COLONNES_EXCEL_OPTIONNELLES:
        if mapping.get(col['cle']) is not None:
            colonnes_optionnelles_trouvees.append({
                'cle': col['cle'],
                'entete': col['entete'],
                'flag': col['flag'],
                'colonne_idx': mapping.get(col['cle'])
            })

    emails_vus = {}
    total_lignes = len(rows)

    idx_prenom = mapping.get('prenom')
    idx_nom = mapping.get('nom')
    idx_email = mapping.get('email')

    for num_ligne, row in enumerate(rows, start=2):
        if not any(str(c).strip() for c in row if c is not None):
            continue

        p_raw = str(row[idx_prenom]).strip() if (idx_prenom is not None and idx_prenom < len(row) and row[idx_prenom] is not None) else ''
        n_raw = str(row[idx_nom]).strip() if (idx_nom is not None and idx_nom < len(row) and row[idx_nom] is not None) else ''
        e_raw = str(row[idx_email]).strip() if (idx_email is not None and idx_email < len(row) and row[idx_email] is not None) else ''

        # 1. Prénom manquant ou casse
        if not p_raw:
            anomalies.append({
                'id': f"err_{num_ligne}_prenom_vide",
                'ligne': num_ligne,
                'champ': 'Prénom',
                'type': 'erreur',
                'motif': 'Prénom manquant pour cet étudiant.',
                'valeur_originale': '',
                'valeur_suggeree': '',
                'bloquant': True
            })
        else:
            p_sugg = p_raw.title()
            if p_raw != p_sugg and (p_raw.isupper() or p_raw.islower()):
                anomalies.append({
                    'id': f"warn_{num_ligne}_prenom_casse",
                    'ligne': num_ligne,
                    'champ': 'Prénom',
                    'type': 'avertissement',
                    'motif': 'Harmonisation de la casse recommandée.',
                    'valeur_originale': p_raw,
                    'valeur_suggeree': p_sugg,
                    'bloquant': False
                })

        # 2. Nom manquant ou casse
        if not n_raw:
            anomalies.append({
                'id': f"err_{num_ligne}_nom_vide",
                'ligne': num_ligne,
                'champ': 'Nom',
                'type': 'erreur',
                'motif': 'Nom de famille manquant.',
                'valeur_originale': '',
                'valeur_suggeree': '',
                'bloquant': True
            })
        else:
            n_sugg = n_raw.upper()
            if n_raw != n_sugg and n_raw.islower():
                anomalies.append({
                    'id': f"warn_{num_ligne}_nom_casse",
                    'ligne': num_ligne,
                    'champ': 'Nom',
                    'type': 'avertissement',
                    'motif': 'Passage du nom en majuscules pour les certificats.',
                    'valeur_originale': n_raw,
                    'valeur_suggeree': n_sugg,
                    'bloquant': False
                })

        # 3. Email
        if not e_raw:
            anomalies.append({
                'id': f"err_{num_ligne}_email_vide",
                'ligne': num_ligne,
                'champ': 'Email',
                'type': 'erreur',
                'motif': 'Adresse email manquante.',
                'valeur_originale': '',
                'valeur_suggeree': '',
                'bloquant': True
            })
        else:
            e_lower = e_raw.lower()
            if not EMAIL_REGEX.match(e_lower):
                anomalies.append({
                    'id': f"err_{num_ligne}_email_invalide",
                    'ligne': num_ligne,
                    'champ': 'Email',
                    'type': 'erreur',
                    'motif': "Format d'adresse email invalide.",
                    'valeur_originale': e_raw,
                    'valeur_suggeree': e_lower.replace(' ', ''),
                    'bloquant': True
                })
            elif e_lower in emails_vus:
                anomalies.append({
                    'id': f"err_{num_ligne}_email_doublon",
                    'ligne': num_ligne,
                    'champ': 'Email',
                    'type': 'erreur',
                    'motif': f"Email en doublon avec la ligne {emails_vus[e_lower]}.",
                    'valeur_originale': e_raw,
                    'valeur_suggeree': '',
                    'bloquant': True
                })
            else:
                emails_vus[e_lower] = num_ligne

    nb_erreurs = sum(1 for a in anomalies if a['type'] == 'erreur')
    nb_avertissements = sum(1 for a in anomalies if a['type'] == 'avertissement')

    return {
        'valide': (nb_erreurs == 0),
        'total_lignes': total_lignes,
        'nb_erreurs': nb_erreurs,
        'nb_avertissements': nb_avertissements,
        'mapping_colonnes': mapping,
        'colonnes_manquantes': colonnes_manquantes,
        'colonnes_optionnelles_trouvees': colonnes_optionnelles_trouvees,
        'anomalies': anomalies
    }


# ==============================================================================
# 2. PROPOSITION DE LA FORMATION (ÉTAPE 3)
# ==============================================================================

def proposer_formation_ia(headers: list, description_phrase: str, formateur_nom: str, nb_etudiants: int) -> dict:
    """
    Génère une proposition structurée et réaliste pour les métadonnées de la formation :
    intitulé, durée estimée, dates préconisées, description pédagogique.
    """
    system_prompt = (
        "Tu es un ingénieur pédagogique et concepteur de programmes de certification professionnelle. "
        "À partir de la brève description fournie par le formateur et des en-têtes d'un fichier Excel d'étudiants, "
        "propose les informations de la formation au format JSON strict."
    )
    user_prompt = (
        f"Description donnée par le formateur : « {description_phrase or 'Formation professionnelle certifiante'} »\n"
        f"Nombre de participants : {nb_etudiants}\n"
        f"En-têtes détectés : {', '.join(headers)}\n\n"
        "Génère un objet JSON avec exactement ces clés :\n"
        "- nom : un intitulé clair, percutant et professionnel\n"
        "- description : résumé pédagogique de 2 à 3 phrases\n"
        "- duree : durée estimée adaptée (ex: '3 mois (350 heures)', '40 heures')\n"
        "- date_debut : date estimée YYYY-MM-DD\n"
        "- date_fin : date estimée YYYY-MM-DD (après date_debut)"
    )

    ai_result = _appeler_gemini_json(system_prompt, user_prompt)
    if ai_result and isinstance(ai_result, dict) and ai_result.get('nom'):
        return {
            'nom': ai_result.get('nom', '').strip(),
            'description': ai_result.get('description', '').strip(),
            'duree': ai_result.get('duree', '35 heures').strip(),
            'date_debut': ai_result.get('date_debut', date.today().strftime('%Y-%m-%d')),
            'date_fin': ai_result.get('date_fin', (date.today() + timedelta(days=60)).strftime('%Y-%m-%d')),
            'source_ia': True
        }

    # Fallback local intelligent
    phrase = (description_phrase or '').strip()
    nom_propose = "Formation Professionnelle Certifiante"
    duree_proposee = "35 heures"
    
    if phrase:
        mots = phrase.split()
        if len(mots) <= 6:
            nom_propose = phrase.title()
        else:
            nom_propose = ' '.join(mots[:6]).title()
    
    if any(k in phrase.lower() for k in ['web', 'dev', 'code', 'python', 'javascript']):
        if not phrase:
            nom_propose = "Développement Web & Applications Modernes"
        duree_proposee = "120 heures (3 mois)"
    elif any(k in phrase.lower() for k in ['data', 'ia', 'intelligence', 'analytics']):
        nom_propose = "Data Science & Analyse Décisionnelle"
        duree_proposee = "70 heures"
    elif any(k in phrase.lower() for k in ['manage', 'lead', 'projet', 'agile']):
        nom_propose = "Management de Projet & Leadership Agile"
        duree_proposee = "40 heures"

    desc_proposee = (
        f"Parcours intensif et certifiant dispensé par {formateur_nom or 'ValoraPro'}, "
        f"attestant de l'acquisition des compétences clés et de la réussite aux évaluations pratiques."
    )

    today = date.today()
    debut = today - timedelta(days=30)
    fin = today

    return {
        'nom': nom_propose,
        'description': desc_proposee,
        'duree': duree_proposee,
        'date_debut': debut.strftime('%Y-%m-%d'),
        'date_fin': fin.strftime('%Y-%m-%d'),
        'source_ia': False
    }


# ==============================================================================
# 3. RECOMMANDATION DES MODÈLES GRAPHIQUES (ÉTAPE 4)
# ==============================================================================

MODELES_DISPONIBLES = [
    {
        'nom_modele_html': 'moderne',
        'titre': 'Moderne & Dynamique',
        'description_generique': 'Design épuré avec lignes contemporaines, idéal pour le digital et les nouvelles technologies.',
        'palette_defaut': {'primaire': '#2563EB', 'secondaire': '#1E293B', 'accent': '#38BDF8'},
        'police_defaut': 'Inter'
    },
    {
        'nom_modele_html': 'classique',
        'titre': 'Classique Académique',
        'description_generique': 'Bordure solennelle, typographie élégante, parfait pour les certifications académiques et officielles.',
        'palette_defaut': {'primaire': '#1E3A8A', 'secondaire': '#B45309', 'accent': '#D97706'},
        'police_defaut': 'Playfair Display'
    },
    {
        'nom_modele_html': 'prestige',
        'titre': 'Prestige & Or',
        'description_generique': 'Cadre doré haut de gamme avec ornements nobles, pour diplômes honorifiques et formations d’élite.',
        'palette_defaut': {'primaire': '#0F172A', 'secondaire': '#D97706', 'accent': '#F59E0B'},
        'police_defaut': 'Cinzel'
    },
    {
        'nom_modele_html': 'elegant',
        'titre': 'Élégant Minimaliste',
        'description_generique': 'Sobriété luxueuse, équilibre parfait du blanc et des contrastes délicats.',
        'palette_defaut': {'primaire': '#334155', 'secondaire': '#0D9488', 'accent': '#14B8A6'},
        'police_defaut': 'Montserrat'
    }
]

def recommander_modeles_ia(formation_nom: str, description: str) -> list:
    """
    Retourne les 3 modèles les plus pertinents avec justification personnalisée
    en fonction du thème de la formation.
    """
    contexte = f"{formation_nom} {description}".lower()
    
    if any(k in contexte for k in ['web', 'tech', 'informatique', 'dev', 'data', 'cloud', 'digital', 'ia']):
        ordre = ['moderne', 'elegant', 'prestige']
        justifs = {
            'moderne': "Parfaitement adapté aux compétences numériques et technologiques. Lignes épurées et typographie moderne.",
            'elegant': "Excellente lisibilité pour les profils techniques souhaitant un rendu minimaliste et percutant.",
            'prestige': "Pour donner une dimension d'expertise reconnue et certifiée par les pairs."
        }
    elif any(k in contexte for k in ['droit', 'finance', 'academie', 'universite', 'juridique', 'officiel']):
        ordre = ['classique', 'prestige', 'elegant']
        justifs = {
            'classique': "Respecte les codes académiques traditionnels des institutions prestigieuses.",
            'prestige': "Renforce la solennité et la haute valeur officielle du certificat.",
            'elegant': "Alternative sobre et respectueuse pour les professions réglementées."
        }
    elif any(k in contexte for k in ['luxe', 'master', 'direction', 'executive', 'mba', 'leadership']):
        ordre = ['prestige', 'elegant', 'classique']
        justifs = {
            'prestige': "Finition or noble conférant un standing exceptionnel de niveau Executive.",
            'elegant': "Élégance subtile très appréciée des cadres et dirigeants.",
            'classique': "Intemporel et rigoureux pour certifier les compétences de gouvernance."
        }
    else:
        ordre = ['moderne', 'classique', 'prestige']
        justifs = {
            'moderne': "Design contemporain polyvalent et attrayant pour tout profil d'apprenant.",
            'classique': "Valeur sûre reconnue par tous les employeurs et recruteurs.",
            'prestige': "Met en valeur l'investissement personnel et l'accomplissement des participants."
        }

    dict_modeles = {m['nom_modele_html']: dict(m) for m in MODELES_DISPONIBLES}
    resultats = []
    
    for nom in ordre:
        if nom in dict_modeles:
            item = dict_modeles[nom]
            item['justification'] = justifs.get(nom, item['description_generique'])
            item['est_recommande'] = (nom == ordre[0])
            resultats.append(item)

    return resultats


# ==============================================================================
# 4. RÉDACTION DU CONTENU & VARIANTES (ÉTAPE 5)
# ==============================================================================

def generer_variantes_contenu_ia(formation_nom: str, description: str) -> list:
    """
    Génère 3 variantes rédactionnelles distinctes pour les textes du certificat :
    - Variante 1 : Institutionnelle & Solennelle
    - Variante 2 : Moderne & Inspirante
    - Variante 3 : Valorisation des Compétences & Excellence
    """
    system_prompt = (
        "Tu es un maître de cérémonie et rédacteur officiel de certifications académiques et professionnelles. "
        "Rédige 3 variantes textuelles complètes en français pour le certificat d'une formation."
    )
    user_prompt = (
        f"Intitulé de la formation : « {formation_nom} »\n"
        f"Description : « {description} »\n\n"
        "Produis un JSON contenant une liste de 3 objets sous la clé 'variantes' :\n"
        "[\n"
        "  {\n"
        "    'id': 1,\n"
        "    'style': 'Institutionnel & Solennel',\n"
        "    'titre_principal': 'CERTIFICAT DE RÉUSSITE',\n"
        "    'texte_intro': 'Le présent certificat atteste avec honneur que',\n"
        "    'texte_felicitations': 'a validé avec succès l ensemble des épreuves théoriques et pratiques du programme.'\n"
        "  },\n"
        "  ...\n"
        "]"
    )

    ai_result = _appeler_gemini_json(system_prompt, user_prompt)
    if ai_result and isinstance(ai_result, dict) and ai_result.get('variantes') and len(ai_result['variantes']) == 3:
        return ai_result['variantes']

    # Fallback local de haute qualité
    return [
        {
            'id': 1,
            'style': 'Institutionnel & Solennel',
            'badge': 'Classique',
            'titre_principal': 'CERTIFICAT D’ACCOMPLISSEMENT',
            'texte_intro': 'Il est certifié par la présente que',
            'texte_felicitations': f'a suivi avec assiduité et validé l’ensemble des modules de la formation « {formation_nom} » avec succès.'
        },
        {
            'id': 2,
            'style': 'Moderne & Inspirant',
            'badge': 'Dynamique',
            'titre_principal': 'CERTIFICAT D’EXCELLENCE PROFESSIONNELLE',
            'texte_intro': 'Ce certificat est décerné avec fierté à',
            'texte_felicitations': f'pour avoir démontré un engagement exemplaire et une maîtrise remarquable des compétences en « {formation_nom} ».'
        },
        {
            'id': 3,
            'style': 'Compétences & Réussite',
            'badge': 'Expertise',
            'titre_principal': 'CERTIFICATION DE COMPÉTENCES',
            'texte_intro': 'Attestation officielle conférée à',
            'texte_felicitations': f'attestant de l’aptitude opérationnelle et de la réussite complète aux exigences du parcours « {formation_nom} ».'
        }
    ]
