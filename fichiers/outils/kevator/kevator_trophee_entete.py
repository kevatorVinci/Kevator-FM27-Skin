"""[AJOUT KEVATOR] Trophée de la compétition en grand dans l'en-tête de ses pages (CompetitionSiteHeader).

v1 (2026-12-18, demande du joueur : « mettre le trophée en valeur ») : à droite de l'en-tête (après le nom, le pays, le
tenant du titre, la réputation...), le trophée de la compétition en grand (TAILLE px), sur toutes les pages de la
compétition (l'en-tête est commun à ses onglets).
- Image : celle du pack de trophées (graphics\\FMVE Trophies, commun\\trophees_photos.py), lue comme la salle des
  trophées (salle_trophees) : chargeur d'images de FM (CompetitionLogo) en type Continent, emplacement
  continent/<id de la compétition>/logo. Sans image pour une compétition : image transparente (place vide).
- Compétitions 1-7 (ids des continents : FM y garde ses logos) : pas d'image.
- Toujours refait depuis l'ORIGINAL du modèle ; retirer = modèle d'origine. Aucune autre fonction ne touche ce modèle.

Usage (jeu fermé) : kevator_trophee_entete.py appliquer [--dry-run] | retirer [--dry-run] | etat | si-actif
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "commun"))
import chemins  # noqa: E402,F401  (dossiers des catégories : les scripts s'importent entre eux)
import sauvegarde_originaux as backup  # noqa: E402
import notes_au_lieu_des_libelles as nb  # noqa: E402
import hierarchie_pyramide as hp  # noqa: E402  (ouvrir : modèle actuel ou d'origine, avec sa feuille de style)
from club_page_bas import original  # noqa: E402
import salle_trophees as st  # noqa: E402  (image du trophée, SIVisible d'entier ; jamais modifié ici)
from notes_installations import decode_args, encode_args  # noqa: E402

# =====================================================================================================
#  RÉGLAGES
# =====================================================================================================
TAILLE = 110        # px : hauteur et largeur du trophée
ECART = 16          # px entre le reste de l'en-tête et le trophée
# =====================================================================================================

MODELE = "CompetitionSiteHeader"
VERSION = 1
PREFIXE = "UIPickerKevatorTrophee"
NOM = f"{PREFIXE}-v{VERSION}"
OP_SUPERIEUR = 4
MARKER = os.path.join(backup.BACKUP_DIR, "kevator_trophee_entete.actif")


def marques(t):
    return [r for r in t.walk() if (t.name(r) or "").startswith(PREFIXE)]


def source_image():
    """SIImage du chargeur d'images de FM (CompetitionLogo, sur comp.ObjectLookupData)"""
    s, _ = st.source(st.SOURCE_LOGO)
    img = s and st.first(s, lambda r: st.typ(s, r) == "SIImage" and any(
        b"comp.ObjectLookupData" in bytes(x["m_argumentBytes"]) for x in st._arguments(s.sd(r))))
    return s, img


def construire(t):
    haut = st.first(t, lambda r: t.name(r) == "TopContent")
    droite = haut is not None and st.first(t, lambda r: t.name(r) == "RightSideContent", haut)
    s, img = source_image()
    manque = [n for n, x in (("#TopContent", haut), ("#RightSideContent", droite), (st.SOURCE_LOGO, img)) if not x]
    if manque:
        return [f"introuvable : {', '.join(manque)} (le jeu a changé ?)"]
    cadre = st.plain(t, droite, haut, ["align-items-center", "justify-content-center"], name=NOM)
    t.styles.style(t, cadre, {"width": TAILLE, "height": TAILLE, "min-width": TAILLE, "min-height": TAILLE,
                              "flex-shrink": 0, "margin-right": ECART})
    vi = st.visible(t, cadre, "comp.UniqueId", OP_SUPERIEUR, st.ID_MAX_CONTINENT, nom=f"{PREFIXE}-image")
    if vi is None:
        return ["modèle de SIVisible de FM introuvable"]
    r = t.clone(img, vi, None, src=s)
    for k in list(t.children(r)):
        t.remove(k)
    t.elem(r)["m_RuleIndex"] = -1
    t.elem(r)["m_Classes"] = []
    for x in st._arguments(t.sd(r)):
        args = decode_args(x["m_argumentBytes"])
        for a in args:
            if a[0].endswith(b"GraphicsUtils+ResourceType]"):
                a[1] = st.TYPE_IMAGE.to_bytes(4, "little")   # Continent : continent/<id>/logo = le trophée
        x["m_argumentBytes"] = encode_args(args)
    t.styles.style(t, r, {"width": TAILLE, "height": TAILLE, "min-width": TAILLE, "min-height": TAILLE,
                          "flex-shrink": 0})
    # le reste de l'en-tête prend la place : le trophée reste collé à droite
    t.styles.style(t, droite, {"flex-grow": 1})
    return [f"trophée de {TAILLE} px à droite de l'en-tête des pages de compétition (v{VERSION})"]


def enregistrer(o):
    bundle, obj, tt, t = o
    t.finish()
    t.styles.save()
    obj.save_typetree(tt)
    nb._dirty.add(bundle)
    nb.save_all()


def cmd_appliquer():
    o = hp.ouvrir(MODELE)
    if o is None:
        print(f"{MODELE} introuvable (renommé par une mise à jour ?), rien fait")
        return 1
    if any(o[3].name(r) == NOM for r in marques(o[3])):
        print("trophée en valeur : déjà appliqué")
    else:
        ancien = bool(marques(o[3]))
        w = hp.ouvrir(MODELE, depart_original=True)
        if marques(w[3]):
            print(f"{MODELE} : pas de sauvegarde d'origine propre, rien fait")
            return 1
        msgs = construire(w[3])
        for m in msgs + (["ancienne version remplacée"] if ancien else []):
            print(f"trophée en valeur : {m}")
        if any("introuvable" in m for m in msgs):
            print("trophée en valeur : rien enregistré")
            return 1
        enregistrer(w)
    if not nb.DRY_RUN:
        with open(MARKER, "w", encoding="utf-8") as f:
            json.dump({"actif": True, "version": VERSION}, f)
    return 0


def cmd_retirer():
    if os.path.exists(MARKER) and not nb.DRY_RUN:
        os.remove(MARKER)
    o = hp.ouvrir(MODELE)
    if o is None or not marques(o[3]):
        print("rien à retirer")
        return 0
    bundle, obj, tt, t = o
    orig = original(bundle, obj)
    if orig is None:
        print(f"{MODELE} : pas de sauvegarde d'origine, rien fait (vérifier les fichiers du jeu dans Steam)")
        return 1
    obj.save_typetree(orig)
    sheet = original(bundle, obj, orig["inlineSheet"]["m_PathID"])
    if sheet is not None:
        t.styles.sh, t.styles.changed = sheet, True
        t.styles.save()
    nb._dirty.add(bundle)
    nb.save_all()
    print(f"{MODELE} : remis d'origine")
    return 0


def cmd_etat():
    o = hp.ouvrir(MODELE)
    if o is None:
        print(f"{MODELE} : introuvable")
        return 0
    noms = sorted({o[3].name(r) for r in marques(o[3])})
    print(f"{MODELE} : " + (f"appliqué ({', '.join(noms)} ; version actuelle v{VERSION})" if noms else "d'origine"))
    return 0


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "etat"
    if cmd == "appliquer":
        return cmd_appliquer()
    if cmd == "retirer":
        return cmd_retirer()
    if cmd == "si-actif":
        return cmd_appliquer() if os.path.exists(MARKER) else 0
    return cmd_etat()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
