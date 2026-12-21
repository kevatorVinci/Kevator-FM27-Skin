"""[AJOUT KEVATOR] Fenêtre des ajouts Kevator : une case à cocher par option, comme dans l'app du skin.

- Case cochée = option posée dans le jeu (fichier backups\\<option>.actif).
- « Appliquer » : pose les options cochées qui ne le sont pas encore, met à jour celles posées dans une version plus
  ancienne (ou effacées par une mise à jour de l'app), retire celles qu'on a décochées.
- À droite de chaque titre : « dans le jeu », « nouvelle version » ou rien.
- « Remettre après une mise à jour » : repose tout ce qui était coché (à lancer après une « Installation de tout le
  skin » dans l'app, qui remet les pages d'origine).
- « Tout retirer » : remet toutes les pages touchées par Kevator d'origine.
- Refuse de travailler tant que Football Manager est ouvert ; un bandeau le rappelle (vérifié toutes les 3 s).
- Bandeau « mise à jour » : si l'app du skin a réécrit les fichiers du jeu après la dernière pose Kevator, propose de
  tout remettre.

Lancé par Kevator.bat (dossier de l'app). Usage direct : python kevator_app.py
"""
import json
import os
import queue
import re
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk

ICI = os.path.dirname(os.path.abspath(__file__))
OUTILS = os.path.dirname(ICI)
RACINE = os.path.dirname(OUTILS)
BACKUPS = os.path.join(RACINE, "backups")
JEU_TXT = os.path.join(BACKUPS, "chemin_jeu.txt")   # dossier de FM, écrit par l'app du skin
BUNDLES = ("ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle",
           "ui-visualtreeassets_assets_globalvisualtreeassetpreload.bundle", "ui-tileslayouts_assets_all.bundle",
           "ui-visualfunctions_assets_all.bundle")

# ordre = ordre d'application (les options qui touchent la même page passent l'une après l'autre)
OPTIONS = [
    ("kevator_trophee_entete", "Compétitions : trophée en grand",
     "Le trophée de la compétition en grand, à droite de l'en-tête de ses pages."),
    ("kevator_fonds_competition", "Compétitions : fond officiel + trophée",
     "Le fond officiel de la compétition (Premier League bleu ciel…) et son trophée, en grand et discret, derrière."),
    ("kevator_equipe_semaine", "Compétitions : équipe de la semaine",
     "Page Stats d'une compétition : l'équipe de la semaine sur un terrain, le joueur et le manager du mois."),
    ("kevator_club_compo", "Page club : compo type d'abord",
     "Le 11 probable sur un terrain, en hauteur, noms cliquables. L'effectif, « À propos », le budget et les finances "
     "sont dans le 2e onglet."),
    ("kevator_vacances_adversaire", "Vacances : prochains matchs et adversaire",
     "Mes prochains matchs, mon prochain adversaire (forme, meilleur buteur, passeur, note) et les stats de mon "
     "championnat."),
    ("kevator_vitrine", "Biographie : vitrine des trophées",
     "Sous la biographie des coachs, des joueurs et la mienne : les vrais trophées gagnés, empilés, avec le nombre de "
     "victoires. Jeu en français ou en anglais."),
    ("kevator_classement_en_ligne", "Partie en ligne : titres de chaque manager",
     "Menu FM d'une partie en ligne : sous chaque nom, son nombre de trophées et de récompenses."),
]

FOND, CARTE, TEXTE, GRIS, ACCENT = "#1b1530", "#261d42", "#f2eefc", "#a79cc7", "#8b5cf6"


def actif(nom):
    return os.path.exists(os.path.join(BACKUPS, nom + ".actif"))


def a_mettre_a_jour(nom):
    """vrai si l'option est posée dans une version plus ancienne que celle de ce dossier"""
    try:
        with open(os.path.join(BACKUPS, nom + ".actif"), encoding="utf-8") as f:
            posee = int(json.load(f).get("version") or 0)
        with open(os.path.join(ICI, nom + ".py"), encoding="utf-8") as f:
            ici = re.search(r"^VERSION = (\d+)", f.read(), re.M)
        return bool(ici) and posee < int(ici.group(1))
    except Exception:
        return False


def fm_ouvert():
    try:
        sortie = subprocess.run(["tasklist", "/FI", "IMAGENAME eq fm.exe"], capture_output=True, text=True,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        return "fm.exe" in sortie.lower()
    except Exception:
        return False


def jeu_reecrit():
    """vrai si un fichier du jeu touché par Kevator a été réécrit après la dernière pose Kevator (mise à jour de
    l'app, « Installation de tout le skin »…) : les ajouts ont sans doute disparu"""
    try:
        marques = [os.path.getmtime(os.path.join(BACKUPS, n + ".actif")) for n, _, _ in OPTIONS if actif(n)]
        if not marques:
            return False
        jeu = open(JEU_TXT, encoding="utf-8").read().strip()
        aa = os.path.join(jeu, "fm_Data", "StreamingAssets", "aa", "StandaloneWindows64")
        dates = [os.path.getmtime(os.path.join(aa, b)) for b in BUNDLES if os.path.exists(os.path.join(aa, b))]
        return bool(dates) and max(dates) > max(marques) + 120
    except Exception:
        return False


class Fenetre(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Kevator — ajouts au skin")
        self.configure(bg=FOND)
        self.minsize(940, 600)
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

        self.bandeau = tk.Label(self, text="", bg=FOND, fg="white", font=("Segoe UI Semibold", 10), anchor="w",
                                padx=12, pady=6, wraplength=880, justify="left")
        liste = tk.Frame(self, bg=FOND)
        liste.pack(fill="x", padx=20)
        self.etats = {}
        for k, (nom, titre, detail) in enumerate(OPTIONS):   # deux colonnes : tout tient sur un petit écran
            carte = tk.Frame(liste, bg=CARTE, padx=12, pady=8)
            carte.grid(row=k // 2, column=k % 2, sticky="nsew", padx=(0, 4) if k % 2 == 0 else (4, 0), pady=4)
            v = tk.BooleanVar(value=actif(nom))
            haut = tk.Frame(carte, bg=CARTE)
            haut.pack(fill="x")
            ttk.Checkbutton(haut, text=titre, variable=v).pack(side="left")
            self.etats[nom] = tk.Label(haut, text="", bg=CARTE, fg=GRIS, font=("Segoe UI Semibold", 9))
            self.etats[nom].pack(side="right")
            tk.Label(carte, text=detail, bg=CARTE, fg=GRIS, font=("Segoe UI", 9), wraplength=400,
                     justify="left").pack(anchor="w", padx=(24, 0))
            self.cases[nom] = v
        for c in (0, 1):
            liste.columnconfigure(c, weight=1, uniform="cartes")

        boutons = tk.Frame(self, bg=FOND)
        boutons.pack(fill="x", padx=20, pady=12)
        self.b_appliquer = ttk.Button(boutons, text="Appliquer", style="Accent.TButton", command=self.appliquer)
        self.b_appliquer.pack(side="left")
        self.b_remettre = ttk.Button(boutons, text="Remettre après une mise à jour", style="Discret.TButton",
                                     command=self.remettre)
        self.b_remettre.pack(side="left", padx=8)
        self.b_retirer = ttk.Button(boutons, text="Tout retirer", style="Discret.TButton", command=self.tout_retirer)
        self.b_retirer.pack(side="left")
        self.statut = tk.Label(boutons, text="", bg=FOND, fg=GRIS, font=("Segoe UI", 10))
        self.statut.pack(side="right")

        self.journal = tk.Text(self, height=10, bg="#120e22", fg=GRIS, relief="flat", font=("Consolas", 9),
                               padx=10, pady=8, state="disabled")
        self.journal.pack(fill="both", expand=True, padx=20, pady=(0, 16))
        self.after(150, self.lire_file)
        self.liste = liste
        self.montrer_etats()
        self.surveiller()

    def montrer_etats(self):
        for nom, e in self.etats.items():
            txt, couleur = ("", GRIS) if not actif(nom) else ("nouvelle version", "#ffc56b") if a_mettre_a_jour(nom) \
                else ("dans le jeu", "#8be3a8")
            e.configure(text=txt, fg=couleur)

    # ---------- bandeau (FM ouvert, jeu réécrit par une mise à jour) ----------
    def surveiller(self):
        if not self.occupe:
            if fm_ouvert():
                txt, fond = "Football Manager est ouvert : ferme-le complètement avant d'appliquer.", "#7a2e3b"
            elif jeu_reecrit():
                txt, fond = ("L'app du skin a réécrit les fichiers du jeu depuis ta dernière pose (mise à jour, "
                             "installation de tout le skin…) : clique « Remettre après une mise à jour »."), "#7a5a1e"
            elif any(a_mettre_a_jour(n) for n, _, _ in OPTIONS):
                txt, fond = "Une nouvelle version de tes ajouts est prête : clique « Appliquer ».", "#4a3a8a"
            else:
                txt, fond = "", FOND
            if txt:
                self.bandeau.configure(text=txt, bg=fond)
                self.bandeau.pack(fill="x", padx=20, pady=(0, 8), before=self.liste)
            else:
                self.bandeau.pack_forget()
        self.after(3000, self.surveiller)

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
        for b in (self.b_appliquer, self.b_remettre, self.b_retirer):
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
        for b in (self.b_appliquer, self.b_remettre, self.b_retirer):
            b.state(["!disabled"])
        for nom, v in self.cases.items():
            v.set(actif(nom))
        self.montrer_etats()
        self.statut.configure(text="Terminé. Tu peux lancer FM.", fg="#8be3a8")

    def appliquer(self):
        travaux, efface = [], jeu_reecrit()
        for nom, _, _ in OPTIONS:
            voulu, pose = self.cases[nom].get(), actif(nom)
            if voulu and (not pose or efface or a_mettre_a_jour(nom)):
                travaux.append((nom, "appliquer"))
            elif pose and not voulu:
                travaux.append((nom, "retirer"))
        self.lancer(travaux)

    def remettre(self):
        self.lancer([(nom, "si-actif") for nom, _, _ in OPTIONS if self.cases[nom].get()])

    def tout_retirer(self):
        for v in self.cases.values():
            v.set(False)
        # à l'envers : les options posées en dernier sur une même page partent en premier
        self.lancer([(nom, "retirer") for nom, _, _ in reversed(OPTIONS)])


if __name__ == "__main__":
    Fenetre().mainloop()
