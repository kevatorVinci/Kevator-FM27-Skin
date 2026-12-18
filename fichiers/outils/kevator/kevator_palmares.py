"""[AJOUT KEVATOR] Palmarès tiré des jalons de carrière de FM (managers et joueurs).

FM range chaque jalon dans une catégorie (MilestoneCategoriesDataCollection) : 0 = trophée gagné (Compétitions),
1 = récompense (meilleur entraîneur…), 2 = transfert, 4 = sélection, 5 = repère. On s'en sert pour :

- Page des jalons (PlayerMilestonesBlock, onglet Carrière d'un manager ou d'un joueur) : en haut, un bandeau
  « Palmarès » avec le nombre de titres (grand trophée doré) et de récompenses (médaille).
- Chaque ligne de jalon (PlayerMilestonesBlockSmallRow) : un badge doré avec le trophée devant les titres, un badge
  argent avec la médaille devant les récompenses. Essai : si FM donne la compétition du jalon (row.MilestoneData),
  l'image du trophée (pack FMVE Trophies) s'affiche dans le badge ; sinon, l'icône de FM.
- Ma page « Historique » (MyHistoryBlock, mon manager) : la page des jalons, avec son bandeau, au-dessus de la
  biographie. Les boutons Compétitions / Récompenses de FM filtrent la liste.

FM n'écrit la 2e place (finaliste…) que dans le texte du jalon : impossible à repérer pour une médaille d'argent.

v2 (2026-12-18, v1 en jeu : « c'est juste les victoires qui comptent ; une élimination au 3e tour de FA Cup a un
badge ») : la catégorie 0 = toutes les compétitions. Diagnostic : n° de type du jalon (row.MilestoneID) affiché en petit.

Usage (jeu fermé) : kevator_palmares.py appliquer | retirer | etat | si-actif [--dry-run]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kevator_commun as kc  # noqa: E402
import arbre as sm  # noqa: E402
import salle_trophees as st  # noqa: E402
from hierarchie_pyramide import typ  # noqa: E402
from club_histoire import Source  # noqa: E402
from notes_installations import decode_args, encode_args, _enc_varint, text_direct, text_static  # noqa: E402
from langue import texte as L  # noqa: E402

for _k, _v in {"color": (65536, 4), "border-radius": (262147, 3), "padding": (262151, 3),
               "align-items": (131073, 7), "justify-content": (131088, 7), "margin-left": (131091, 3)}.items():
    sm.PROPRIETES.setdefault(_k, _v)

VERSION = 2
PREFIXE = "UIPickerKevatorPalmares"
MARQUE = f"{PREFIXE}-v{VERSION}"
BLOC, LIGNE, HISTORIQUE = "PlayerMilestonesBlock", "PlayerMilestonesBlockSmallRow", "MyHistoryBlock"
GUID_BLOC = "bb4bf097c2977294bac40ec3402a5ebf"
TYPE_PERSONNE = 1145176065
CAT_TITRE, CAT_RECOMPENSE = 0, 1
OP_EGAL, OP_SUPERIEUR = 2, 4
ICONE_TITRE, ICONE_RECOMPENSE = "game-concepts-trophy_small--coloured", "game-concepts-bonus_small--coloured"
OR, ARGENT = (0.85, 0.66, 0.22), (0.72, 0.74, 0.82)
COMPTES = [   # (icône, couleur, chemin du nombre, libellé)
    (ICONE_TITRE, OR, "Player.CareerMilestonesSummary.MilestoneHonoursCount", L("Titres remportés", "Trophies won")),
    (ICONE_RECOMPENSE, ARGENT, "Player.CareerMilestonesSummary.MilestoneAwardCount", L("Récompenses", "Awards")),
]
BADGE_LIGNE, ICONE_LIGNE = 40, 24
BADGE_BANDEAU, ICONE_BANDEAU = 56, 34
MARKER = os.path.join(kc.backup.BACKUP_DIR, "kevator_palmares.actif")


def premier(t, pred, racine=None):
    return next((r for r in t.walk(racine) if pred(r)), None)


def boite(t, modele, parent, css, nom="", index=None, classes=()):
    r = kc.vide(t, modele, parent, nom, index, classes)
    if not nom:
        t.sd(r)["name_UxmlAttributeFlags"] = 0
    t.styles.style(t, r, css)
    return r


def badge(t, modele, parent, icone, couleur, cote, cote_icone, image=None, index=None, nom=""):
    """carré arrondi teinté, icône de FM au centre ; image = chemin d'une compétition (essai) posée par-dessus"""
    b = boite(t, modele, parent, {"width": cote, "height": cote, "min-width": cote, "min-height": cote,
                                  "flex-shrink": 0, "border-radius": 10, "align-items": "center",
                                  "justify-content": "center", "background-color": (*couleur, 0.20),
                                  "margin-right": 12}, nom, index)
    boite(t, modele, b, {"width": cote_icone, "height": cote_icone, "flex-shrink": 0}, classes=[icone])
    if image:
        v = st.visible(t, b, image + ".UniqueId", OP_SUPERIEUR, st.ID_MAX_CONTINENT)
        if v is not None:
            t.styles.style(t, v, kc.REMPLIR)
            fond = boite(t, modele, v, {**kc.REMPLIR, "border-radius": 10, "background-color": (*couleur, 0.35),
                                        "align-items": "center", "justify-content": "center"})
            logo(t, fond, image, cote - 6)
    return b


def logo(t, parent, chemin, taille):
    """image du trophée de la compétition `chemin` (chargeur d'images de FM, comme la salle des trophées)"""
    s, _ = st.source(st.SOURCE_LOGO)
    img = s and premier(s, lambda r: typ(s, r) == "SIImage" and any(
        b"comp.ObjectLookupData" in bytes(x["m_argumentBytes"]) for x in st._arguments(s.sd(r))))
    if img is None:
        return None
    r = t.clone(img, parent, None, src=s)
    for k in list(t.children(r)):
        t.remove(k)
    t.elem(r)["m_RuleIndex"], t.elem(r)["m_Classes"] = -1, []
    for x in st._arguments(t.sd(r)):
        args = decode_args(x["m_argumentBytes"])
        for a in args:
            if a[0].endswith(b"GraphicsUtils+ResourceType]"):
                a[1] = st.TYPE_IMAGE.to_bytes(4, "little")
            elif a[0].startswith(b"SI.VisualScripting.GenericVisualArg`1[SI.Bindable.BindingPath]"):
                ch = a[1][2:].decode()
                if ch.startswith("comp."):
                    ch = chemin + "." + ch[len("comp."):]
                    a[1] = b"\x01" + _enc_varint(len(ch)) + ch.encode()
        x["m_argumentBytes"] = encode_args(args)
    t.styles.style(t, r, {"width": taille, "height": taille, "flex-shrink": 0})
    return r


# ---------- les lignes de jalons ----------
def construire_ligne(t):
    vis = [r for r in t.walk() if typ(t, r) == "SIVisible"]
    texte = premier(t, lambda r: t.name(r) == "milestone-text")
    if not vis or texte is None:
        return ["ligne de jalon : éléments de FM introuvables (le jeu a changé ?)"]
    contenu = t.parent[premier(t, lambda r: t.name(r) == "cell-standard")]   # horizontal-container : texte + club
    modele = t.parent[texte]
    for cat, icone, couleur, nom in ((CAT_TITRE, ICONE_TITRE, OR, MARQUE),
                                     (CAT_RECOMPENSE, ICONE_RECOMPENSE, ARGENT, f"{PREFIXE}-recompense")):
        v = st.visible(t, contenu, "row.MilestoneCategory", OP_EGAL, cat, nom, 0)
        if v is None:
            return ["modèle de comparaison de FM introuvable"]
        t.styles.style(t, v, {"flex-shrink": 0, "align-self": "center"})
        badge(t, modele, v, icone, couleur, BADGE_LIGNE, ICONE_LIGNE,
              image="row.MilestoneData" if cat == CAT_TITRE else None)
    # v2 (diagnostic) : le n° de type du jalon (row.MilestoneID), en petit au bout de la ligne : la catégorie 0
    # mélange victoires et éliminations (vu en jeu), ce n° doit les séparer ; à retirer quand on connaît les valeurs
    n = text_direct(t, texte, contenu, "row.MilestoneID")
    t.sd(n)["name"], t.sd(n)["name_UxmlAttributeFlags"] = f"{PREFIXE}-id", 1
    t.elem(n)["m_Classes"], t.elem(n)["m_RuleIndex"] = ["body-sm", "global-text-secondary"], -1
    t.styles.style(t, n, {"flex-shrink": 0, "margin-left": 8, "opacity": 0.6})
    return ["lignes : badge doré (catégorie Compétitions), argent (récompenses) ; n° de type du jalon (diagnostic)"]


# ---------- le bandeau en haut de la page des jalons ----------
def construire_bloc(t):
    cadre = premier(t, lambda r: "frames-milestone-list-size-size3" in (t.elem(r).get("m_Classes") or []))
    txt = premier(t, lambda r: t.name(r) == "NoMilestonesText")
    if cadre is None or txt is None:
        return ["page des jalons : éléments de FM introuvables (le jeu a changé ?)"]
    modele = premier(t, lambda r: typ(t, r) == "VisualElement", cadre)
    bande = boite(t, modele, cadre, {"flex-direction": "row", "align-items": "center", "flex-shrink": 0,
                                     "padding": 14, "margin-bottom": 14, "border-radius": 12,
                                     "background-color": (*OR, 0.08)}, MARQUE, 0)
    titre = text_static(t, txt, bande, L("PALMARÈS", "HONOURS"))
    t.elem(titre)["m_Classes"], t.elem(titre)["m_RuleIndex"] = ["body-large-16px-bold"], -1
    t.styles.style(t, titre, {"margin-right": 28, "color": (*OR, 1.0), "margin-top": 0})
    for icone, couleur, chemin, libelle in COMPTES:
        bloc = boite(t, modele, bande, {"flex-direction": "row", "align-items": "center", "margin-right": 32,
                                        "flex-shrink": 0})
        badge(t, modele, bloc, icone, couleur, BADGE_BANDEAU, ICONE_BANDEAU)
        col = boite(t, modele, bloc, {"flex-shrink": 0})
        n = text_direct(t, txt, col, chemin)
        t.elem(n)["m_Classes"], t.elem(n)["m_RuleIndex"] = ["global-text-primary"], -1
        t.styles.style(t, n, {"font-size": 28, "margin-top": 0, "-unity-font-style": "bold"}
                       if "-unity-font-style" in sm.PROPRIETES else {"font-size": 28, "margin-top": 0})
        lib = text_static(t, txt, col, libelle)
        t.elem(lib)["m_Classes"], t.elem(lib)["m_RuleIndex"] = ["body-md", "global-text-secondary"], -1
        t.styles.style(t, lib, {"margin-top": 0})
    return ["page des jalons : bandeau Palmarès (titres, récompenses)"]


# ---------- ma page Historique ----------
def construire_historique(t):
    bio = premier(t, lambda r: t.name(r) == "Biography")
    hero = premier(t, lambda r: t.name(r) == "tile-states-my-history-hero")
    entete = premier(t, lambda r: t.name(r) == "BiographyHeader")
    instance = premier(t, lambda r: bool(t.elem(r).get("m_TemplateAlias")))
    s = Source(LIGNE)
    remap = s.t and premier(s.t, lambda r: typ(s.t, r) == "BindingRemapper")
    if None in (bio, hero, entete, instance, remap):
        return ["page Historique : éléments de FM introuvables (le jeu a changé ?)"]
    titre = text_static(t, entete, bio, L("Palmarès", "Honours"), t.children(bio).index(entete))
    t.sd(titre)["name"], t.sd(titre)["name_UxmlAttributeFlags"] = MARQUE, 1
    zone = boite(t, hero, bio, {"flex-grow": 3, "flex-shrink": 1, "min-height": 0, "margin-bottom": 16},
                 f"{PREFIXE}-zone", t.children(bio).index(entete))
    r = t.clone(remap, zone, None, src=s.t)
    for k in list(t.children(r)):
        t.remove(k)
    t.elem(r)["m_Classes"], t.elem(r)["m_RuleIndex"] = [], -1
    t.sd(r)["name"], t.sd(r)["name_UxmlAttributeFlags"] = "", 0
    t.sd(r)["Mappings"] = [{"m_serialisedType": 0, "from": "player", "to": {"m_path": "game.GameCurrentManager"},
                            "type": {"id": TYPE_PERSONNE}}]
    t.styles.style(t, r, {"flex-grow": 1, "min-height": 0})
    i = t.clone_shallow(instance, r)
    t.elem(i)["m_TemplateAlias"] = BLOC
    t.elem(i)["m_Classes"], t.elem(i)["m_RuleIndex"] = ["height-100-percent"], -1
    t.sd(i)["templateId"] = BLOC
    t.sd(i)["name"], t.sd(i)["name_UxmlAttributeFlags"] = f"{PREFIXE}-jalons", 1
    t.styles.style(t, i, {"flex-grow": 1, "min-height": 0})
    us = t.tt.setdefault("m_Usings", [])
    if not any(u.get("alias") == BLOC for u in us):
        us.append({"alias": BLOC, "path": GUID_BLOC, "asset": {"m_FileID": 0, "m_PathID": 0}})
    t.styles.style(t, hero, {"flex-grow": 1, "max-height": 220})
    return ["page Historique : palmarès et jalons de mon manager au-dessus de la biographie"]


def construire(modele, t):
    return {BLOC: construire_bloc, LIGNE: construire_ligne, HISTORIQUE: construire_historique}[modele](t)


OPTION = kc.Option("kevator_palmares", "palmarès (jalons)", [BLOC, LIGNE, HISTORIQUE], PREFIXE, VERSION, construire)

if __name__ == "__main__":
    sys.exit(OPTION.main(sys.argv))
