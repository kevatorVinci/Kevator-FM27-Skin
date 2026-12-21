"""[AJOUT KEVATOR] Fond des pages d'une compétition : son fond officiel de FM + son trophée en filigrane.

v1 (2026-12-18, demande du joueur : « la Premier League, c'est censé être bleu ciel, comme l'accueil » ; « le trophée
en arrière-plan pour les petites compétitions, que ce soit beau ») — page CompetitionSite (tous ses onglets) :
- FM y recolore son image de fond avec la couleur secondaire de la compétition (surcharge du cadre Card-frame :
  fonction 36c38… sur game.BackgroundImage.RecolourBackgroundImage / ShouldRecolourBackground / comp.SecondaryColor :
  violet très sombre pour la PL). Ici le cadre lit directement game.BackgroundImage.BackgroundImage (le fond que FM
  montre à l'accueil : bleu ciel pour la PL, vert pour la Carabao Cup...), comme le fond général de FM
  (GameWorldBackground), et il est rendu transparent (teinte alpha 0) ;
- derrière la page (sœur posée AVANT le modèle de cadre, absolue, sans souris) : ce même fond officiel, puis le
  trophée de la compétition en très grand, en filigrane, en bas à droite (pack de trophées, comme
  kevator_trophee_entete ; compétitions 1-7 : rien). Si la teinte n'est pas prise en compte par le jeu, le cadre
  montre quand même le fond officiel (seul le filigrane est caché) : à vérifier en jeu.
- Compétition sans fond officiel (FA Cup...) : FM met son fond par défaut ; le trophée en filigrane l'habille.

Usage (jeu fermé) : kevator_fonds_competition.py appliquer [--dry-run] | retirer [--dry-run] | etat | si-actif
"""
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kevator_commun as kc  # noqa: E402
import salle_trophees as st  # noqa: E402
from notes_installations import decode_args, encode_args  # noqa: E402

# =====================================================================================================
#  RÉGLAGES
# =====================================================================================================
TROPHEE = 620          # px : taille du trophée en filigrane
OPACITE = 0.16         # (v2 ; v1 : 0.10) 0 = invisible, 1 = plein
DROITE, BAS = 40, -70  # px : décalage depuis le bord droit / le bas (négatif = dépasse, coupé)
# =====================================================================================================

MODELE = "CompetitionSite"
CADRE_MODELE = "FigmaBaseSiteMultiGridTemplate"
CADRE_ID = 244941729            # uxmlAssetId du Card-frame dans FigmaBaseSiteMultiGridTemplate
SOURCE_FOND = ("GameWorldBackground", "background_image")   # SIImage de FM sur game.BackgroundImage.BackgroundImage
CHEMIN_FOND = "game.BackgroundImage.BackgroundImage"
VERSION = 2
PREFIXE = "UIPickerKevatorFondComp"


def image_trophee(t, parent, taille):
    s, img = sourcer_logo()
    r = t.clone(img, parent, None, src=s)
    for k in list(t.children(r)):
        t.remove(k)
    t.elem(r)["m_RuleIndex"], t.elem(r)["m_Classes"] = -1, []
    for x in st._arguments(t.sd(r)):
        args = decode_args(x["m_argumentBytes"])
        for a in args:
            if a[0].endswith(b"GraphicsUtils+ResourceType]"):
                a[1] = st.TYPE_IMAGE.to_bytes(4, "little")
        x["m_argumentBytes"] = encode_args(args)
    return r


_LOGO = []


def sourcer_logo():
    if not _LOGO:
        s, _ = st.source(st.SOURCE_LOGO)
        img = s and st.first(s, lambda r: st.typ(s, r) == "SIImage" and any(
            b"comp.ObjectLookupData" in bytes(x["m_argumentBytes"]) for x in st._arguments(s.sd(r))))
        _LOGO[:] = [s, img]
    return _LOGO


def construire(modele, t):
    inst = st.first(t, lambda r: t.elem(r).get("m_TemplateAlias") == CADRE_MODELE)
    s_fond, _ = st.source(SOURCE_FOND[0])
    fond = s_fond and st.first(s_fond, lambda r: s_fond.name(r) == SOURCE_FOND[1])
    debug = st.first(t, lambda r: st.typ(t, r) == "VisualElement")
    s_logo, logo = sourcer_logo()
    manque = [n for n, x in ((CADRE_MODELE, inst), ("/".join(SOURCE_FOND), fond), ("VisualElement", debug),
                             (st.SOURCE_LOGO, logo)) if x is None]
    if manque:
        return [f"introuvable : {', '.join(manque)} (le jeu a changé ?)"]

    # 1. le cadre de la page : fond officiel en lecture directe, teinte transparente
    R = {r["rid"]: r for r in t.tt["references"]["RefIds"]}
    ov = next((o for o in t.elem(inst).get("m_SerializedDataOverride") or [] if o["m_ElementId"] == CADRE_ID), None)
    if ov is None:
        return [f"surcharge du cadre ({CADRE_ID}) introuvable"]
    d = R[ov["m_SerializedData"]["rid"]]["data"]
    ref = s_fond.sd(fond)
    d["Binding"] = copy.deepcopy(ref["Binding"])
    d["Binding_UxmlAttributeFlags"] = 1
    d["ImageKind"] = ref["ImageKind"]
    d["tintColor"] = {"r": 1.0, "g": 1.0, "b": 1.0, "a": 0.0}
    d["tintColor_UxmlAttributeFlags"] = 1

    # 2. derrière la page : fond officiel + trophée en filigrane
    parent = t.parent[inst]
    i = t.children(parent).index(inst)
    calque = kc.vide(t, debug, parent, f"{PREFIXE}-v{VERSION}", index=i)
    t.styles.style(t, calque, dict(kc.REMPLIR, overflow="hidden"))
    kc.sans_souris(t, calque)
    im = t.clone(fond, calque, None, src=s_fond)
    for k in list(t.children(im)):
        t.remove(k)
    t.elem(im)["m_RuleIndex"], t.elem(im)["m_Classes"] = -1, []
    t.sd(im)["name"], t.sd(im)["name_UxmlAttributeFlags"] = f"{PREFIXE}-fond", 1
    t.styles.style(t, im, dict(kc.REMPLIR))
    kc.sans_souris(t, im)
    vi = st.visible(t, calque, "comp.UniqueId", 4, st.ID_MAX_CONTINENT, nom=f"{PREFIXE}-filigrane")
    if vi is None:
        return ["modèle de SIVisible de FM introuvable"]
    t.styles.style(t, vi, dict(kc.REMPLIR))
    kc.sans_souris(t, vi)
    tr = image_trophee(t, vi, TROPHEE)
    t.styles.style(t, tr, {"position": "absolute", "right": DROITE, "bottom": BAS, "width": TROPHEE,
                           "height": TROPHEE, "opacity": OPACITE})
    kc.sans_souris(t, tr)
    return [f"fond officiel de la compétition + trophée en filigrane ({TROPHEE} px, opacité {OPACITE}) (v{VERSION})"]


OPTION = kc.Option("kevator_fonds_competition", "fonds des compétitions", [MODELE], PREFIXE, VERSION, construire)

if __name__ == "__main__":
    sys.exit(OPTION.main(sys.argv))
