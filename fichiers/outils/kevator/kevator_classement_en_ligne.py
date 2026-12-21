"""[AJOUT KEVATOR] Partie en ligne : le palmarès de chaque manager humain dans la liste des managers de la partie.

FM a, dans le menu FM d'une partie en ligne, la liste des managers (GameStatusFMMenu : game.GameManagersAndConnections
.List ; une ligne GameStatusFMMenuRow par manager : photo, nom, clubs, statut). On ajoute sous les clubs une ligne
« trophée N titres · médaille M récompenses ». FM ne sait pas trier cette liste.

v2 (2026-12-21, la v1 comptait 47 « titres » : MilestoneHonoursCount de FM range dans la même catégorie toutes les
victoires en coupe, amicales comprises) : N = le vrai nombre de trophées, lu dans la biographie du manager
(Person.PlayerBiographyDescriptionBody) par le lecteur de la vitrine des trophées (kevator_vitrine : mêmes
compétitions, mêmes règles, variable kevatortotal). Les 2 fonctions visuelles de la vitrine sont posées par cette
option aussi ; retirer l'une des deux options les garde si l'autre est active. M = récompenses de FM (inchangé).

Usage (jeu fermé) : kevator_classement_en_ligne.py appliquer | retirer | etat | si-actif [--dry-run]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kevator_commun as kc  # noqa: E402
from hierarchie_pyramide import typ  # noqa: E402
from notes_installations import text_direct, text_static  # noqa: E402
from langue import texte as L  # noqa: E402
import kevator_vitrine as kv  # noqa: E402

VERSION = 2
PREFIXE = "UIPickerKevatorEnLigne"
MODELE = "GameStatusFMMenuRow"
OR, ARGENT = (0.85, 0.66, 0.22), (0.72, 0.74, 0.82)
COMPTES = [   # (icône de FM, couleur, chemin du nombre, libellé)
    ("game-concepts-trophy_small--coloured", OR, kv.VAR_TOTAL, L("titres", "trophies")),
    ("game-concepts-bonus_small--coloured", ARGENT, "Person.CareerMilestonesSummary.MilestoneAwardCount",
     L("récompenses", "awards")),
]
ICONE = 18
BIO = "Person.PlayerBiographyDescriptionBody"


def premier(t, pred, racine=None):
    return next((r for r in t.walk(racine) if pred(r)), None)


def boite(t, modele, parent, css, nom="", classes=()):
    r = kc.vide(t, modele, parent, nom, None, classes)
    if not nom:
        t.sd(r)["name_UxmlAttributeFlags"] = 0
    t.styles.style(t, r, css)
    return r


def construire(modele, t):
    cadre = premier(t, lambda r: t.name(r) == "frame" and typ(t, r) == "VisualElement")
    txt = premier(t, lambda r: typ(t, r) == "SIText" and isinstance(t.sd(r).get("TextBinding"), dict))
    if cadre is None or txt is None:
        return ["liste des managers en ligne : éléments de FM introuvables (le jeu a changé ?)"]
    P = kv.Pieces()
    if P.manque():
        return [f"liste des managers en ligne : éléments de FM introuvables ({', '.join(P.manque())})"]
    # le BindingSetter lit la biographie du manager (une fois) ; ses variables (kevatortotal…) sont lues dessous
    haut = P.lecteur(t, cadre, BIO, f"{PREFIXE}-v{VERSION}")
    t.styles.style(t, haut, {"flex-shrink": 0})
    ligne = boite(t, cadre, haut, {"flex-direction": "row", "align-items": "center", "margin-top": 2,
                                   "flex-shrink": 0})
    for icone, couleur, chemin, libelle in COMPTES:
        bloc = boite(t, cadre, ligne, {"flex-direction": "row", "align-items": "center", "margin-right": 12,
                                       "flex-shrink": 0})
        boite(t, cadre, bloc, {"width": ICONE, "height": ICONE, "flex-shrink": 0, "margin-right": 4},
              classes=[icone])
        n = text_direct(t, txt, bloc, chemin)
        t.elem(n)["m_Classes"], t.elem(n)["m_RuleIndex"] = ["body-sm-strong"], -1
        t.styles.style(t, n, {"color": (*couleur, 1.0), "margin-right": 3})
        lib = text_static(t, txt, bloc, libelle)
        t.elem(lib)["m_Classes"], t.elem(lib)["m_RuleIndex"] = ["body-sm", "global-text-secondary"], -1
        for x in (n, lib):   # le modèle (texte du statut) a un nom que les styles de FM visent : on l'enlève
            t.sd(x)["name"], t.sd(x)["name_UxmlAttributeFlags"] = "", 0
    return [f"titres (lus dans la biographie) et récompenses sous le nom de chaque manager (v{VERSION})"]


OPTION = kv.OptionVitrine("kevator_classement_en_ligne", "managers en ligne", [MODELE], PREFIXE, VERSION,
                          construire)

if __name__ == "__main__":
    sys.exit(OPTION.main(sys.argv))
