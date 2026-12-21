"""[AJOUT KEVATOR] Écran « Traitement » (vacances / simulation) : les stats de mon championnat en bas à droite.

v3 / tuile v5 (2026-12-18, « les vacances, ça marche toujours pas ; mets plutôt des données intéressantes : meilleurs
buteurs, passeurs de la Premier League… ») : la tuile 8x4 montre CompetitionStatsTile_8x4 de FM pour le championnat de
mon club (comp = human.team.Club.Division).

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
from langue import texte as L  # noqa: E402

COMPOSITION = "ProcessingCardGridComposition"
DESCRIPTION_ADV = "TeamOrOppositionReportTileDescription"
DESCRIPTION_CAL = "CalendarTileDescription"
ID_ADV = "UIPickerKevatorAdversaire"   # m_elementID de notre tuile (= notre marque)
VERSION = 3
TUILE = "TeamOrOppositionReportTile_8x4"
VERSION_TUILE = 6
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


STATS = ("CompetitionStatsTile_8x4", "596b8f74a2826e44790aeb39bda80b7d")   # v5 : stats du championnat (FM)
CHEMIN_CHAMPIONNAT = "human.team.Club.Division"
CHEMIN_EQUIPE = "human.team"
TYPE_COMPETITION = 1145176089
TYPE_EQUIPE = 1145176088
# v6 : modèles de FM réutilisés (nom, GUID lu dans le conteneur du bundle des modèles)
PROCHAINS = ("SuggestedLineupCardUpcomingFixturesBlock", "86e701f6be95492449f30fa785c54d26")
PAGES = [("CompetitionStatsTile_4x4", "d3fcbf6d4a677f04ba7c8e098dd66ac0"),
         ("CompetitionsLeagueTableStagesTile_4x4", "3b1baa69cce98cc4ca72ea4eceadbd9f")]
TRAIT_V = ("layout-divider-solid-vertical", "e06a1ab43169d1c44bc53c2c069f44e1")
SOURCE_CARROUSEL = "LatestScoresAndLiveTableCarousel_4x2"


def construire_tuile(modele, t):
    """v6 (2026-12-21, « pour les vacances on peut faire mieux : mes 2 prochains matchs, pour voir s'ils sont
    rapprochés ; d'autres stats pour changer ») — la tuile 8x4 du bas, en deux :
    - à gauche « Mes prochains matchs » : le bloc de FM SuggestedLineupCardUpcomingFixturesBlock (« 3 matchs en N
      jours » = team.Next3FixturesDays, puis les prochains matchs = team.Next5Fixtures : dans combien de jours,
      adversaire, domicile / extérieur), team = human.team ;
    - un trait vertical de FM ;
    - à droite un carrousel de FM (BindableCarouselTileRoot de LatestScoresAndLiveTableCarousel_4x2 : on passe d'une
      page à l'autre ; FM garde la dernière page vue) : stats du championnat de mon club (CompetitionStatsTile_4x4 :
      meilleurs buteurs, passeurs...), puis classement (CompetitionsLeagueTableStagesTile_4x4, mon équipe en
      évidence) ; comp = human.team.Club.Division (le chemin de la v5, vu en jeu), team = human.team."""
    from club_histoire import Source
    import kevator_vitrine as kv
    racine = next((r for r in t.walk() if typ(t, r) == "ComponentElement"), None)
    switch = racine and next((k for k in t.children(racine) if typ(t, k) == "BindableSwitchElement"), None)
    instance = next((r for r in t.walk() if t.elem(r).get("m_TemplateAlias")), None)
    ve = next((r for r in t.walk() if typ(t, r) == "VisualElement"), None)
    corps = next((r for r in t.walk() if typ(t, r) == "SIText"), None)
    s = Source("PlayerMilestonesBlockSmallRow")
    remap = s.t and next((r for r in s.t.walk() if typ(s.t, r) == "BindingRemapper"), None)
    c = Source(SOURCE_CARROUSEL)
    carrousel = c.t and next((r for r in c.t.walk() if typ(c.t, r) == "BindableCarouselTileRoot"), None)
    if None in (racine, switch, instance, ve, corps, remap, carrousel):
        return ["tuile de FM : éléments introuvables (le jeu a changé ?)"]
    us = t.tt.setdefault("m_Usings", [])

    def modele_fm(parent, alias, guid, classes, css=None):
        i = t.clone_shallow(instance, parent)
        t.elem(i)["m_TemplateAlias"] = alias
        t.elem(i)["m_Classes"], t.elem(i)["m_RuleIndex"] = list(classes), -1
        t.sd(i)["templateId"] = alias
        t.sd(i)["name"], t.sd(i)["name_UxmlAttributeFlags"] = "", 0
        if css:
            t.styles.style(t, i, css)
        if not any(u.get("alias") == alias for u in us):
            us.append({"alias": alias, "path": guid, "asset": {"m_FileID": 0, "m_PathID": 0}})
        return i

    def remappe(parent, mappings, css):
        r = t.clone(remap, parent, None, src=s.t)
        for k in list(t.children(r)):
            t.remove(k)
        t.elem(r)["m_Classes"], t.elem(r)["m_RuleIndex"] = [], -1
        t.sd(r)["name"], t.sd(r)["name_UxmlAttributeFlags"] = "", 0
        t.sd(r)["Mappings"] = [{"m_serialisedType": 0, "from": de, "to": {"m_path": vers}, "type": {"id": ty}}
                               for de, vers, ty in mappings]
        t.styles.style(t, r, css)
        return r

    rangee = kv.boite(t, ve, racine, {"flex-direction": "row", "flex-grow": 1, "align-items": "stretch",
                                      "padding-top": 4, "padding-bottom": 4}, classes=["height-100-percent"])
    kids = t.elem(racine)["m_Children"]   # la rangée à la place de l'interrupteur de FM
    kids.remove({"rid": rangee})
    kids.insert(t.children(racine).index(switch), {"rid": rangee})
    # à gauche : mes prochains matchs
    gauche = remappe(rangee, [("team", CHEMIN_EQUIPE, TYPE_EQUIPE)],
                     {"width": {"unit": 2, "value": 38.0}, "flex-shrink": 0, "padding-left": 12, "padding-right": 12})
    kv.texte(t, corps, gauche, L("Mes prochains matchs", "My next matches"),
             ["body-large-16px-bold", "global-text-primary"], {"margin-bottom": 8})
    modele_fm(gauche, PROCHAINS[0], PROCHAINS[1], [])
    modele_fm(rangee, TRAIT_V[0], TRAIT_V[1], [], {"margin-left": 4, "margin-right": 4})
    # à droite : le carrousel de stats de mon championnat
    droite = remappe(rangee, [("comp", CHEMIN_CHAMPIONNAT, TYPE_COMPETITION), ("team", CHEMIN_EQUIPE, TYPE_EQUIPE)],
                     {"flex-grow": 1, "flex-shrink": 1})
    car = t.clone(carrousel, droite, None, src=c.t)
    for k in list(t.children(car)):
        t.remove(k)
    t.elem(car)["m_Classes"], t.elem(car)["m_RuleIndex"] = ["height-100-percent", "flex-grow-class"], -1
    t.sd(car)["SharedPersistenceID"], t.sd(car)["SharedPersistenceID_UxmlAttributeFlags"] = "KevatorVacances", 1
    for alias, guid in PAGES:
        modele_fm(car, alias, guid, ["carousel-page"])
    t.remove(switch)
    t.sd(racine)["name"], t.sd(racine)["name_UxmlAttributeFlags"] = f"{PREFIXE_TUILE}-v{VERSION_TUILE}", 1
    return [f"tuile {TUILE} : mes prochains matchs + carrousel (stats, classement) de mon championnat "
            f"(v{VERSION_TUILE})"]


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
