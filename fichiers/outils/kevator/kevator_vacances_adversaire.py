"""[AJOUT KEVATOR] Écran « Traitement » (vacances / simulation) : le prochain adversaire en bas à droite.

v3 (2026-12-18, v2 vue en jeu : « t'as enlevé le calendrier, j'aimais bien ; le rapport d'équipe n'affiche rien ») :
  Messages (0,0 4x8) | Actualité 4x4 (4,0) + Calendrier 4x4 (8,0) / Adversaire 8x4 (4,4)
  tuile v4 : kevadv = human.NextManagedFixture.TeamOpponent (chemin de FM sur l'accueil, PortalAgendaMatchPreparation
  Widget ; la v3 passait par human.team.NextFixture.TeamOpponent, resté vide en jeu).

v2 (2026-12-18, v1 vue en jeu : « ça affiche le rapport de mon équipe ; je veux l'équipe adverse, son meilleur
buteur, son meilleur passeur, ses joueurs en forme, sa note moyenne ») : tuile 8x4 de FM (TeamOrOppositionReportTile_8x4 :
logo, forme sur 5 matchs, formation, meilleur buteur, meilleur passeur, meilleure note moyenne, actualité) À LA PLACE
du calendrier (4,4 8x4) ; dans ce modèle, team = prochain adversaire de mon équipe (team:human.team.NextFixture.
TeamOpponent) et contenu montré même sans rapport de recruteurs (hasReport = team.IsClub au lieu de team.HasTeamReport).
Ce modèle 8x4 ne sert ailleurs que dans la préparation de match (version tactile) et un portail de sélection (téléphone).
v1 (2026-12-18, demande du joueur : « quand je me mets en vacances, un bloc avec la prochaine équipe que je vais
affronter, son meilleur joueur, ses buts... ; laisse l'actualité ») — composition ProcessingCardGridComposition
(ui-tileslayouts_assets_all.bundle), grille 12 x 8 :
  avant : Messages (0,0 4x8) | Actualité (4,0 8x4) / Calendrier (4,4 8x4)
  après : Messages (0,0 4x8) | Actualité (4,0 8x4) / Calendrier 4x4 (4,4) | Rapport sur l'adversaire 4x4 (8,4)
La tuile est celle de FM (TeamOrOppositionReportTile_4x4 : logo, nom, forme, formation la plus utilisée, joueurs clés,
actualité de l'équipe), déjà prévue par FM dans les tuiles de cet écran (ProcessingCardGridElementSet), jamais placée.
Le calendrier passe à sa taille 4x4 de FM (même description, autre modèle).
Toujours refait depuis l'ORIGINAL de la composition (backups\\) ; retirer = composition d'origine.

Usage (jeu fermé) : kevator_vacances_adversaire.py appliquer [--dry-run] | retirer [--dry-run] | etat | si-actif
"""
import copy
import re
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "commun"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chemins  # noqa: E402,F401
import sauvegarde_originaux as backup  # noqa: E402
import tuiles_grille as tg  # noqa: E402
import UnityPy  # noqa: E402
import kevator_commun as kc  # noqa: E402
from hierarchie_pyramide import typ  # noqa: E402
from notes_installations import decode_args, encode_args  # noqa: E402

COMPOSITION = "ProcessingCardGridComposition"
DESCRIPTION_ADV = "TeamOrOppositionReportTileDescription"
DESCRIPTION_CAL = "CalendarTileDescription"
ID_ADV = "UIPickerKevatorAdversaire"   # m_elementID de notre tuile (= notre marque)
VERSION = 3
TUILE = "TeamOrOppositionReportTile_8x4"
VERSION_TUILE = 4
NOM_ADV = "kevadv"   # v3 : nom propre à l'adversaire (FM gardait son « team » : la v2 montrait mon équipe)
ADVERSAIRE = f"{NOM_ADV}:human.NextManagedFixture.TeamOpponent:team"
PREFIXE_TUILE = "UIPickerKevatorAdversaire"
DRY_RUN = "--dry-run" in sys.argv
MARKER = os.path.join(backup.BACKUP_DIR, "kevator_vacances_adversaire.actif")


def objets(env):
    return {o.path_id: o for o in env.objects}


def par_nom(objs, nom):
    return next((o for o in objs.values() if o.type.name == "MonoBehaviour" and tg.name_of(o) == nom), None)


def config(desc_tt, x, y):
    c = next((c for c in desc_tt["<Configurations>k__BackingField"] if (c["Size"]["x"], c["Size"]["y"]) == (x, y)), None)
    return copy.deepcopy(c)


def construire(tt, objs):
    adv = par_nom(objs, DESCRIPTION_ADV)
    if adv is None:
        return None, "description de la tuile de FM introuvable (le jeu a changé ?)"
    comps = {c["m_elementID"]: c for c in tt["m_gridComponents"]}
    cal, news = comps.get("Calendar"), comps.get("News Item Main")
    if cal is None or news is None:
        return None, "tuiles Calendar / News Item Main introuvables (le jeu a changé ?)"
    loc = lambda c: (c["m_location"]["x"], c["m_location"]["y"], c["m_location"]["width"], c["m_location"]["height"])
    if loc(cal) != (4, 4, 8, 4) or loc(news) != (4, 0, 8, 4):
        return None, "tuiles pas à la place attendue : le jeu a changé ?"
    c_adv = config(adv.read_typetree(), 8, 4)
    c_cal = config(objs[cal["m_configDescriptions"][0]["m_PathID"]].read_typetree(), 4, 4)
    c_news = config(objs[news["m_configDescriptions"][0]["m_PathID"]].read_typetree(), 4, 4)
    if None in (c_adv, c_cal, c_news):
        return None, "tailles 8x4 / 4x4 introuvables (le jeu a changé ?)"
    nouveau = copy.deepcopy(cal)
    nouveau["m_elementID"] = ID_ADV
    nouveau["m_configDescriptions"] = [{"m_FileID": 0, "m_PathID": adv.path_id}]
    nouveau["m_gridElementConfigs"] = [c_adv]
    news["m_location"]["width"], news["m_gridElementConfigs"] = 4, [c_news]
    cal["m_location"].update({"x": 8, "y": 0, "width": 4, "height": 4})
    cal["m_gridElementConfigs"] = [c_cal]
    for k in ("m_minSize",):
        if k in cal and isinstance(cal[k], dict):
            cal[k].update({"x": min(cal[k].get("x", 4), 4), "y": min(cal[k].get("y", 4), 4)})
        if k in news and isinstance(news[k], dict):
            news[k].update({"x": min(news[k].get("x", 4), 4), "y": min(news[k].get("y", 4), 4)})
    tt["m_gridComponents"].append(nouveau)
    for b in list(tt["m_placementBindings"]):
        if b["m_elementID"] == "Calendar":
            nb_ = copy.deepcopy(b)
            nb_["m_elementID"] = ID_ADV
            tt["m_placementBindings"].append(nb_)
    return tt, ("actualité 4x4 + calendrier 4x4 en haut, prochain adversaire 8x4 en bas "
                f"(meilleur buteur, passeur, note moyenne, forme) (v{VERSION})")


_SEG = re.compile(r"^(team)(?=$|\.)", re.I)


def renommer(chemin):
    """team / Team.X -> kevadv / kevadv.X (le reste tel quel)"""
    return _SEG.sub(NOM_ADV, chemin) if isinstance(chemin, str) else chemin


def renommer_octets(val):
    """chemins « team… » écrits dans les octets d'un argument (longueur sur 1 octet devant) -> « kevadv… »"""
    out, i, n = bytearray(), 0, 0
    while i < len(val):
        m = re.match(rb"[Tt]eam(?:\.[A-Za-z0-9_]+)*", val[i:])
        if m and i > 0 and val[i - 1] == len(m.group()) and (i < 2 or not chr(val[i - 2]).isalnum() or True):
            nouveau = renommer(m.group().decode()).encode()
            out[-1] = len(nouveau)
            out += nouveau
            i += len(m.group())
            n += 1
            continue
        out.append(val[i])
        i += 1
    return bytes(out), n


def construire_tuile(modele, t):
    """dans la tuile 8x4 de FM : l'équipe montrée = prochain adversaire de mon équipe (nom kevadv dans toute la
    tuile), contenu montré même sans rapport des recruteurs"""
    racine = next((r for r in t.walk() if typ(t, r) == "ComponentElement"), None)
    if racine is None:
        return ["élément racine de la tuile introuvable (le jeu a changé ?)"]
    remap = setter = None
    for k in t.children(racine):
        for p in t.elem(k).get("m_Properties") or []:
            if p.get("name") == "mappings" and "teamrequestingreport:human.team:team" in p.get("value", ""):
                remap = p
            if p.get("name") == "bind-funcs" and "team.HasTeamReport" in p.get("value", ""):
                setter = p
    if remap is None or setter is None:
        return ["liens de la tuile (teamrequestingreport / team.HasTeamReport) introuvables (le jeu a changé ?)"]
    setter["value"] = setter["value"].replace("team.HasTeamReport", "team.IsClub")
    compte = {"chemins": 0, "octets": 0, "liens": 0}

    def fouiller(x):
        if isinstance(x, dict):
            for k, v in list(x.items()):
                if k == "m_path" and isinstance(v, str) and renommer(v) != v:
                    x[k] = renommer(v)
                    compte["chemins"] += 1
                elif k == "m_argumentBytes" and isinstance(v, list) and v:
                    args = decode_args(v)
                    total = 0
                    for a in args:
                        a[1], n = renommer_octets(a[1])
                        total += n
                    if total:
                        x[k] = encode_args(args)
                        compte["octets"] += total
                elif k == "m_Properties" and isinstance(v, list):
                    for p in v:
                        val = p.get("value")
                        if not isinstance(val, str):
                            continue
                        if p.get("name") == "mappings":   # nom:chemin:type -> seul le chemin change
                            parts = []
                            for m in val.split(","):
                                bouts = m.split(":")
                                if len(bouts) == 3:
                                    bouts[1] = renommer(bouts[1])
                                parts.append(":".join(bouts))
                            nv = ",".join(parts)
                        else:
                            nv = re.sub(r'("m_value"\s*:\s*")([Tt]eam(?:\.[A-Za-z0-9_]+)*)"',
                                        lambda m: m.group(1) + renommer(m.group(2)) + '"', val)
                        if nv != val:
                            p["value"] = nv
                            compte["liens"] += 1
                else:
                    fouiller(v)
        elif isinstance(x, list):
            for v in x:
                fouiller(v)

    for r in t.tt["references"]["RefIds"]:
        fouiller(r.get("data") or {})
    remap["value"] = remap["value"] + "," + ADVERSAIRE
    t.sd(racine)["name"], t.sd(racine)["name_UxmlAttributeFlags"] = f"{PREFIXE_TUILE}-v{VERSION_TUILE}", 1
    return [f"tuile {TUILE} : prochain adversaire sous le nom {NOM_ADV} ({compte['chemins']} chemins, "
            f"{compte['octets']} arguments, {compte['liens']} liens renommés) (v{VERSION_TUILE})"]


TUILE_OPTION = kc.Option("kevator_vacances_tuile", "adversaire en vacances (tuile)", [TUILE], PREFIXE_TUILE, VERSION_TUILE,
                         construire_tuile)


def ouvrir():
    env = UnityPy.load(tg.BUNDLE)
    objs = objets(env)
    o = par_nom(objs, COMPOSITION)
    return env, objs, o


def original_tt(o):
    src = backup.backup_path(tg.BUNDLE)
    if not os.path.exists(src):
        return None
    for x in UnityPy.load(src).objects:
        if x.path_id == o.path_id:
            return x.read_typetree()
    return None


def pose(tt):
    """v3 posée : adversaire 8x4 ET calendrier gardé (4x4 en haut à droite)"""
    ids = {c["m_elementID"]: c for c in tt["m_gridComponents"]}
    return ID_ADV in ids and "Calendar" in ids and ids["Calendar"]["m_location"]["y"] == 0


def ecrire(env):
    data = env.file.save(packer="original")
    if DRY_RUN:
        print(f"(essai à blanc : rien écrit, {os.path.basename(tg.BUNDLE)} ferait {len(data) / 1e6:.2f} Mo)")
    else:
        backup.write_bundle(tg.BUNDLE, data)


def cmd_appliquer():
    if TUILE_OPTION.appliquer() != 0:
        return 1
    if os.path.exists(TUILE_OPTION.marker):
        os.remove(TUILE_OPTION.marker)   # un seul marqueur : celui de cette option
    env, objs, o = ouvrir()
    if o is None:
        print(f"{COMPOSITION} introuvable (le jeu a changé ?), rien fait")
        return 1
    if pose(o.read_typetree()):
        print("adversaire en vacances : déjà appliqué")
    else:
        orig = original_tt(o)
        if orig is None:
            print("pas de sauvegarde d'origine des tuiles (backups\\), rien fait")
            return 1
        tt, msg = construire(copy.deepcopy(orig), objs)
        print(f"adversaire en vacances : {msg}")
        if tt is None:
            return 1
        o.save_typetree(tt)
        ecrire(env)
    if not DRY_RUN:
        with open(MARKER, "w", encoding="utf-8") as f:
            json.dump({"actif": True, "version": VERSION}, f)
    return 0


def cmd_retirer():
    if os.path.exists(MARKER) and not DRY_RUN:
        os.remove(MARKER)
    TUILE_OPTION.retirer()
    env, objs, o = ouvrir()
    if o is None or not any(c["m_elementID"] == ID_ADV for c in o.read_typetree()["m_gridComponents"]):
        print("adversaire en vacances : rien à retirer")
        return 0
    orig = original_tt(o)
    if orig is None:
        print("pas de sauvegarde d'origine des tuiles, rien fait (vérifier les fichiers du jeu dans Steam)")
        return 1
    o.save_typetree(orig)
    ecrire(env)
    print(f"{COMPOSITION} : remis d'origine")
    return 0


def cmd_etat():
    TUILE_OPTION.etat()
    env, objs, o = ouvrir()
    if o is None:
        print(f"  {COMPOSITION} : introuvable")
    else:
        tt = o.read_typetree(); print(f"  {COMPOSITION} : " + ("activé (v3)" if pose(tt) else "ancienne version" if any(c["m_elementID"] == ID_ADV for c in tt["m_gridComponents"]) else "d'origine"))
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
