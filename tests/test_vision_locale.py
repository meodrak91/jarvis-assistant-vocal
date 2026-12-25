"""Lecture de l'ecran par un modele local : aucun reseau, aucune vraie capture."""
import unittest
from unittest.mock import MagicMock, patch

import requests

from core import config, vision_locale
from tools import ecran

CAPTURE = {"image": {"media_type": "image/jpeg", "data": "YWJj"}, "apercu": "Capture"}


def _http(corps, statut=200):
    rep = MagicMock(status_code=statut)
    rep.json.return_value = corps
    if statut >= 400:
        rep.raise_for_status.side_effect = requests.HTTPError(str(statut))
    return rep


class VisionLocaleTest(unittest.TestCase):
    def _lire(self, show, chat=None, ollama=None, capture=CAPTURE, mode="local"):
        """Lance analyser_ecran ; renvoie (texte, appels HTTP, capture, cloud)."""
        appels = []

        def post(url, json=None, timeout=None):
            appels.append((url, json))
            rep = show if url.endswith("/api/show") else chat
            if isinstance(rep, Exception):
                raise rep
            return rep
        conf = {"ollama": {"modele": "qwen3.5:4b", **(ollama or {})}}
        with patch.object(config, "_CONFIG", conf), \
                patch("core.routage.mode_actuel", return_value=mode), \
                patch("requests.post", post), \
                patch.object(ecran, "capture_screen", return_value=capture) as prise, \
                patch("core.cloud.disponible", return_value=True), \
                patch("core.cloud.repondre_vision", return_value="cloud") as cloud:
            texte = ecran.analyser_ecran("C'est quoi cette erreur ?")
        return texte, appels, prise, cloud

    def test_lecture_par_ollama_sans_cloud(self):
        texte, appels, prise, cloud = self._lire(
            _http({"capabilities": ["completion", "vision"]}),
            _http({"message": {"content": " Il manque un fichier. "}}),
            {"hote": "http://homelab:11434/", "modele_vision": "vision:27b"})
        self.assertEqual(texte, "Il manque un fichier.")
        cloud.assert_not_called()
        prise.assert_called_once_with(cible="fenetre_active")
        self.assertEqual([u for u, _ in appels], ["http://homelab:11434/api/show",
                                                  "http://homelab:11434/api/chat"])
        corps = appels[1][1]
        self.assertEqual(corps["model"], "vision:27b")
        self.assertEqual(corps["messages"][-1]["images"], ["YWJj"])
        self.assertEqual(corps["messages"][-1]["content"], "C'est quoi cette erreur ?")
        self.assertNotIn("tools", corps)

    def test_modele_de_conversation_par_defaut(self):
        for valeur in ({}, {"modele_vision": ""}, {"modele_vision": None}):
            with self.subTest(valeur=valeur), \
                    patch.object(config, "_CONFIG", {"ollama": {"modele": "a:1", **valeur}}):
                self.assertEqual(vision_locale.modele(), "a:1")

    def test_modele_inadapte_ne_capture_rien(self):
        vision = {"capabilities": ["vision"]}
        cas = (
            ("sans vision", _http({"capabilities": ["completion"]}), {}, "ne sait pas lire"),
            ("ollama ancien", _http({}), {}, "trop ancien"),
            ("absent", _http({}, 404), {}, "pas téléchargé"),
            ("erreur", _http({}, 500), {}, "n'a pas pu"),
            ("injoignable", requests.ConnectionError("x"), {}, "pas joignable"),
            ("distant", _http({**vision, "remote_host": "https://ollama.com"}), {}, "distant"),
            ("nom cloud", _http(vision), {"modele_vision": "gros:120b-cloud"}, "distant"),
        )
        for nom, show, ollama, attendu in cas:
            with self.subTest(nom=nom):
                texte, appels, prise, cloud = self._lire(show, ollama=ollama)
                self.assertIn(attendu, texte)
                prise.assert_not_called()
                cloud.assert_not_called()
                self.assertEqual(len(appels), 1)

    def test_echec_d_analyse_sans_repli_cloud(self):
        for chat, attendu in ((requests.Timeout("lent"), "pas à analyser"),
                              (_http({}, 500), "pas à analyser"),
                              (_http({"message": {"content": ""}}), "rien su dire")):
            with self.subTest(attendu=attendu):
                texte, _, _, cloud = self._lire(_http({"capabilities": ["vision"]}), chat)
                self.assertIn(attendu, texte)
                cloud.assert_not_called()

    def test_capture_impossible(self):
        texte, appels, _, _ = self._lire(_http({"capabilities": ["vision"]}),
                                         capture="Impossible de capturer l'écran.")
        self.assertIn("Impossible de capturer", texte)
        self.assertEqual(len(appels), 1)

    def test_mode_hybride_inchange(self):
        texte, appels, _, cloud = self._lire(None, mode="hybride")
        self.assertEqual(texte, "cloud")
        self.assertEqual(appels, [])
        cloud.assert_called_once()


if __name__ == "__main__":
    unittest.main()
