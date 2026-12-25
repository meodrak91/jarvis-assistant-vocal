"""Installateur Windows en un clic : ne telecharge que ce qui est prevu, garde config.yaml."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTALLEUR = (ROOT / "INSTALLER_JARVIS.bat").read_text(encoding="ascii")
LANCEUR = (ROOT / "lancer_jarvis.bat").read_text(encoding="ascii")


class InstallateurTest(unittest.TestCase):
    def test_seuls_les_paquets_winget_officiels_attendus(self):
        paquets = re.findall(r"winget install --id (\S+)", INSTALLEUR)
        self.assertEqual(sorted(paquets), ["Git.Git", "astral-sh.uv"])
        self.assertEqual(INSTALLEUR.count("--source winget"), 2)

    def test_aucun_telechargement_ni_execution_distante(self):
        for interdit in ("curl", "Invoke-WebRequest", "iwr ", "bitsadmin", "certutil",
                         "powershell", "pip install", "irm "):
            with self.subTest(interdit=interdit):
                self.assertNotIn(interdit.lower(), INSTALLEUR.lower())

    def test_dependances_verrouillees_et_configuration_conservee(self):
        self.assertIn('"%UV%" sync', INSTALLEUR)
        self.assertIn("scripts\\setup.py --suite", INSTALLEUR)
        self.assertNotIn("config.yaml\"", INSTALLEUR.replace(" ", ""))  # jamais copie/ecrase ici

    def test_pc_arm_prevenu_mais_installe(self):
        self.assertIn('"%PROCESSOR_ARCHITECTURE%"=="ARM64" set "ARM64=1"', INSTALLEUR)
        self.assertIn('if "%ARM64%"=="1" call :note_arm64', INSTALLEUR)
        self.assertIn("openai.cle", INSTALLEUR)

    def test_lanceurs_sans_mise_a_jour_automatique(self):
        for nom in ("lancer_jarvis.bat", "lancer_serveur_mcp.bat"):
            with self.subTest(nom=nom):
                contenu = (ROOT / nom).read_text(encoding="ascii").lower()
                for interdit in ("git pull", "git fetch", "git merge"):
                    self.assertNotIn(interdit, contenu)
        self.assertIn('"%UV%" run python jarvis14.py', LANCEUR)

    def test_nouveautes_fusionnees_seulement_apres_accord(self):
        script = (ROOT / "recuperer_nouveautes.bat").read_text(encoding="ascii")
        self.assertLess(script.index("choice /C ON"), script.index("git merge --no-edit"))
        self.assertIn("git diff --quiet HEAD", script)
        self.assertIn("git merge --abort", script)
        self.assertNotIn("git push", script)

    def test_scripts_batch_en_ascii_et_crlf_imposes(self):
        attributs = (ROOT / ".gitattributes").read_text(encoding="utf-8")
        self.assertIn("*.bat text eol=crlf", attributs)
        for nom in ("INSTALLER_JARVIS.bat", "lancer_jarvis.bat", "mettre_a_jour_jarvis.bat",
                    "scripts/trouver_uv.bat", "lancer_serveur_mcp.bat",
                    "recuperer_nouveautes.bat"):
            with self.subTest(nom=nom):
                (ROOT / nom).read_bytes().decode("ascii")   # cmd.exe : pas d'accents

    def test_uv_toujours_cherche_par_trouver_uv(self):
        # winget installe uv ailleurs que dans .local\bin : seul trouver_uv.bat le sait.
        lanceurs = sorted([*ROOT.glob("*.bat"), *(ROOT / "scripts").glob("*.bat")])
        self.assertIn(ROOT / "lancer_serveur_mcp.bat", lanceurs)
        for chemin in lanceurs:
            if chemin.name == "trouver_uv.bat":
                continue
            with self.subTest(nom=chemin.name):
                self.assertNotIn(b".local\\bin\\uv.exe", chemin.read_bytes().lower())
        mcp = (ROOT / "lancer_serveur_mcp.bat").read_text(encoding="ascii")
        self.assertIn('call "%~dp0scripts\\trouver_uv.bat"', mcp)
        self.assertIn("if not defined UV", mcp)
        self.assertIn('"%UV%" run python -m jarvis.mcp_server', mcp)


if __name__ == "__main__":
    unittest.main()
