"""[AJOUT KEVATOR] Page d'un club, bloc « Équipe première » : la compo type sur un terrain d'abord, l'effectif en 2e onglet.

v1 (2026-12-18, demande du joueur : « leur compo type... je préfère d'abord voir la compo et après cliquer pour voir
l'effectif ») — modèle ClubSiteBlock (page club, déjà refaite par l'option club_page_bas de l'app) :
- sous le titre « Équipe première » (lien de FM, gardé), des onglets de FM (TabGroup recopié de
  TeamReportExpectedFormationBlock_8x8) : « Compo type » | « Effectif » ;
- « Compo type » (ouvert d'office) = terrain de FM du meilleur onze de l'équipe (team.BestXI : celui du « pack de
  bienvenue » de FM, bloc #Pitch de WelcomePackBestXIBlock), joueurs à leur poste ;
- « Effectif » = la liste de FM (StreamedTable tactic.SquadPlayers), déplacée telle quelle dans l'onglet.
Travaille sur le modèle TEL QU'IL EST (après club_page_bas) : retirer remet la liste à sa place et enlève nos pièces.
Si l'app refait la page club (elle repart de l'original), relancer Kevator (si-actif) remet la compo.

v2 (2026-12-18, v1 vue en jeu : terrain vide, énorme, posé sur « À propos ») : terrain du « onze attendu » du rapport
d'équipe de FM (bloc #Frame-panel de TeamReportExpectedTacticsBlock_12x6, team.ExpectedTactic.players : joueurs à
leur poste, aussi pour les autres clubs ; team.BestXI restait vide), couché (gardien à gauche) comme le onze de
légende de club_vue_ensemble, dans une boîte de HAUTEUR_TERRAIN px qui coupe ce qui dépasse.

v7 (2026-12-21, « quand je clique sur compo, enlève les trucs en bas en mode à propos, budget, finance, et mets juste
le 11 probable ») : le bloc « À propos / Budgets / Finances » de l'app (UIPickerClubBasBudgets) et son trait passent dans
l'onglet « Effectif », sous la liste ; « Compo type » n'a plus que le terrain, sur toute la hauteur de la colonne (avant :
600 px dans une demi-colonne, il débordait sur « À propos »).

v6 (2026-12-18, v5 en jeu : « c'est ultra bien » mais le terrain déborde sur À propos / Budgets / Finances et la
colonne de droite (formation, style…) « c'est n'importe quoi ») : seulement le terrain du onze probable, vertical,
dans une boîte de 600 px.

v5 (2026-12-18, v4 en jeu : la page club PLANTAIT ; Player.log : NullReferenceException dans
NavigableLink.SetupElement, notre lien autour de la photo, sans texte) : joueur du terrain de FM d'origine (maillot +
nom cliquable vers la fiche), bloc moins haut (420 px). « Minimaliste : la compo et le nom des joueurs, cliquables. »

v4 (2026-12-18, v3 vue en jeu : maillots sur le terrain mais posé sur « À propos » ; « mets la tête des joueurs,
leur nom en bas, que je puisse cliquer ; prends plus de place ») : bloc « composition probable » de FM (aperçu de saison),
500 px ; chaque joueur = sa photo (cliquable) et son nom (cliquable) dessous.

v3 (2026-12-18, v2 vue en jeu : « on ne voit toujours pas le 11 de base » ; le onze attendu dépend des rapports des
recruteurs) : tuile tactique entière de FM (TacticsInPossessionTile_Phone_4x4, instance du modèle) : elle attend team et
tactic, que la page club fournit déjà (la liste de l'effectif lit tactic.SquadPlayers) ; terrain, titulaires à leur poste,
formation et style.

Usage (jeu fermé) : kevator_club_compo.py appliquer [--dry-run] | retirer [--dry-run] | etat | si-actif
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kevator_commun as kc  # noqa: E402
import notes_au_lieu_des_libelles as nb  # noqa: E402
import sauvegarde_originaux as backup  # noqa: E402
import hierarchie_pyramide as hp  # noqa: E402
from hierarchie_pyramide import typ  # noqa: E402
from club_histoire import Originale, Source, copier  # noqa: E402
from langue import texte as L  # noqa: E402

# =====================================================================================================
#  RÉGLAGES
# =====================================================================================================
HAUTEUR_MINI = 440      # px ; v7 : le terrain prend toute la hauteur libre, jamais moins (v6 : 600 px fixes)
LARGEUR_TERRAIN = 380   # px
ONGLETS = (L("Compo type", "Usual XI"), L("Effectif", "Squad"))
# =====================================================================================================

MODELE = "ClubSiteBlock"
BLOC = "FirstTeam"
BUDGETS = "UIPickerClubBasBudgets"      # bloc « À propos / Budgets / Finances » de l'option club_page_bas de l'app
SOURCE_ONGLETS = "TeamReportExpectedFormationBlock_8x8"
# v4 : bloc « composition probable » de l'aperçu de saison (team.projectedlineup : terrain + formation, style, pressing,
# âge moyen) ; ses joueurs (MARQUEUR) réécrits : photo cliquable + nom cliquable dessous
TUILE_TACTIQUE = ("SeasonPreview_TeamPredictedLineupBlock", "bf14a27f206d0b84c839e351fd62dc2f")
MARQUEUR = "_data_display-overview-pitch-indicator-large-teamlineup"   # joueur du terrain (aperçu de saison seulement)
SOURCE_PHOTO = "PlayerIndicatorBestXICard"   # BindingRemapper person + modèle thumbnails-alt-person-picture
PHOTO = 46   # px
VERSION = 7
PREFIXE = "UIPickerKevatorCompo"
AUCUN = 6   # mot-clé None (display: none), comme club_vue_ensemble
MARQUE = f"{PREFIXE}-v{VERSION}"
MARKER = os.path.join(backup.BACKUP_DIR, "kevator_club_compo.actif")


def premier(t, pred, racine=None):
    return next((r for r in t.walk(racine) if pred(r)), None)


def deplacer(t, r, parent, index=None):
    ancien = t.parent[r]
    t.elem(ancien)["m_Children"] = [k for k in t.elem(ancien)["m_Children"] if k["rid"] != r]
    kids = t.elem(parent)["m_Children"]
    kids.insert(len(kids) if index is None else index, {"rid": r})
    t.elem(r)["m_Parent"] = {"rid": parent}
    t.parent[r] = parent


def nos_pieces(t):
    return [r for r in t.walk() if t.name(r).startswith(PREFIXE)]


def liste(t, racine):
    return premier(t, lambda r: typ(t, r) == "StreamedTable" and t.binding(r) == "tactic.SquadPlayers", racine)


def texte_fixe(t, r, s):
    d = t.sd(r)
    d["text"], d["text_UxmlAttributeFlags"], d["DebugDisplay"] = s, 1, s
    b = d.get("TextBinding")
    if isinstance(b, dict):
        b["m_kind"] = 0
        b["m_direct"]["Path"]["m_path"] = ""


def defaire(t):
    """remet la liste de FM à sa place et enlève nos pièces ; True si quelque chose a changé"""
    fait = False
    pieces = set(nos_pieces(t))

    def au_dessus(r):
        p = t.parent.get(r)
        while p is not None:
            if p in pieces:
                return True
            p = t.parent.get(p)
        return False

    for r in [x for x in pieces if not au_dessus(x)]:
        effectif = premier(t, lambda k: t.name(k) == f"{PREFIXE}-effectif", r)
        if effectif is not None:   # v7 : le trait et « À propos » reviennent sous le bloc de l'effectif
            bloc = t.parent[r]
            for k in [x for x in t.children(effectif) if not t.name(x).startswith(PREFIXE)][::-1]:
                deplacer(t, k, t.parent[bloc], t.children(t.parent[bloc]).index(bloc) + 1)
        lst = liste(t, r)
        if lst is not None:
            p = t.parent[r]
            deplacer(t, lst, p, t.children(p).index(r))
        t.remove(r)
        fait = True
    return fait


def construire(t):
    bloc = premier(t, lambda r: t.name(r) == BLOC)
    if bloc is None:
        return None, f"bloc {BLOC} introuvable (le jeu ou la page club a changé ?)"
    lst = next((k for k in t.children(bloc) if typ(t, k) == "StreamedTable"), None)
    so = Originale(SOURCE_ONGLETS)
    onglets = so.t and premier(so.t, lambda r: typ(so.t, r) == "TabGroup")
    manque = [n for n, x in (("liste de l'effectif", lst), (SOURCE_ONGLETS, onglets))
              if x is None]
    if manque:
        return None, f"introuvable : {', '.join(manque)} (le jeu a changé ?)"

    tg = copier(t, so, onglets, bloc, t.children(bloc).index(lst))
    t.sd(tg)["name"], t.sd(tg)["name_UxmlAttributeFlags"] = MARQUE, 1
    t.styles.style(t, tg, {"flex-grow": 1})
    boutons = [r for r in t.walk(tg) if typ(t, r) == "SIButton"]
    switch = premier(t, lambda r: typ(t, r) == "SwitchElement", tg)
    if len(boutons) != 2 or switch is None or len(t.children(switch)) != 2:
        return None, "onglets de FM introuvables (le jeu a changé ?)"
    for b, s in zip(boutons, ONGLETS):
        txt = premier(t, lambda r: typ(t, r) == "SIText", b)
        if txt is not None:
            texte_fixe(t, txt, s)
    for k in list(t.children(switch)):
        t.remove(k)
    x = switch
    while x != bloc:   # des onglets au contenu : toute la hauteur de la colonne
        t.styles.style(t, x, {"flex-grow": 1, "flex-shrink": 1, "min-height": 0})
        x = t.parent[x]
    # onglet 1 : la compo type = tuile tactique de FM (attend team et tactic, fournis par la page club)
    p = kc.vide(t, bloc, switch, f"{PREFIXE}-terrain")
    t.styles.style(t, p, {"flex-grow": 1, "flex-shrink": 1, "min-height": HAUTEUR_MINI, "overflow": "hidden",
                          "margin-top": 8, "width": kc.CENT})
    # v6 : le bloc de FM recopié entier (ses liaisons de données suivent), colonne de droite cachée, terrain debout
    src = Originale(TUILE_TACTIQUE[0])
    racine = src.t and premier(src.t, lambda r: typ(src.t, r) == "ComponentElement")
    if racine is None:
        return None, f"{TUILE_TACTIQUE[0]} introuvable (le jeu a changé ?)"
    r = copier(t, src, racine, p)
    t.sd(r)["name"], t.sd(r)["name_UxmlAttributeFlags"] = f"{PREFIXE}-tuile", 1
    t.styles.style(t, r, {"flex-grow": 1, "width": kc.CENT, "height": kc.CENT})
    panneau = premier(t, lambda k: typ(t, k) == "FMTacticsPanel", r)
    if panneau is None:
        return None, "terrain (FMTacticsPanel) introuvable dans la copie"
    for k in list(t.walk(r)):
        if t.name(k) == "RHS" or t.elem(k).get("m_TemplateAlias") == "layout-divider-solid-vertical":
            t.styles.style(t, k, {"display": AUCUN})
    sdp = t.sd(panneau)
    for champ, val in (("Orientation", 0), ("FillAllAvailableSpace", 1)):   # 0 = debout
        sdp[champ], sdp[champ + "_UxmlAttributeFlags"] = val, 1
    x = panneau
    while x != r:   # le terrain et ses parents : toute la hauteur, largeur LARGEUR_TERRAIN centrée
        t.styles.style(t, x, {"flex-grow": 1, "flex-shrink": 1, "min-height": 0, "min-width": 0})
        x = t.parent[x]
    t.styles.style(t, panneau, {"width": LARGEUR_TERRAIN, "max-width": kc.CENT, "align-self": "center"})
    # onglet 2 : l'effectif de FM, puis « À propos / Budgets / Finances » (déplacé avec le trait qui le précède)
    e = kc.vide(t, bloc, switch, f"{PREFIXE}-effectif")
    t.styles.style(t, e, {"flex-grow": 1, "flex-shrink": 1, "min-height": 0, "width": kc.CENT})
    q = kc.vide(t, bloc, e, f"{PREFIXE}-liste")   # la liste et « À propos » : la moitié de la hauteur chacun, comme avant
    t.styles.style(t, q, {"flex-grow": 1, "flex-shrink": 1, "flex-basis": 0, "min-height": 0, "overflow": "hidden",
                          "width": kc.CENT})
    deplacer(t, lst, q)
    colonne = t.parent[bloc]
    freres = t.children(colonne)
    bas = next((k for k in freres if t.name(k) == BUDGETS), None)
    if bas is not None:
        i = freres.index(bas)
        for k in freres[freres.index(bloc) + 1:i + 1]:
            deplacer(t, k, e)
    return tg, (f"onglets « {ONGLETS[0]} » (terrain sur toute la hauteur) | « {ONGLETS[1]} »"
                f"{' + À propos / Budgets / Finances' if bas is not None else ''} (v{VERSION})")


def construire_marqueur(modele, t):
    """joueur du terrain de la composition probable : photo cliquable à la place du maillot, nom dessous"""
    maillot = next((r for r in t.walk() if typ(t, r) == "FMTacticsShirt"), None)
    lien = next((r for r in t.walk() if typ(t, r) == "NavigableLink"), None)
    s = Source(SOURCE_PHOTO)
    remap = s.t and next((r for r in s.t.walk() if typ(s.t, r) == "BindingRemapper" and any(
        (m.get("to") or {}).get("m_path") == "position.BestPlayer" for m in s.t.sd(r).get("Mappings") or [])), None)
    if None in (maillot, lien, remap):
        return ["joueur du terrain : maillot / lien / photo de FM introuvables (le jeu a changé ?)"]
    rangee = t.parent[maillot]
    for k in list(t.children(rangee)):   # écusson du club (isTeamSpecific) et maillot : remplacés par la photo
        t.remove(k)
    l = t.clone_shallow(lien, rangee)
    t.elem(l)["m_Classes"], t.elem(l)["m_RuleIndex"] = [], -1
    t.sd(l)["name"], t.sd(l)["name_UxmlAttributeFlags"] = f"{PREFIXE}Joueur-v{VERSION_JOUEUR}", 1
    t.styles.style(t, l, {"width": PHOTO, "height": PHOTO, "border-radius": PHOTO / 2, "overflow": "hidden",
                          "background-color": (0, 0, 0, 0.35), "margin-bottom": 2})
    r = copier(t, s, remap, l)
    t.sd(r)["Mappings"] = [dict(m, to={"m_path": "position.Player"}) for m in t.sd(r)["Mappings"]]
    t.styles.style(t, r, {"width": PHOTO, "height": PHOTO})
    for k in t.walk(r):
        if k != r and t.elem(k).get("m_TemplateAlias"):
            t.styles.style(t, k, {"width": PHOTO, "height": PHOTO})
    return [f"joueur du terrain : photo {PHOTO} px cliquable + nom"]


VERSION_JOUEUR = 1
JOUEUR = kc.Option("kevator_club_compo_joueur", "compo type (photos)", [MARQUEUR], f"{PREFIXE}Joueur",
                   VERSION_JOUEUR, construire_marqueur)


def ecrire(o):
    bundle, obj, tt, t = o
    t.finish()
    t.styles.save()
    obj.save_typetree(tt)
    nb._dirty.add(bundle)
    nb.save_all()


def cmd_appliquer():
    JOUEUR.retirer()   # v5 : la photo cliquable de la v4 faisait planter FM (NavigableLink sans texte) : joueur d'origine
    o = hp.ouvrir(MODELE)
    if o is None:
        print(f"{MODELE} introuvable, rien fait")
        return 1
    t = o[3]
    if any(t.name(r) == MARQUE for r in nos_pieces(t)):
        print(f"compo type : déjà appliqué (v{VERSION})")
    else:
        defaire(t)
        r, msg = construire(t)
        print(f"compo type : {msg}")
        if r is None:
            print("compo type : rien enregistré")
            return 1
        ecrire(o)
    if not nb.DRY_RUN:
        with open(MARKER, "w", encoding="utf-8") as f:
            json.dump({"actif": True, "version": VERSION}, f)
    return 0


def cmd_retirer():
    if os.path.exists(MARKER) and not nb.DRY_RUN:
        os.remove(MARKER)
    JOUEUR.retirer()
    o = hp.ouvrir(MODELE)
    if o is None or not defaire(o[3]):
        print("compo type : rien à retirer")
        return 0
    ecrire(o)
    print(f"{MODELE} : liste de l'effectif remise, compo type retirée")
    return 0


def cmd_etat():
    JOUEUR.etat()
    o = hp.ouvrir(MODELE)
    if o is None:
        print(f"  {MODELE} : introuvable")
        return 0
    p = nos_pieces(o[3])
    print(f"  {MODELE} : " + (f"activé (v{VERSION})" if any(o[3].name(r) == MARQUE for r in p) else
                              "ancienne version" if p else "d'origine"))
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
