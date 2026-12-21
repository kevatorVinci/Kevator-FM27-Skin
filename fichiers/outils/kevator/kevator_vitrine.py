"""[AJOUT KEVATOR] Ma page Historique (Portail > Carrière > Historique) : une vitrine « Palmarès » sous la biographie.

Un carré en bas de la colonne Biographie (la biographie garde sa place au-dessus) :
- à gauche, des trophées dorés superposés, un par trophée gagné, 5 au maximum ; sans trophée, un trophée éteint ;
- à droite, le vrai nombre de trophées et de récompenses du manager.

Les nombres sont ceux de FM lui-même (Manager.TotalTrophiesWins, Manager.NumberOfAwards : ses tuiles « Mon
historique »), les mêmes que la colonne Trophées du tableau : seuls les vrais trophées comptent. FM ne dit pas QUELS
trophées (ni dans le tableau ni dans les jalons) : les trophées sont donc tous dorés et identiques.

Usage (jeu fermé) : kevator_vitrine.py appliquer | retirer | etat | si-actif [--dry-run]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kevator_commun as kc  # noqa: E402
import salle_trophees as st  # noqa: E402
from hierarchie_pyramide import typ  # noqa: E402
from notes_installations import text_direct, text_static  # noqa: E402
from langue import texte as L  # noqa: E402

VERSION = 1
PREFIXE = "UIPickerKevatorVitrine"
MODELE = "MyHistoryBlock"
OP_EGAL, OP_SUPERIEUR = 2, 4
TROPHEES, RECOMPENSES = "Manager.TotalTrophiesWins", "Manager.NumberOfAwards"
ICONE_TROPHEE, ICONE_MEDAILLE = "game-concepts-trophy_small--coloured", "game-concepts-bonus_small--coloured"
OR, ARGENT = (0.85, 0.66, 0.22), (0.72, 0.74, 0.82)
FOND_BADGE = (0.17, 0.14, 0.08, 1.0)        # opaque : le trophée de devant cache celui de derrière
MAX_EMPILES = 5
BADGE, ICONE, CHEVAUCHE = 64, 40, -30       # px ; CHEVAUCHE = marge gauche négative des trophées suivants
HAUTEUR = 170


def premier(t, pred, racine=None):
    return next((r for r in t.walk(racine) if pred(r)), None)


def boite(t, modele, parent, css, nom="", index=None, classes=()):
    r = kc.vide(t, modele, parent, nom, index, classes)
    if not nom:
        t.sd(r)["name_UxmlAttributeFlags"] = 0
    t.styles.style(t, r, css)
    return r


def badge(t, modele, parent, icone, couleur, eteint=False):
    b = boite(t, modele, parent, {"width": BADGE, "height": BADGE, "min-width": BADGE, "min-height": BADGE,
                                  "flex-shrink": 0, "border-radius": 14, "align-items": "center",
                                  "justify-content": "center", "background-color": FOND_BADGE,
                                  "border-top-width": 2, "border-bottom-width": 2, "border-left-width": 2,
                                  "border-right-width": 2, "border-color": (*couleur, 0.55),
                                  **({"opacity": 0.3} if eteint else {})})
    boite(t, modele, b, {"width": ICONE, "height": ICONE, "flex-shrink": 0}, classes=[icone])
    return b


def texte(t, modele_txt, parent, chemin=None, fixe=None, classes=(), css=None):
    n = text_direct(t, modele_txt, parent, chemin) if chemin else text_static(t, modele_txt, parent, fixe)
    t.sd(n)["name"], t.sd(n)["name_UxmlAttributeFlags"] = "", 0
    t.elem(n)["m_Classes"], t.elem(n)["m_RuleIndex"] = list(classes), -1
    t.styles.style(t, n, {"margin-top": 0, **(css or {})})
    return n


def construire(modele, t):
    bio = premier(t, lambda r: t.name(r) == "Biography")
    hero = premier(t, lambda r: t.name(r) == "tile-states-my-history-hero")
    entete = premier(t, lambda r: t.name(r) == "BiographyHeader")
    corps = premier(t, lambda r: t.name(r) == "biography-text")
    if None in (bio, hero, entete, corps):
        return ["page Historique : éléments de FM introuvables (le jeu a changé ?)"]
    # le carré, en bas de la colonne, sous la biographie (qui garde le reste de la hauteur)
    carre = boite(t, hero, bio, {"flex-shrink": 0, "height": HAUTEUR, "margin-top": 20, "padding": 16,
                                 "border-radius": 12, "background-color": (*OR, 0.07),
                                 "border-top-width": 1, "border-bottom-width": 1, "border-left-width": 1,
                                 "border-right-width": 1, "border-color": (*OR, 0.25)}, f"{PREFIXE}-v{VERSION}")
    titre = text_static(t, entete, carre, L("Palmarès", "Honours"))
    t.sd(titre)["name"], t.sd(titre)["name_UxmlAttributeFlags"] = f"{PREFIXE}-titre", 1
    t.styles.style(t, titre, {"margin-bottom": 12, "color": (*OR, 1.0)})
    rangee = boite(t, hero, carre, {"flex-direction": "row", "align-items": "center", "flex-grow": 1})

    # à gauche : les trophées superposés
    pile = boite(t, hero, rangee, {"flex-direction": "row", "align-items": "center", "flex-shrink": 0,
                                   "width": BADGE + (MAX_EMPILES - 1) * (BADGE + CHEVAUCHE), "margin-right": 28})
    vide = st.visible(t, pile, TROPHEES, OP_EGAL, 0, f"{PREFIXE}-aucun")
    if vide is None:
        return ["modèle de comparaison de FM introuvable"]
    badge(t, hero, vide, ICONE_TROPHEE, OR, eteint=True)
    for k in range(MAX_EMPILES):   # le k-ième trophée n'apparaît que si le manager en a plus de k
        v = st.visible(t, pile, TROPHEES, OP_SUPERIEUR, k, f"{PREFIXE}-t{k + 1}")
        t.styles.style(t, v, {"flex-shrink": 0, **({"margin-left": CHEVAUCHE} if k else {})})
        badge(t, hero, v, ICONE_TROPHEE, OR)

    # à droite : les vrais nombres
    for chemin, icone, couleur, libelle in ((TROPHEES, ICONE_TROPHEE, OR, L("Trophées remportés", "Trophies won")),
                                            (RECOMPENSES, ICONE_MEDAILLE, ARGENT, L("Récompenses", "Awards"))):
        bloc = boite(t, hero, rangee, {"flex-direction": "row", "align-items": "center", "margin-right": 28,
                                       "flex-shrink": 0})
        boite(t, hero, bloc, {"width": 26, "height": 26, "flex-shrink": 0, "margin-right": 10}, classes=[icone])
        col = boite(t, hero, bloc, {"flex-shrink": 0})
        texte(t, corps, col, chemin=chemin, classes=["global-text-primary"],
              css={"font-size": 30, "color": (*couleur, 1.0)})
        texte(t, corps, col, fixe=libelle, classes=["body-md", "global-text-secondary"])
    return [f"page Historique : vitrine Palmarès sous la biographie (trophées superposés, max {MAX_EMPILES}) "
            f"(v{VERSION})"]


OPTION = kc.Option("kevator_vitrine", "vitrine du palmarès", [MODELE], PREFIXE, VERSION, construire)

if __name__ == "__main__":
    sys.exit(OPTION.main(sys.argv))
