"""Lecture d'une image par un modele de vision local (Ollama).

Aucun repli cloud : en mode local, l'image ne part que vers ollama.hote. Le modele
est verifie AVANT la capture, car un modele sans vision ignore l'image et invente
une reponse, et un modele « cloud » d'Ollama l'enverrait hors de la maison.
"""
import logging

from core.config import reglage

LOG = logging.getLogger("jarvis.vision_locale")


class VisionIndisponible(RuntimeError):
    """Le message est une phrase complete, prononcee telle quelle."""


def _hote():
    return str(reglage("ollama.hote", "") or "http://localhost:11434").rstrip("/")


def modele():
    """ollama.modele_vision, sinon le modele de conversation."""
    return str(reglage("ollama.modele_vision", "") or "").strip() \
        or str(reglage("ollama.modele", "") or "qwen3.5:4b").strip()


def verifier():
    """Leve VisionIndisponible si le modele ne peut pas lire une image sur place."""
    import requests
    nom = modele()
    try:
        rep = requests.post(f"{_hote()}/api/show", json={"model": nom}, timeout=5)
    except requests.RequestException as e:
        raise VisionIndisponible(
            "Le modèle local n'est pas joignable. Vérifie qu'Ollama tourne.") from e
    if rep.status_code == 404:
        raise VisionIndisponible(
            f"Le modèle de vision {nom} n'est pas téléchargé dans Ollama.")
    try:
        rep.raise_for_status()
        infos = rep.json()
    except (requests.RequestException, ValueError) as e:
        raise VisionIndisponible("Ollama n'a pas pu décrire le modèle de vision.") from e
    if infos.get("remote_host") or infos.get("remote_model") or nom.lower().endswith("cloud"):
        raise VisionIndisponible(
            f"Le modèle {nom} tourne sur un serveur distant : je ne lui envoie pas ton "
            "écran en mode local.")
    if "vision" not in (infos.get("capabilities") or []):
        raise VisionIndisponible(
            f"Le modèle {nom} ne sait pas lire les images, ou Ollama est trop ancien. "
            "Choisis un modèle de vision dans ollama.modele_vision.")


def repondre(systeme, question, image_b64):
    """Reponse texte a une question sur une image, sans aucun outil."""
    import requests
    rep = requests.post(f"{_hote()}/api/chat", timeout=120, json={
        "model": modele(),
        "messages": [{"role": "system", "content": systeme},
                     {"role": "user", "content": question, "images": [image_b64]}],
        "stream": False,
        "think": False,
        "options": {"temperature": 0.2, "num_predict": 700},
    })
    rep.raise_for_status()
    return str((rep.json().get("message") or {}).get("content") or "").strip()
