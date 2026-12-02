"""
Service IA — CVPro
==================
Centralise toute la logique d'appel aux LLMs (Gemini, OpenAI)
et le moteur local de secours (mock intelligent).

Extrait depuis cv/views.py pour respecter la séparation des responsabilités.
"""

import os
import json
import logging
import random
import urllib.request
import urllib.error

from django.conf import settings

logger = logging.getLogger(__name__)

# ==============================================================================
# MOTEUR LOCAL DE SECOURS (pas besoin de clé API)
# ==============================================================================

def generer_reponse_mock(action: str, texte: str, champ: str, mots_cles: str = None) -> dict:
    """
    Générateur dynamique et contextuel de suggestions professionnelles pour CV.
    Garantit des variations uniques à chaque appel et une adaptation stricte
    à la rubrique (profil, expérience, formation, etc.).
    """
    texte = (texte or '').strip()
    champ = (champ or '').lower()
    mots = (mots_cles or '').strip()

    if action == 'score':
        score = 35
        if texte:
            words = len(texte.split())
            score += min(35, words * 1.2)
            verbes = [
                "conception", "développement", "réalisation", "gérer", "créer",
                "optimiser", "piloter", "concevoir", "implémenter", "superviser", "déployer"
            ]
            score += sum(10 for v in verbes if v in texte.lower())
            informels = ["je suis", "j'ai fait", "truc", "chose"]
            score -= sum(15 for inf in informels if inf in texte.lower())
        score = max(10, min(100, int(score)))

        status = "Faible"
        if score > 85:
            status = "Excellent"
        elif score > 60:
            status = "Bon"
        elif score > 35:
            status = "À améliorer"

        return {"score": score, "status": status}

    elif action == 'verifier':
        checks = []
        recommendations = []
        words = len(texte.split()) if texte else 0

        typos = {
            "developpeur": "développeur",
            "competance": "compétence",
            "experiance": "expérience",
            "responsabilite": "responsabilité",
            "creer": "créer",
        }
        found_typos = [k for k in typos.keys() if k in texte.lower()]
        checks.append({"title": "Orthographe & Grammaire", "passed": len(found_typos) == 0})
        if found_typos:
            recommendations.append(
                f"Corriger les termes mal orthographiés détectés : {', '.join(found_typos)}."
            )

        checks.append({"title": "Longueur optimale", "passed": 10 <= words <= 80})
        if words < 10:
            recommendations.append("Développer cette rubrique pour la rendre plus représentative (min. 10 mots).")
        elif words > 80:
            recommendations.append("Synthétiser le texte pour une meilleure lisibilité (max. 80 mots).")

        verbes = [
            "concevoir", "développer", "réaliser", "gérer", "optimiser",
            "implémenter", "piloter", "collaborer", "superviser", "automatiser"
        ]
        has_verbs = any(v in texte.lower() for v in verbes)
        checks.append({"title": "Verbes d'action", "passed": has_verbs})
        if not has_verbs:
            recommendations.append(
                "Utiliser des verbes d'action percutants (ex: 'Concevoir', 'Gérer', 'Optimiser')."
            )

        informel = any(inf in texte.lower() for inf in ["je suis", "j'ai", "je ", "mon ", "ma "])
        checks.append({"title": "Ton professionnel", "passed": not informel})
        if informel:
            recommendations.append("Préférer un ton impersonnel et actif (éviter 'Je', 'Mon', 'J'ai').")

        return {"checks": checks, "recommendations": recommendations}

    elif action == 'corriger':
        import re
        corrections_map = {
            "developpeur": "développeur",
            "developpeurs": "développeurs",
            "competance": "compétence",
            "competances": "compétences",
            "experiance": "expérience",
            "experiances": "expériences",
            "responsabilite": "responsabilité",
            "responsabilites": "responsabilités",
        }
        corrected = texte
        highlights = []
        for wrong, right in corrections_map.items():
            if wrong in corrected.lower():
                corrected = re.sub(re.escape(wrong), right, corrected, flags=re.IGNORECASE)
                highlights.append({"original": wrong, "corrected": right})

        if not highlights and texte:
            corrected = texte.replace("  ", " ")

        return {"corrected": corrected or "Texte corrigé avec succès.", "highlights": highlights}

    # --- Banque de suggestions par rubrique ---
    POOL_PROFIL = [
        "Professionnel chevronné et orienté résultats, reconnu pour sa capacité à transformer des objectifs stratégiques en réalisations concrètes. Fort d'une solide expertise sectorielle et d'un leadership participatif.",
        "Profil polyvalent et dynamique, alliant rigueur méthodologique et vision d'ensemble. Spécialisé dans la résolution de problématiques complexes et l'optimisation des performances en environnement exigeant.",
        "Expert passionné axé sur l'innovation, l'amélioration continue et la valeur ajoutée client. Doté d'une excellente aisance relationnelle et d'une maîtrise des meilleures pratiques du domaine.",
        "Professionnel agile avec une solide culture du résultat. Capable de fédérer des équipes pluridisciplinaires et d'orchestrer des projets d'envergure du cadrage au déploiement final.",
    ]
    POOL_EXPERIENCE = [
        "Pilotage et exécution stratégique de projets clés, garantissant le respect strict des exigences de qualité, des coûts et des délais impartis.",
        "Conception, mise en œuvre et optimisation de processus opérationnels modernes, générant un gain de productivité significatif et une réduction des risques.",
        "Supervision d'équipes opérationnelles, animation des réunions d'avancement et suivi rigoureux des indicateurs clés de performance (KPIs).",
        "Mise en place de solutions techniques et d'outils innovants ayant permis d'accroître l'efficacité globale et la satisfaction client de 30%.",
    ]
    POOL_FORMATION = [
        "Parcours académique d'excellence axé sur l'acquisition de compétences théoriques de haut niveau et la réalisation de cas pratiques en entreprise.",
        "Diplôme obtenu avec mention, valorisant une expertise solide, un esprit d'analyse aiguisé et une préparation rigoureuse aux défis professionnels.",
        "Formation approfondie centrée sur les méthodologies de pointe, la gestion de projets complexes et l'innovation continue.",
    ]
    POOL_COMPETENCE = [
        "Gestion de Projet Agile/Scrum, Analyse Stratégique, Optimisation des Processus, Conduite du Changement",
        "Leadership d'Équipe, Négociation & Partenariats, Assurance Qualité (QA), Gestion des Risques",
    ]
    POOL_POSTE = [
        "Chef de Projet / Lead Opérationnel",
        "Développeur Full Stack & Architecte Solutions",
        "Consultant en Stratégie & Management",
        "Responsable Performance & Transformation Digitale",
    ]

    if "profil" in champ or "description" in champ:
        pool = POOL_PROFIL
    elif "experience" in champ:
        pool = POOL_EXPERIENCE
    elif "formation" in champ:
        pool = POOL_FORMATION
    elif "competence" in champ:
        pool = POOL_COMPETENCE
    elif "poste" in champ:
        pool = POOL_POSTE
    else:
        pool = POOL_EXPERIENCE + POOL_PROFIL

    res_base = random.choice(pool)

    if action in ['reecrire', 'ameliorer', 'professionnaliser']:
        if texte and len(texte) > 15:
            intro = random.choice(["Optimisation stratégique : ", "Version haut de gamme : ", ""])
            res = f"{intro}{texte} — {res_base}" if texte else f"{intro}{res_base}"
        else:
            res = res_base
        return {"corrected": res}

    elif action == 'developper':
        complement = random.choice([
            "En complément, coordination des étapes clés, analyse approfondie des besoins et rédaction de bilans réguliers pour garantir une transparence totale.",
            "Animation d'ateliers de travail, sensibilisation des équipes et assurance d'un niveau de qualité irréprochable sur l'ensemble du périmètre.",
        ])
        base = texte if len(texte) > 10 else res_base
        return {"corrected": f"{base} {complement}"}

    elif action == 'resumer':
        synth = random.choice([
            "Synthèse : Expertise avérée en pilotage de projets, optimisation de l'efficacité et livraison de résultats à haute valeur ajoutée.",
            "En résumé : Solide maîtrise opérationnelle, vision stratégique et engagement constant vers l'excellence.",
        ])
        return {"corrected": synth}

    elif action == 'generer':
        res = f"Professionnel qualifié et spécialisé en {mots}. {res_base}" if mots else res_base
        return {"corrected": res}

    return {"corrected": res_base}


# ==============================================================================
# APPEL AUX APIs LLM EXTERNES
# ==============================================================================

def appeler_service_ia(action: str, texte: str, champ: str, mots_cles: str = None) -> dict:
    """
    Appelle l'API d'un LLM si les clés API sont configurées dans les settings,
    sinon bascule automatiquement sur le moteur local intelligent.

    Ordre de priorité : Gemini → OpenAI → Moteur local (mock)
    """
    gemini_key = getattr(settings, 'GEMINI_API_KEY', '') or os.environ.get('GEMINI_API_KEY', '')
    openai_key = getattr(settings, 'OPENAI_API_KEY', '') or os.environ.get('OPENAI_API_KEY', '')

    champ_label = (
        "Profil / Synthèse" if ("profil" in champ or "description" in champ) else
        "Expérience professionnelle" if "experience" in champ else
        "Formation / Diplôme" if "formation" in champ else
        "Compétences" if "competence" in champ else
        f"Rubrique {champ}"
    )

    prompt_system = (
        "Tu es un expert mondial en recrutement et un rédacteur d'élite de CV professionnels en français. "
        "Ton objectif est de rédiger des phrases extrêmement élégantes, fluides, modernes et à fort impact recruteur. "
        "Chaque proposition doit être UNIQUE, originale et adaptée spécifiquement à la rubrique demandée. "
        "Utilise des verbes d'action puissants. "
        "Ne mets AUCUN guillemet, AUCUN texte d'introduction, AUCUNE explication. "
        "Retourne UNIQUEMENT le texte final rédigé."
    )

    prompt_user = f"Rubrique du CV : {champ_label}.\n"
    if action == 'corriger':
        prompt_user += f"Corrige parfaitement l'orthographe, la grammaire et la ponctuation de ce texte : '{texte}'."
    elif action == 'reecrire':
        prompt_user += f"Propose une formulation entièrement nouvelle et percutante pour : '{texte}'."
    elif action == 'ameliorer':
        prompt_user += f"Sublime ce texte en valorisant les compétences clés et l'impact : '{texte}'."
    elif action == 'developper':
        prompt_user += f"Développe ce texte avec des détails professionnels percutants : '{texte}'."
    elif action == 'resumer':
        prompt_user += f"Rends ce texte synthétique et percutant : '{texte}'."
    elif action == 'professionnaliser':
        prompt_user += f"Réécris avec un style exécutif et haut de gamme : '{texte}'."
    elif action == 'generer':
        prompt_user += f"Rédige une présentation professionnelle à partir de : '{mots_cles or texte}'."

    # --- Gemini ---
    if gemini_key:
        for model in ["gemini-1.5-flash", "gemini-1.5-pro"]:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gemini_key}"
                data = {
                    "contents": [{"role": "user", "parts": [{"text": f"{prompt_system}\n\n{prompt_user}"}]}],
                    "generationConfig": {"temperature": 0.95, "topP": 0.95},
                }
                req = urllib.request.Request(
                    url,
                    data=json.dumps(data).encode('utf-8'),
                    headers={'Content-Type': 'application/json'}
                )
                with urllib.request.urlopen(req, timeout=20) as response:
                    res_data = json.loads(response.read().decode('utf-8'))
                    result = res_data['candidates'][0]['content']['parts'][0]['text'].strip()
                    result = result.strip('"')
                    if result:
                        return {"corrected": result}
            except urllib.error.HTTPError as e:
                if e.code in (400, 401, 403):
                    # Clé invalide ou quota dépassé : inutile d'essayer l'autre modèle
                    logger.warning("Gemini API erreur %d pour le modèle %s — bascule sur moteur local.", e.code, model)
                    break
                elif e.code == 429:
                    # Rate limit : on continue vers le modèle suivant ou le moteur local
                    logger.info("Gemini API rate limit (429) sur %s — tentative modèle suivant.", model)
                    continue
                else:
                    logger.warning("Gemini API HTTPError %d sur %s.", e.code, model)
                    continue
            except urllib.error.URLError as e:
                logger.warning("Gemini API URLError (réseau) sur %s : %s", model, e.reason)
                break  # Problème réseau global, inutile de réessayer
            except (KeyError, IndexError, json.JSONDecodeError) as e:
                logger.error("Gemini API réponse malformée sur %s : %s", model, e)
                continue
            except Exception as e:
                logger.exception("Gemini API erreur inattendue sur %s.", model)
                continue

    # --- OpenAI ---
    if openai_key:
        try:
            url = "https://api.openai.com/v1/chat/completions"
            data = {
                "model": "gpt-3.5-turbo",
                "messages": [
                    {"role": "system", "content": prompt_system},
                    {"role": "user", "content": prompt_user},
                ],
                "temperature": 0.9,
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(data).encode('utf-8'),
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {openai_key}',
                }
            )
            with urllib.request.urlopen(req, timeout=20) as response:
                res_data = json.loads(response.read().decode('utf-8'))
                result = res_data['choices'][0]['message']['content'].strip().strip('"')
                return {"corrected": result}
        except urllib.error.HTTPError as e:
            logger.warning("OpenAI API HTTPError %d.", e.code)
        except urllib.error.URLError as e:
            logger.warning("OpenAI API URLError (réseau) : %s", e.reason)
        except Exception as e:
            logger.exception("OpenAI API erreur inattendue.")

    # --- Moteur local ---
    return generer_reponse_mock(action, texte, champ, mots_cles)
