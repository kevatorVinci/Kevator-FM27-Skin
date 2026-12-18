"""[AJOUT KEVATOR] Fiche d'un manager (ou de tout membre du staff) : le palmarès d'abord.

v1 (2026-12-18, demande du joueur : « quand je clique sur un manager, je veux voir d'abord les trophées qu'il a gagnés,
pareil pour moi ») — page Vue d'ensemble de la fiche (compositions NonPlayerReportOverviewGridComposition-*,
ui-tileslayouts_assets_all.bundle) ; tuiles de FM seulement, déplacées / agrandies :
  Large (20 x 8)  : Jalons de carrière 8x4 (trophées, titres, récompenses, postes, avec le décompte par type) en haut
                    à gauche, carrière (clubs entraînés) 8x4 dessous, attributs 12x7 à droite.
                    (Relations, Projets et Biographie quittent cette page : ils restent dans les onglets de la fiche.)
  Standard (16x7) : Jalons 4x4 en haut à gauche, carrière 4x2 dessous, attributs 12x7 à droite.
  Small (12x7)    : inchangé (les attributs prennent toute la place).
Les jalons de FM n'ont pas la compétition (texte seulement) : pas d'image de trophée possible ici.
Toujours refait depuis l'ORIGINAL des compositions (backups\\) ; retirer = compositions d'origine.

Usage (jeu fermé) : kevator_manager_trophees.py appliquer [--dry-run] | retirer [--dry-run] | etat | si-actif
"""
import copy
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "commun"))
import chemins  # noqa: E402,F401
import sauvegarde_originaux as backup  # noqa: E402
import tuiles_grille as tg  # noqa: E402
import UnityPy  # noqa: E402

VERSION = 1
DRY_RUN = "--dry-run" in sys.argv
MARKER = os.path.join(backup.BACKUP_DIR, "kevator_manager_trophees.actif")
JALONS, CARRIERE, ATTRIBUTS = "PlayerMilestones", "NonPlayerReportOverviewHistory", "NonPlayerAttributes"
# composition : {tuile : (x, y, largeur, hauteur)} ; tuile absente = retirée de la page
PLANS = {
    "NonPlayerReportOverviewGridComposition-Large": {JALONS: (0, 0, 8, 4), CARRIERE: (0, 4, 8, 4),
                                                     ATTRIBUTS: (8, 0, 12, 7)},
    "NonPlayerReportOverviewGridComposition-Standard": {JALONS: (0, 0, 4, 4), CARRIERE: (0, 4, 4, 2),
                                                        ATTRIBUTS: (4, 0, 12, 7)},
}


def objets(env):
    return {o.path_id: o for o in env.objects}


def par_nom(objs, nom):
    return next((o for o in objs.values() if o.type.name == "MonoBehaviour" and tg.name_of(o) == nom), None)


def original_de(src_objs, o):
    x = src_objs.get(o.path_id)
    return x.read_typetree() if x is not None else None


def config(objs, desc_ref, w, h):
    od = objs.get(desc_ref["m_PathID"]) if desc_ref["m_FileID"] == 0 else None
    if od is None:
        return None
    return copy.deepcopy(next((c for c in od.read_typetree()["<Configurations>k__BackingField"]
                               if (c["Size"]["x"], c["Size"]["y"]) == (w, h)), None))


def construire(nom, tt, objs):
    plan = PLANS[nom]
    par_id = {c["m_elementID"]: c for c in tt["m_gridComponents"]}
    manque = [k for k in plan if k not in par_id]
    if manque:
        return f"{nom} : tuiles introuvables ({', '.join(manque)}), le jeu a changé ?"
    garde = []
    for k, (x, y, w, h) in plan.items():
        c = par_id[k]
        cfg = config(objs, c["m_configDescriptions"][0], w, h)
        if cfg is None:
            return f"{nom} : taille {w}x{h} introuvable pour {k} (le jeu a changé ?)"
        c["m_gridElementConfigs"] = [cfg]
        c["m_location"] = {"x": x, "y": y, "width": w, "height": h}
        c["m_minSize"] = {"x": w, "y": h}
        garde.append(c)
    tt["m_gridComponents"] = garde
    tt["m_placementBindings"] = [b for b in tt["m_placementBindings"] if b["m_elementID"] in plan]
    return None


def cmd_appliquer():
    src = backup.backup_path(tg.BUNDLE)
    if not os.path.exists(src):
        print("pas de sauvegarde d'origine des tuiles (backups\\), rien fait")
        return 1
    env = UnityPy.load(tg.BUNDLE)
    objs = objets(env)
    src_objs = objets(UnityPy.load(src))
    large = par_nom(objs, "NonPlayerReportOverviewGridComposition-Large")
    large_orig = large and original_de(src_objs, large)
    if large_orig is None:
        print("composition de la fiche (Large) introuvable, rien fait")
        return 1
    faits = []
    for nom in PLANS:
        o = par_nom(objs, nom)
        orig = o and original_de(src_objs, o)
        if orig is None:
            print(f"{nom} introuvable (le jeu a changé ?), rien fait")
            return 1
        tt = copy.deepcopy(orig)
        ids = {c["m_elementID"] for c in tt["m_gridComponents"]}
        for c in large_orig["m_gridComponents"]:   # tuiles absentes de cette composition : reprises de la Large
            if c["m_elementID"] in PLANS[nom] and c["m_elementID"] not in ids:
                tt["m_gridComponents"].append(copy.deepcopy(c))
                b = next((b for b in large_orig["m_placementBindings"] if b["m_elementID"] == c["m_elementID"]),
                         {"m_elementID": c["m_elementID"], "m_optionalConditions": [], "m_optionalConfigConditions": []})
                tt["m_placementBindings"].append(copy.deepcopy(b))
        err = construire(nom, tt, objs)
        if err:
            print(f"palmarès des managers : {err} ; rien enregistré")
            return 1
        faits.append((o, tt))
    for o, tt in faits:
        o.save_typetree(tt)
    data = env.file.save(packer="original")
    if DRY_RUN:
        print(f"(essai à blanc : rien écrit, {os.path.basename(tg.BUNDLE)} ferait {len(data) / 1e6:.2f} Mo)")
    else:
        backup.write_bundle(tg.BUNDLE, data)
        with open(MARKER, "w", encoding="utf-8") as f:
            json.dump({"actif": True, "version": VERSION}, f)
    print(f"palmarès des managers : jalons de carrière en tête de la fiche ({', '.join(n.split('-')[-1] for n in PLANS)}) (v{VERSION})")
    return 0


def pose(tt):
    """nos places : les jalons de carrière là où PLANS les met (FM ne les y met jamais)"""
    plan = PLANS.get(tt.get("m_Name"), {})
    c = next((c for c in tt["m_gridComponents"] if c["m_elementID"] == JALONS), None)
    if c is None or JALONS not in plan:
        return False
    l = c["m_location"]
    return (l["x"], l["y"], l["width"], l["height"]) == plan[JALONS]


def cmd_retirer():
    if os.path.exists(MARKER) and not DRY_RUN:
        os.remove(MARKER)
    src = backup.backup_path(tg.BUNDLE)
    env = UnityPy.load(tg.BUNDLE)
    objs = objets(env)
    src_objs = objets(UnityPy.load(src)) if os.path.exists(src) else {}
    fait = False
    for nom in PLANS:
        o = par_nom(objs, nom)
        if o is None or not pose(o.read_typetree()):
            continue
        orig = original_de(src_objs, o)
        if orig is None:
            print(f"{nom} : pas de sauvegarde d'origine, rien fait")
            continue
        o.save_typetree(orig)
        fait = True
        print(f"{nom} : remis d'origine")
    if not fait:
        print("palmarès des managers : rien à retirer")
        return 0
    data = env.file.save(packer="original")
    if not DRY_RUN:
        backup.write_bundle(tg.BUNDLE, data)
    return 0


def cmd_etat():
    env = UnityPy.load(tg.BUNDLE)
    objs = objets(env)
    for nom in PLANS:
        o = par_nom(objs, nom)
        print(f"  {nom} : " + ("introuvable" if o is None else f"activé (v{VERSION})" if pose(o.read_typetree())
                                else "d'origine"))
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
