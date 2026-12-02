"""
Service d'intégration officiel pour la passerelle de paiement Djomy (Guinée).
Supporte Orange Money Guinée, MTN MoMo (Areeba), PayCard et Cartes Bancaires.
Prend en charge le mode Sandbox (Test) et le mode Production.
"""

import hashlib
import hmac
import logging
import time
from decimal import Decimal
from urllib.parse import quote

import requests

logger = logging.getLogger(__name__)


class DjomyService:
    SANDBOX_BASE_URL = "https://sandbox-api.djomy.africa"
    PROD_BASE_URL = "https://api.djomy.africa"

    def __init__(self, client_id=None, client_secret=None, is_sandbox=True):
        self.client_id = (client_id or "").strip()
        self.client_secret = (client_secret or "").strip()
        self.is_sandbox = is_sandbox
        self.base_url = self.SANDBOX_BASE_URL if is_sandbox else self.PROD_BASE_URL
        self._cached_token = None
        self._token_expiry = 0

    @property
    def est_configure(self):
        """Retourne True si les identifiants réels de Djomy sont renseignés."""
        return bool(self.client_id and self.client_secret)

    def _generer_signature(self):
        """
        Calcule la signature HMAC-SHA256 requise par l'API Djomy.
        Signature = HMAC-SHA256(message=clientId, key=clientSecret).
        """
        if not self.est_configure:
            return ""
        sig = hmac.new(
            self.client_secret.encode('utf-8'),
            self.client_id.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        return sig

    def _headers_api(self, token=None):
        headers = {
            "Content-Type": "application/json",
            "X-API-KEY": f"{self.client_id}:{self._generer_signature()}",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    @staticmethod
    def _extraire_data(resp):
        body = resp.json()
        if not isinstance(body, dict):
            return {}, {}
        data = body.get("data")
        return body, data if isinstance(data, dict) else body

    def obtenir_jeton_authentification(self):
        """
        Récupère ou réutilise le jeton Bearer Token auprès de Djomy (/v1/auth).
        """
        if not self.est_configure:
            return None

        # Réutiliser le jeton si encore valide (avec 60s de marge)
        now = time.time()
        if self._cached_token and now < (self._token_expiry - 60):
            return self._cached_token

        url = f"{self.base_url}/v1/auth"

        try:
            resp = requests.post(url, json={}, headers=self._headers_api(), timeout=12)
            if resp.status_code in (200, 201):
                body, data = self._extraire_data(resp)
                token = data.get("token") or data.get("accessToken") or body.get("token") or body.get("accessToken")
                expires_in = data.get("expiresIn", body.get("expiresIn", 3600))
                if not token:
                    logger.error("[Djomy] Réponse d'authentification sans jeton.")
                    return None
                self._cached_token = token
                self._token_expiry = now + int(expires_in)
                return token
            else:
                logger.error("[Djomy] Échec authentification (HTTP %s).", resp.status_code)
                return None
        except Exception as e:
            logger.error("[Djomy] Exception lors de l'authentification: %s", e)
            return None

    def initier_paiement(self, montant_gnf, telephone, reference, operateur='orange_money', return_url='', webhook_url=''):
        """
        Initie un paiement réel via le portail hébergé Djomy.
        """
        montant_int = int(Decimal(str(montant_gnf)))

        if not self.est_configure:
            return {
                "succes": False,
                "mode": "erreur",
                "reference": reference,
                "message": "Les identifiants Djomy ne sont pas configurés.",
                "redirect_url": None,
            }

        # BUGFIX : en mode sandbox (développement local), autoriser les URLs http://
        # En production, seuls les HTTPS sont acceptés
        url_valide = return_url.startswith("https://") or (self.is_sandbox and return_url.startswith("http://"))
        if montant_int <= 0 or not url_valide:
            return {
                "succes": False,
                "mode": "erreur",
                "reference": reference,
                "message": "Le montant doit être positif et l'URL de retour doit être en HTTPS (ou HTTP en mode sandbox).",
                "redirect_url": None,
            }

        token = self.obtenir_jeton_authentification()
        if not token:
            return {
                "succes": False,
                "mode": "erreur",
                "reference": reference,
                "message": "Authentification Djomy impossible. Vérifiez les identifiants du bac à sable.",
                "redirect_url": None,
            }

        operateur_code = {
            "orange_money": "OM",
            "arreeba": "MOMO",
            "paycard": "PAYCARD",
        }.get(operateur)
        if not operateur_code:
            return {
                "succes": False,
                "mode": "erreur",
                "reference": reference,
                "message": "Moyen de paiement Djomy invalide.",
                "redirect_url": None,
            }

        payload = {
            "amount": montant_int,
            "countryCode": "GN",
            "payerNumber": telephone,
            "allowedPaymentMethods": [operateur_code],
            "description": f"Téléchargement CV CVPro - {reference[:8]}",
            "merchantPaymentReference": reference,
            "returnUrl": return_url,
            "metadata": {
                "source": "CVPro",
                "reference": reference
            }
        }

        try:
            resp = requests.post(
                f"{self.base_url}/v1/payments/gateway",
                json=payload,
                headers=self._headers_api(token),
                timeout=15,
            )
            if resp.status_code in (200, 201):
                body, data = self._extraire_data(resp)
                transaction_id = data.get("transactionId") or data.get("id")
                redirect_url = data.get("redirectUrl") or data.get("paymentUrl") or data.get("url")
                if body.get("success") is False or not transaction_id or not redirect_url:
                    logger.error("[Djomy] Réponse de création de paiement incomplète.")
                    return {
                        "succes": False,
                        "mode": "erreur",
                        "reference": reference,
                        "message": "Djomy n'a pas retourné une transaction et une URL de paiement valides.",
                        "redirect_url": None,
                    }
                return {
                    "succes": True,
                    "mode": "production" if not self.is_sandbox else "sandbox",
                    "reference": reference,
                    "transaction_id": transaction_id,
                    "redirect_url": redirect_url,
                    "raw_data": body,
                }
            else:
                logger.error("[Djomy] Échec création paiement (HTTP %s).", resp.status_code)
                return {
                    "succes": False,
                    "mode": "erreur",
                    "reference": reference,
                    "message": "Djomy a refusé la création du paiement. Vérifiez les données et le compte sandbox.",
                    "redirect_url": None,
                }
        except Exception as e:
            logger.error("[Djomy] Exception lors de l'appel API: %s", e)
            return {
                "succes": False,
                "mode": "erreur",
                "reference": reference,
                "message": "Impossible de joindre Djomy. Aucun paiement n'a été validé.",
                "redirect_url": None,
            }

    def confirmer_otp(self, transaction_id, otp_code):
        """
        Valide le code OTP saisi par le client auprès de Djomy.
        """
        if not self.est_configure:
            return {"succes": False, "statut": "echec", "message": "Les identifiants Djomy ne sont pas configurés."}

        token = self.obtenir_jeton_authentification()
        if not token:
            return {"succes": False, "statut": "echec", "message": "Authentification Djomy impossible."}

        url = f"{self.base_url}/v1/payments/{quote(str(transaction_id), safe='')}/confirmOTP"
        try:
            resp = requests.post(
                url,
                json={"oneTimePin": otp_code},
                headers=self._headers_api(token),  # BUGFIX : token Bearer requis pour confirmer l'OTP
                timeout=12,
            )
            if resp.status_code in (200, 201):
                body, _ = self._extraire_data(resp)
                if body.get("success") is not False:
                    return {"succes": True, "statut": "valide", "raw_data": body}
                return {"succes": False, "statut": "echec", "message": body.get("message", "Code de confirmation invalide.")}
            else:
                return {"succes": False, "statut": "echec", "message": "Le code est invalide ou la transaction a expiré."}
        except Exception as e:
            logger.error("[Djomy] Erreur confirmation OTP: %s", e)
            return {"succes": False, "statut": "echec", "message": "Impossible de joindre le serveur Djomy."}

    def verifier_paiement(self, transaction_id):
        """
        Interroge l'état actuel de la transaction auprès de Djomy.
        """
        if not self.est_configure:
            return {"succes": False, "statut": "inconnu"}

        token = self.obtenir_jeton_authentification()
        if not token:
            return {"succes": False, "statut": "inconnu"}

        url = f"{self.base_url}/v1/payments/{quote(str(transaction_id), safe='')}/status"
        try:
            resp = requests.get(url, headers=self._headers_api(token), timeout=10)
            if resp.status_code == 200:
                body, data = self._extraire_data(resp)
                statut_djomy = str(data.get("status", "")).upper()
                est_valide = statut_djomy == "SUCCESS"
                statut = "valide" if est_valide else "en_attente" if statut_djomy in ("CREATED", "PENDING") else "echec"
                return {"succes": est_valide, "statut": statut, "data": data, "raw_data": body}
            return {"succes": False, "statut": "erreur"}
        except Exception as e:
            logger.error("[Djomy] Erreur vérification paiement: %s", e)
            return {"succes": False, "statut": "erreur"}

    def verifier_signature_webhook(self, payload, signature):
        """Vérifie la signature HMAC du corps brut du webhook Djomy."""
        if not self.est_configure or not signature:
            return False
        signature = signature.removeprefix("v1:").strip()
        signature_attendue = hmac.new(
            self.client_secret.encode("utf-8"),
            payload,
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(signature_attendue, signature)
