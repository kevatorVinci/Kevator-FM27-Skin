"""[AJOUT KEVATOR] Fenêtre des ajouts Kevator : une case à cocher par option, comme dans l'app du skin.

- Case cochée = option posée dans le jeu (fichier backups\\<option>.actif).
- « Appliquer » : pose les options cochées qui ne le sont pas encore, retire celles qu'on a décochées.
- « Remettre après une mise à jour » : repose tout ce qui était coché (à lancer après une « Installation de tout le
  skin » dans l'app, qui remet les pages d'origine).
- Refuse de travailler tant que Football Manager est ouvert.

Lancé par Kevator.bat (dossier de l'app). Usage direct : python kevator_app.py
"""
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk

ICI = os.path.dirname(os.path.abspath(__file__))
OUTILS = os.path.dirname(ICI)
RACINE = os.path.dirname(OUTILS)
BACKUPS = os.path.join(RACINE, "backups")

# ordre = ordre d'application (les options qui touchent la même page passent l'une après l'autre)
OPTIONS = [
    ("kevator_trophee_entete", "Compétitions : trophée en grand",
     "Le trophée de la compétition en grand, à droite de l'en-tête de ses pages."),
    ("kevator_fonds_competition", "Compétitions : fond officiel + trophée en filigrane",
     "Fond officiel de la compétition (Premier League bleu ciel…) et son trophée en grand, en fond discret."),
    ("kevator_vacances_adversaire", "Vacances : stats de mon championnat",
     "Écran Traitement : actualité et calendrier en haut, stats de mon championnat en bas (meilleurs buteurs, "
     "passeurs, équipes)."),
    ("kevator_club_compo", "Page club : compo type d'abord",
     "Bloc « Équipe première » : la composition probable (maillots, noms cliquables), l'effectif en 2e onglet."),
    ("kevator_equipe_semaine", "Compétition : équipe de la semaine",
     "Page Stats d'une compétition : l'équipe de la semaine sur un terrain, au-dessus des stats."),
    ("kevator_manager_trophees", "Fiche manager : palmarès en premier",
     "Vue d'ensemble d'un manager : ses jalons de carrière (titres, récompenses) en haut, en grand."),
    ("kevator_palmares", "Palmarès : trophées et récompenses",
     "Page des jalons : bandeau Palmarès (titres, récompenses), badge trophée doré ou médaille sur chaque ligne ; "
     "le tout aussi sur ma page Historique."),
]

FOND, CARTE, TEXTE, GRIS, ACCENT = "#1b1530", "#261d42", "#f2eefc", "#a79cc7", "#8b5cf6"


def actif(nom):
    return os.path.exists(os.path.join(BACKUPS, nom + ".actif"))


def fm_ouvert():
    try:
        sortie = subprocess.run(["tasklist", "/FI", "IMAGENAME eq fm.exe"], capture_output=True, text=True,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        return "fm.exe" in sortie.lower()
    except Exception:
        return False


class Fenetre(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Kevator — ajouts au skin")
        self.configure(bg=FOND)
        self.minsize(640, 560)
        self.file = queue.Queue()
        self.occupe = False
        self.cases = {}
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TCheckbutton", background=CARTE, foreground=TEXTE, font=("Segoe UI Semibold", 11))
        style.map("TCheckbutton", background=[("active", CARTE)])
        style.configure("Accent.TButton", background=ACCENT, foreground="white", font=("Segoe UI Semibold", 10),
                        padding=(14, 7), borderwidth=0)
        style.map("Accent.TButton", background=[("disabled", "#4b3f70"), ("active", "#7c4dee")])
        style.configure("Discret.TButton", background=CARTE, foreground=TEXTE, font=("Segoe UI", 10),
                        padding=(14, 7), borderwidth=0)
        style.map("Discret.TButton", background=[("disabled", CARTE), ("active", "#33285a")])

        tk.Label(self, text="KEVATOR", bg=FOND, fg=ACCENT, font=("Segoe UI Black", 20)).pack(anchor="w", padx=20,
                                                                                           pady=(16, 0))
        tk.Label(self, text="Coche ce que tu veux dans le jeu, puis « Appliquer ». Football Manager doit être fermé.",
                 bg=FOND, fg=GRIS, font=("Segoe UI", 10)).pack(anchor="w", padx=20, pady=(0, 10))

        liste = tk.Frame(self, bg=FOND)
        liste.pack(fill="x", padx=20)
        for nom, titre, detail in OPTIONS:
            carte = tk.Frame(liste, bg=CARTE, padx=12, pady=8)
            carte.pack(fill="x", pady=4)
            v = tk.BooleanVar(value=actif(nom))
            ttk.Checkbutton(carte, text=titre, variable=v).pack(anchor="w")
            tk.Label(carte, text=detail, bg=CARTE, fg=GRIS, font=("Segoe UI", 9), wraplength=560,
                     justify="left").pack(anchor="w", padx=(24, 0))
            self.cases[nom] = v

        boutons = tk.Frame(self, bg=FOND)
        boutons.pack(fill="x", padx=20, pady=12)
        self.b_appliquer = ttk.Button(boutons, text="Appliquer", style="Accent.TButton", command=self.appliquer)
        self.b_appliquer.pack(side="left")
        self.b_remettre = ttk.Button(boutons, text="Remettre après une mise à jour", style="Discret.TButton",
                                     command=self.remettre)
        self.b_remettre.pack(side="left", padx=8)
        self.statut = tk.Label(boutons, text="", bg=FOND, fg=GRIS, font=("Segoe UI", 10))
        self.statut.pack(side="right")

        self.journal = tk.Text(self, height=10, bg="#120e22", fg=GRIS, relief="flat", font=("Consolas", 9),
                               padx=10, pady=8, state="disabled")
        self.journal.pack(fill="both", expand=True, padx=20, pady=(0, 16))
        self.after(150, self.lire_file)

    # ---------- journal ----------
    def ecrire(self, ligne):
        self.journal.configure(state="normal")
        self.journal.insert("end", ligne + "\n")
        self.journal.see("end")
        self.journal.configure(state="disabled")

    def lire_file(self):
        try:
            while True:
                x = self.file.get_nowait()
                if x is None:
                    self.fin()
                else:
                    self.ecrire(x)
        except queue.Empty:
            pass
        self.after(150, self.lire_file)

    # ---------- actions ----------
    def lancer(self, travaux):
        if self.occupe:
            return
        if not travaux:
            self.statut.configure(text="Rien à changer.")
            return
        if fm_ouvert():
            self.statut.configure(text="Ferme Football Manager d'abord.", fg="#ff8a8a")
            return
        self.occupe = True
        for b in (self.b_appliquer, self.b_remettre):
            b.state(["disabled"])
        self.statut.configure(text="En cours… (quelques minutes)", fg=GRIS)
        threading.Thread(target=self.executer, args=(travaux,), daemon=True).start()

    def executer(self, travaux):
        env = dict(os.environ, PYTHONPATH=os.path.join(OUTILS, "moteur_rust"), PYTHONIOENCODING="utf-8")
        for nom, cmd in travaux:
            titre = next(t for n, t, _ in OPTIONS if n == nom)
            self.file.put(f"— {titre} : {'pose' if cmd != 'retirer' else 'retrait'}…")
            try:
                p = subprocess.run([sys.executable, os.path.join(ICI, nom + ".py"), cmd], cwd=OUTILS, env=env,
                                   capture_output=True, text=True, encoding="utf-8", errors="replace",
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                for ligne in (p.stdout + p.stderr).splitlines():
                    if ligne.strip() and "bundle écrit" not in ligne:
                        self.file.put("   " + ligne)
            except Exception as e:
                self.file.put(f"   erreur : {e}")
        self.file.put(None)

    def fin(self):
        self.occupe = False
        for b in (self.b_appliquer, self.b_remettre):
            b.state(["!disabled"])
        for nom, v in self.cases.items():
            v.set(actif(nom))
        self.statut.configure(text="Terminé. Tu peux lancer FM.", fg="#8be3a8")

    def appliquer(self):
        travaux = []
        for nom, _, _ in OPTIONS:
            voulu, pose = self.cases[nom].get(), actif(nom)
            if voulu and not pose:
                travaux.append((nom, "appliquer"))
            elif pose and not voulu:
                travaux.append((nom, "retirer"))
        self.lancer(travaux)

    def remettre(self):
        self.lancer([(nom, "si-actif") for nom, _, _ in OPTIONS if self.cases[nom].get()])


if __name__ == "__main__":
    Fenetre().mainloop()
