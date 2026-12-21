"""[AJOUT KEVATOR] Vitrine des trophées sous la biographie : ma page Historique (Portail > Carrière > Historique) et
la page Carrière de n'importe quelle personne (coachs, joueurs, staff).

v2 (2026-12-21, demande du joueur : « regarde dans la biographie, ils mettent tout ce que tu as gagné… tu as juste à
mettre tes trophées… que je puisse dérouler avec la souris ») :
- FM écrit les titres dans la biographie : « …team won the FA Community Shield consecutively between 2031 and 2033,
  won the Carabao Cup in 2031, …, the Premier League in 2032 and 2033 and the UEFA Champions League in 2031. »
- Une fonction de FM inutilisée (BindMaskToSwitch) est réécrite en « lecteur de biographie », appelée UNE fois par
  page par un BindingSetter de FM (comme le calendrier des vacances) : une boucle (nœud Loop de FM) lit le texte lettre
  par lettre ; dans chaque phrase « won the … . » elle prend chaque nom de compétition (après « the », jusqu'à « in »,
  « consecutively », « and » ou la virgule), le reconnaît par son début (COMPETITIONS), puis compte les années qui
  suivent (« in 2032 and 2033 » = 2 ; « consecutively between 2031 and 2033 » = 3 ; sans année = 1). Elle écrit le
  nombre de chaque compétition dans une variable du BindingSetter (kevatorvit<n°>, 0 à 10) et kevatorvitrine = 1 si
  au moins un trophée.
- Chaque compétition : un interrupteur de FM (BindableSwitchElement, sa fonction d'origine BindIndexToSwitch) sur sa
  variable : 0 = rien, k = son vrai trophée empilé (« fusionné ») k fois (5 au plus), le vrai nombre dessous, son nom.
- Une 2e fonction inutilisée (SetStaticColourOfSegmentedGraph) est réécrite en « image fixe » : SetImageOrHide de FM
  avec « continent_<n° de la compétition> », l'image du pack FMVE Trophies (graphics/pictures/continent/<n°>/logo).
- La vitrine est DANS la zone qui défile de la biographie, juste après le texte : rien n'est superposé ni écrasé.
Limites : biographie en anglais (la langue du jeu du joueur) ; une compétition hors de COMPETITIONS est ignorée ; les
titres gagnés comme joueur (« he won the … ») comptent aussi ; 2 séries « consecutively » de la même compétition dans
la même phrase : seule la 2e est comptée en entier.
v1 (même jour) : trophées dorés identiques + nombres (Manager.TotalTrophiesWins vide dans MyHistoryBlock) : abandonnée.

Usage (jeu fermé) : kevator_vitrine.py appliquer | retirer | etat | si-actif [--dry-run]
"""
import copy
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kevator_commun as kc  # noqa: E402
import salle_trophees as st  # noqa: E402
import elements  # noqa: E402
from arbre import no_styles, PROPRIETES  # noqa: E402
from notes_installations import text_static, text_direct, decode_args, encode_args, _enc_varint  # noqa: E402
from langue import texte as L  # noqa: E402

PROPRIETES.setdefault("flex-wrap", (131086, 7))   # StylePropertyId.FlexWrap (entre FlexShrink 131085 et Height 131087)

VERSION = 4
PREFIXE = "UIPickerKevatorVitrine"
nb, hp = kc.nb, kc.hp

# ---------- les deux pages : modèle -> (chemin de la biographie, message sans trophée ou None) ----------
PAGES = {
    "MyHistoryBlock": ("Manager.PlayerBiographyDescription",
                       L("Palmarès : pas encore de trophée.", "Honours: no trophy yet.")),
    "PersonBiographyBlock": ("Person.PlayerBiographyDescriptionBody", None),
}

# ---------- les compétitions : (n° FM, débuts de nom dans la biographie anglaise, nom affiché) ----------
# n° = ceux du pack FMVE Trophies (TROPHY<n°>.png -> continent/<n°>/logo), vérifiés sur les images le 2026-12-21.
# Un nom est pris après « the » : « the The Emirates FA Cup » -> « The Emirates FA Cup ». « 2. Bundesliga »,
# « Russian Premier League »… ne commencent pas pareil : ignorés.
COMPETITIONS = [
    (1301394, ("UEFA Champions League", "Champions League"), L("Ligue des champions", "Champions League")),
    (11, ("Premier League",), "Premier League"),
    (1301426, ("The Emirates FA Cup", "Emirates FA Cup", "FA Cup"), "FA Cup"),
    (1301427, ("Carabao Cup", "EFL Cup"), "Carabao Cup"),
    (121092, ("FIFA Club World Cup", "Club World Cup"), L("Coupe du monde des clubs", "Club World Cup")),
    (2000182343, ("FIFA Intercontinental Cup", "Intercontinental Cup"),
     L("Coupe intercontinentale", "Intercontinental Cup")),
    (1301397, ("UEFA Super Cup",), L("Supercoupe d'Europe", "UEFA Super Cup")),
    (1301396, ("UEFA Europa League", "Europa League"), L("Ligue Europa", "Europa League")),
    (31051584, ("UEFA Conference League", "UEFA Europa Conference League", "Conference League"),
     L("Ligue Conférence", "Conference League")),
    (1301428, ("FA Community Shield", "Community Shield"), "Community Shield"),
    (12, ("Sky Bet Championship", "EFL Championship"), "Championship"),
    (13, ("Sky Bet League One", "EFL League One", "League One"), "League One"),
    (14, ("Sky Bet League Two", "EFL League Two", "League Two"), "League Two"),
    (22, ("Bundesliga",), "Bundesliga"),
    (1301410, ("DFB-Pokal", "DFB Cup"), "DFB-Pokal"),
    (67, ("LALIGA", "LaLiga", "La Liga", "Spanish First Division"), "LaLiga"),
    (1301422, ("Copa del Rey",), "Copa del Rey"),
    (32, ("Serie A",), "Serie A"),
    (1301412, ("Coppa Italia",), "Coppa Italia"),
    (16, ("Ligue 1",), "Ligue 1"),
]
VAR_PORTE = "kevatorvitrine"     # variables du BindingSetter (minuscules, comme celles de FM)
# diagnostic (v3, affiché sous « pas encore de trophée ») : étape (1 lancé, 2 biographie reçue, 3 texte nettoyé,
# 4 lecture, 5 fin de lecture, 6 écrit), mode de SubString (1 fin exclue, 2 incluse, 3 longueur, 9 inconnu),
# lettres lues, phrases de titres, noms de compétition reconnus
DIAG = [f"kevatordiag{k}" for k in range(1, 6)]
VAR_TOTAL = "kevatortotal"   # v4 : nombre total de trophées (sans plafond), pour le menu de la partie en ligne
DEBUTS = ["won the ", "win the ", "lifted the ", "claimed the ", "clinched the "]     # une phrase de titres commence
FINS = [" finished ", " runners-up", " lost ", " reached "]             # …et s'arrête (finales perdues)
ANNULE = [" Manager", " Player", " Team of", " Golden"]                 # après un nom : une récompense


def var_comp(comp):
    return f"kevatorvit{comp}"


VARIANTES = 10          # variante k = k trophées (la dernière : « 10+ »)
EMPILES = 5             # images superposées au plus
IMG_L, IMG_H, CHEVAUCHE = 54, 70, -34     # px ; CHEVAUCHE : marge gauche des images suivantes
OR = (0.85, 0.66, 0.22)

# ---------- les fonctions visuelles de FM réécrites ----------
FONCTIONS = os.path.join(nb.AA, "ui-visualfunctions_assets_all.bundle")
FN_LECTEUR = ("938908cdbe1118e49952cd9af7e6fc3e", "BindMaskToSwitch", f"{PREFIXE}Lecteur-v{VERSION}")
FN_IMAGE = ("a39e9c52f0b237047a31974ec4b2850f", "SetStaticColourOfSegmentedGraph", f"{PREFIXE}Image-v{VERSION}")
FN_INDEX = "92b9d808851544d4b9aba5812a8717f7"      # BindIndexToSwitch de FM (celle de l'interrupteur recopié)
# fonctions de FM d'où viennent les modèles de nœuds (jamais les 2 réécrites : renommées, on ne les retrouverait plus)
MODELES_NOEUDS = ["BindStringToVisible", "BindReferencesToVisible", "BindSITextAndSubString",
                  "BindSIDropdown-InitSelectionFromLastIndex", "BindListItemUsingIndexToDestination",
                  "BindSwitchFromIconKeysCount", "BindStringIsNullOrEmptyToSwitch", "BindSITextTwoListCount",
                  "BindSIImage", "BindListItemsCountWithOffsetToDestination"]
EGAL, SUPERIEUR = 2, 4          # GeneralVisualFunction.ComparisonOperator (comme salle_trophees / club_page_bas)
TOURS = 6000                    # lettres lues au plus (la boucle ne fait plus rien après la fin du texte)
FIN = "~"                       # ajouté 64 fois au bout du texte : la lecture s'arrête au 1er
TYPE_ARG_CHEMIN = b"SI.VisualScripting.GenericVisualArg`1[SI.Bindable.BindingPath]"


def _id():
    return {"m_idBytes": list(os.urandom(16))}


def _zero():
    return {"m_idBytes": [0] * 16}


def _graphes(noms):
    """{nom: (objet, typetree)} des fonctions visuelles de FM voulues (bundle actuel)"""
    voulus, out = set(noms), {}
    for o in nb.env_of(FONCTIONS).objects:
        if o.type.name != "MonoBehaviour":
            continue
        try:
            n = o.peek_name()
        except Exception:
            continue
        if n in voulus and n not in out:
            out[n] = (o, o.read_typetree())
    return out


def _par_guid(guid):
    env = nb.env_of(FONCTIONS)
    par_pid = {o.path_id: o for o in env.objects}
    for o in env.objects:
        if o.type.name == "AssetBundle":
            for k, v in o.read_typetree()["m_Container"]:
                if k.lower() == guid:
                    return par_pid.get(v["asset"]["m_PathID"])
    return None


class Graphe:
    """une fonction visuelle refaite de zéro sur l'identité d'une fonction de FM (cible : son typetree d'origine), avec
    des nœuds recopiés des fonctions de FM (mêmes classes, mêmes champs) ; tout est rattaché au m_id de la cible"""

    def __init__(self, cible, modeles, nom):
        self.g = copy.deepcopy(cible)
        self.gid = copy.deepcopy(cible["m_id"])
        self.g["m_Name"] = self.g["m_name"] = nom
        self.g["m_inputs"], self.g["m_outputs"], self.g["m_variables"], self.g["m_nodes"] = [], [], [], []
        self.g["references"]["RefIds"] = []
        self.tpl, self.types = {}, {}
        for m in modeles:
            for r in m["references"]["RefIds"]:
                self.tpl.setdefault(r["type"]["class"], r)
            for e in m["m_inputs"] + m["m_variables"]:
                self.types.setdefault(e["m_type"]["m_typeString"].split(",")[0], e["m_type"])
        self.rid = int.from_bytes(os.urandom(5), "little") * 1000
        self.x = 0

    # -- entrées, variables --
    def _decl(self, liste, nom, typ):
        e = {"m_name": nom, "m_id": _id(), "m_parentID": copy.deepcopy(self.gid),
             "m_type": copy.deepcopy(self.types[typ])}
        liste.append(e)
        return e

    def entree(self, nom, typ):
        return self._decl(self.g["m_inputs"], nom, typ)

    def variable(self, nom, typ):
        return self._decl(self.g["m_variables"], nom, typ)

    # -- nœuds --
    def noeud(self, classe):
        r = copy.deepcopy(self.tpl[classe])
        self.rid += 1
        r["rid"] = self.rid
        d = r["data"]

        def neuf(x):
            if isinstance(x, dict):
                for k, v in list(x.items()):
                    if k == "m_id" and isinstance(v, dict) and "m_idBytes" in v:
                        x[k] = _id()
                    elif k in ("m_sourceID", "m_destinationID"):
                        x[k] = _zero()
                    elif k == "m_parentID":
                        x[k] = copy.deepcopy(self.gid)
                    else:
                        neuf(v)
            elif isinstance(x, list):
                for v in x:
                    neuf(v)
        neuf(d)
        self.x += 1
        d["m_position"] = {"x": float((self.x % 25) * 220), "y": float((self.x // 25) * 160)}
        self.g["m_nodes"].append({"rid": r["rid"]})
        self.g["references"]["RefIds"].append(r)
        return d

    @staticmethod
    def e_in(d):
        return d.get("m_execInExecInput") or d.get("m_inputExecSocket")

    @staticmethod
    def e_out(d):
        return d.get("m_execOutExecOutput") or d.get("m_outputExecSocket")

    def go(self, sortie, d):
        """branche la sortie d'exécution (socket) sur l'entrée d'exécution du nœud d ; renvoie d"""
        sortie["m_destinationID"] = copy.deepcopy(self.e_in(d)["m_id"])
        return d

    @staticmethod
    def src(socket, valeur):
        """socket de donnée <- sortie (socket) ou constante"""
        if isinstance(valeur, dict) and "m_id" in valeur:
            socket["m_sourceID"] = copy.deepcopy(valeur["m_id"])
        else:
            socket["m_sourceID"] = _zero()
            socket["m_defaultSocketValue"] = {"m_value": valeur}

    # -- briques --
    def get(self, var):
        d = self.noeud("VisualDataGetterNode")
        d["m_dataSocket"]["m_name"], d["m_dataSocket"]["m_dataID"] = var["m_name"], copy.deepcopy(var["m_id"])
        return d["m_dataSocket"]

    def set(self, var, valeur):
        d = self.noeud("VisualDataSetterNode")
        s = d["m_dataSocket"]
        s["m_name"], s["m_dataID"] = var["m_name"], copy.deepcopy(var["m_id"])
        typ = var["m_type"]["m_typeString"].split(",")[0]
        if isinstance(valeur, dict):
            s["m_sourceID"] = copy.deepcopy(valeur["m_id"])
            valeur = {"System.Boolean": False, "System.Int32": 0}.get(typ, "")
        if typ == "System.Boolean":
            s["m_defaultSocketValue"] = {"m_variant": 6, "m_serializedValue": "True" if valeur else "False"}
        elif typ == "System.Int32":
            s["m_defaultSocketValue"] = {"m_variant": 1, "m_serializedValue": str(int(valeur))}
        else:
            s["m_defaultSocketValue"] = {"m_variant": 5, "m_serializedValue": str(valeur)}
        return d

    def calcul(self, classe, a, b):
        d = self.noeud(classe)
        self.src(d["m_dataInA"], a)
        self.src(d["m_dataInB"], b)
        return d.get("m_dataOutInt32") or d.get("m_dataOutBoolean")

    def plus(self, a, b):
        return self.calcul("GeneralVisualFunction_Add_int_int_int", a, b)

    def moins(self, a, b):
        return self.calcul("GeneralVisualFunction_Subtract_int_int_int", a, b)

    def egal(self, a, b):
        return self.calcul("GeneralVisualFunction_StringEquals_bool_string_string", a, b)

    def si(self, condition):
        d = self.noeud("GeneralVisualFunction_Branch")
        self.src(d["m_dataInCondition"], condition)
        return d

    def compare(self, op, a, b):
        d = self.noeud("GeneralVisualFunction_CompareIntInt")
        self.src(d["m_dataInOp"], op)
        self.src(d["m_dataInA"], a)
        self.src(d["m_dataInB"], b)
        return d

    def boucle(self, nombre):
        d = self.noeud("GeneralVisualFunction_Loop")
        self.src(d["m_dataInCount"], nombre)
        return d

    def corps(self, boucle, d):
        """branche le corps de la boucle sur le nœud d"""
        boucle["m_asyncOutBodyPin"]["m_destinationID"] = copy.deepcopy(self.e_in(d)["m_id"])
        return d

    def suite(self, sortie, *noeuds):
        """sortie d'exécution -> 1er nœud, puis les nœuds les uns après les autres ; renvoie le dernier"""
        self.chaine(*noeuds)
        self.go(sortie, noeuds[0])
        return noeuds[-1]

    def chaine(self, *noeuds):
        """relie les nœuds d'exécution les uns aux autres (sortie normale) ; renvoie le dernier"""
        for a, b in zip(noeuds, noeuds[1:]):
            self.go(self.e_out(a), b)
        return noeuds[-1]

    def entrees(self):
        """le nœud Entry (une sortie de donnée par entrée de la fonction) et {nom: sa sortie}"""
        d = self.noeud("EntryNode")
        d["m_dataSockets"] = [{"m_id": _id(), "m_name": e["m_name"], "m_dataID": copy.deepcopy(e["m_id"])}
                              for e in self.g["m_inputs"]]
        return d, {s["m_name"]: s for s in d["m_dataSockets"]}

    def concat(self, a, b):
        d = self.noeud("TextFunctions_Concat")
        self.src(d["m_dataInText"], a)
        self.src(d["m_dataInText1"], b)
        return d

    def ecrire(self, cible, variable, entier):
        """SetBinding(cible, variable, entier) : la variable du BindingSetter (forcé : les interrupteurs relisent)"""
        d = self.noeud("VisualFunctionLibrary_SetBinding")
        v = self.noeud("TypedValueVisualFunctionLibrary_IntToTypedValue")
        self.src(v["m_dataInValue"], entier)
        self.src(d["m_dataInTarget"], cible)
        self.src(d["m_dataInDest"], {"m_path": variable})
        self.src(d["m_dataInValue"], v["m_dataOutTypedValue"])
        self.src(d["m_dataInForceUpdate"], 1)
        return d


def graphe_lecteur(cible, modeles):
    """la fonction « lecteur de biographie » (voir le haut du fichier) ; entrées : BindingBag, Target (le
    BindingSetter), Binding (chemin de la biographie)"""
    G = Graphe(cible, modeles, FN_LECTEUR[2])
    G.entree("BindingBag", "SI.Bindable.BindingBag")
    G.entree("Target", "SI.Bindable.IBindingSetter")
    e_ch = G.entree("Binding", "SI.Bindable.BindingPath")
    B = lambda n: G.variable(n, "System.Boolean")  # noqa: E731
    I = lambda n: G.variable(n, "System.Int32")    # noqa: E731
    fini, phrase, serie, termine, besoin, longueur = (B(n) for n in (
        "Fini", "InSentence", "HasRun", "Done", "NeedName", "LengthMode"))
    cand, cur, jetons, mode, decal, un, pi, pc, an_a, an_b, total, nphr, nnom, brut = (I(n) for n in (
        "Candidate", "Current", "Tokens", "Mode", "EndShift", "One", "BaseI", "BaseC", "YearA", "YearB", "Total",
        "Sentences", "Names", "Raw"))
    y1, y2 = G.variable("Year1", "System.String"), G.variable("Year2", "System.String")
    compte = [I(f"Count{k}") for k in range(len(COMPETITIONS))]

    entree, E = G.entrees()
    T = E["Target"]

    def etape(n):
        return G.ecrire(T, DIAG[0], n)

    lien = G.noeud("BindNode")
    G.src(lien["m_bindingBagDataInputSocket"], E["BindingBag"])
    G.src(lien["m_componentDataInputSocket"], T)
    lien["m_dynamicDataInputSockets"] = lien["m_dynamicDataInputSockets"][:1]
    dyn = lien["m_dynamicDataInputSockets"][0]
    dyn["m_name"], dyn["m_dataID"] = "Binding", copy.deepcopy(e_ch["m_id"])
    G.src(dyn, E["Binding"])
    sorties = lien["m_outputAsyncExecSocket"]["m_dataOutputSockets"] = \
        lien["m_outputAsyncExecSocket"]["m_dataOutputSockets"][:1]
    sorties[0]["m_name"], sorties[0]["m_dataID"] = "Binding", copy.deepcopy(e_ch["m_id"])
    G.suite(entree["m_outputExecSocket"], etape(1), lien)
    cast = G.go(lien["m_outputAsyncExecSocket"], G.noeud("TypedValueVisualFunctionLibrary_TryCastToString"))
    G.src(cast["m_dataInValue"], sorties[0])

    def sub(texte, de, a, propre=0):
        d = G.noeud("TextFunctions_SubString")
        G.src(d["m_dataInText"], texte)
        G.src(d["m_dataInStartIndex"], de)
        G.src(d["m_dataInEndIndex"], a)
        G.src(d["m_dataInRemoveEmbeddedData"], propre)
        return d

    # texte propre (sans les liens cachés de FM : noms cliquables), puis " " + texte + FIN… : « the » au tout début
    # se lit « _the_ » ; aucune lecture ne dépasse jamais la fin (FIN arrête la boucle) ; pas de biographie : vide
    vide = G.concat(cast["m_dataOutStringValue"], "")
    propre = sub(vide["m_dataOutString"], 0, 1000000, 1)
    debut = G.concat(" ", propre["m_dataOutString"])
    bout = G.concat(debut["m_dataOutString"], FIN * 64)
    TEXTE = bout["m_dataOutString"]
    # étalonnage de SubString(texte, a, b) sur « abcdefgh », 2, 4 : « cd » (b exclu), « cde » (b inclus),
    # « cdef » (b = longueur) ; autre chose : rien (mode 9 dans le diagnostic)
    etalon = sub("abcdefgh", 2, 4)
    G.chaine(cast, etape(2), vide, propre, etape(3), debut, bout, etalon)
    b_ex = G.chaine(etalon, G.si(G.egal(etalon["m_dataOutString"], "cd")))
    b_in = G.go(b_ex["m_execOutFalse"], G.si(G.egal(etalon["m_dataOutString"], "cde")))
    b_lg = G.go(b_in["m_execOutFalse"], G.si(G.egal(etalon["m_dataOutString"], "cdef")))
    G.suite(b_lg["m_execOutFalse"], G.ecrire(T, DIAG[1], 9), G.ecrire(T, VAR_PORTE, 0))
    remise = [G.set(v, False) for v in (fini, phrase, serie, termine, besoin)] + \
             [G.set(v, -1) for v in (cand, cur)] + [G.set(v, 0) for v in [jetons, mode, total, nphr, nnom, brut] + compte]
    lecture = G.boucle(TOURS)
    for sortie, (dec, u, lg, code) in ((b_ex["m_execOutTrue"], (0, 1, False, 1)),
                                       (b_in["m_execOutTrue"], (-1, 1, False, 2)),
                                       (b_lg["m_execOutTrue"], (0, 0, True, 3))):
        G.suite(sortie, G.set(decal, dec), G.set(un, u), G.set(longueur, lg), G.ecrire(T, DIAG[1], code), remise[0])
    G.chaine(*remise, etape(4), lecture)
    i = lecture["m_dataOutBodyPin0"]

    def mi(off, n):
        """texte[i+off : i+off+n] quel que soit le mode de SubString (BaseI = i, ou 0 si b = longueur)"""
        fin = G.plus(G.plus(G.get(pi), n), G.get(decal))
        for _ in range(abs(off)):
            fin = (G.plus if off > 0 else G.moins)(fin, G.get(un))
        return sub(TEXTE, i if off == 0 else G.plus(i, off), fin)

    def mc(n):
        """texte[Candidate : Candidate+n] (BaseC = Candidate, ou 0)"""
        return sub(TEXTE, G.get(cand), G.plus(G.plus(G.get(pc), n), G.get(decal)))

    # ===== « fin de compétition » (D) : ajoute ses victoires à son compteur, remet à zéro, puis (NeedName) lit le
    # nom qui commence à Candidate, ou (Done) écrit les résultats =====
    c_d = G.compare(SUPERIEUR, G.get(cur), -1)
    D = c_d
    b_d = G.chaine(c_d, G.si(c_d["m_dataOutBoolean"]))
    zero = [G.set(cur, -1), G.set(jetons, 0), G.set(mode, 0), G.set(serie, False)]
    G.chaine(*zero)
    G.go(b_d["m_execOutFalse"], zero[0])
    b_fait = G.go(G.e_out(zero[-1]), G.si(G.get(termine)))
    b_besoin = G.go(b_fait["m_execOutFalse"], G.si(G.get(besoin)))
    # « consecutively between A and B » : B - A + 1 victoires au lieu des 2 années lues
    b_serie = G.go(b_d["m_execOutTrue"], G.si(G.get(serie)))
    annees = G.boucle(300)
    G.suite(b_serie["m_execOutTrue"], G.set(an_a, 0), G.set(an_b, 0), annees)
    k = annees["m_dataOutBodyPin0"]
    an = G.noeud("NumericVisualFunctionLibrary_IntToString_string_int")
    G.src(an["m_dataInV"], G.plus(k, 1900))
    b_k1 = G.corps(annees, G.si(G.egal(an["m_dataOutString"], G.get(y1))))
    b_k2 = G.si(G.egal(an["m_dataOutString"], G.get(y2)))
    G.suite(b_k1["m_execOutTrue"], G.set(an_a, k), b_k2)
    G.go(b_k1["m_execOutFalse"], b_k2)
    G.go(b_k2["m_execOutTrue"], G.set(an_b, k))
    ajuste = G.go(G.e_out(annees), G.set(jetons, G.plus(G.moins(G.get(jetons), 2),
                                                          G.plus(G.moins(G.get(an_b), G.get(an_a)), 1))))
    c0 = G.compare(EGAL, G.get(jetons), 0)         # nommée sans année : 1 victoire
    G.go(b_serie["m_execOutFalse"], c0)
    G.go(G.e_out(ajuste), c0)
    b0 = G.chaine(c0, G.si(c0["m_dataOutBoolean"]))
    sortie = None
    for n in range(len(COMPETITIONS)):
        cn = G.compare(EGAL, G.get(cur), n)
        if sortie is None:
            G.suite(b0["m_execOutTrue"], G.set(jetons, 1), cn)
            G.go(b0["m_execOutFalse"], cn)
        else:
            G.go(sortie, cn)
        bn = G.chaine(cn, G.si(cn["m_dataOutBoolean"]))
        G.suite(bn["m_execOutTrue"], G.set(compte[n], G.plus(G.get(compte[n]), G.get(jetons))), zero[0])
        sortie = bn["m_execOutFalse"]
    G.go(sortie, zero[0])

    # ===== le nom qui commence à Candidate, reconnu par son début (COMPETITIONS) =====
    b_lc = G.go(b_besoin["m_execOutTrue"], G.chaine(G.set(besoin, False), G.si(G.get(longueur))))
    sortie = None
    for n, (_comp, debuts, _nom) in enumerate(COMPETITIONS):
        for nom in debuts:
            m = mc(len(nom))
            if sortie is None:
                G.suite(b_lc["m_execOutTrue"], G.set(pc, 0), m)
                G.suite(b_lc["m_execOutFalse"], G.set(pc, G.get(cand)), m)
            else:
                G.go(sortie, m)
            bm = G.chaine(m, G.si(G.egal(m["m_dataOutString"], nom)))
            G.suite(bm["m_execOutTrue"], G.set(cur, n), G.set(nnom, G.plus(G.get(nnom), 1)))
            sortie = bm["m_execOutFalse"]
    G.go(sortie, G.set(cur, -1))

    # ===== corps de la boucle : la lettre n° i =====
    b_fini = G.corps(lecture, G.si(G.get(fini)))
    b_lm = G.go(b_fini["m_execOutFalse"], G.si(G.get(longueur)))
    s1 = mi(0, 1)
    G.suite(b_lm["m_execOutTrue"], G.set(pi, 0), s1)
    G.suite(b_lm["m_execOutFalse"], G.set(pi, i), s1)
    b_bout = G.chaine(s1, G.si(G.egal(s1["m_dataOutString"], FIN)))
    G.suite(b_bout["m_execOutTrue"], G.set(fini, True), G.ecrire(T, DIAG[2], G.moins(i, 1)))
    b_phrase = G.go(b_bout["m_execOutFalse"], G.si(G.get(phrase)))
    # hors d'une phrase de titres : « won the », « lifted the »… la commencent
    sortie = b_phrase["m_execOutFalse"]
    lettres = {}
    for mot in DEBUTS:
        lettres.setdefault(mot[0], []).append(mot)
    for lettre, mots in lettres.items():
        bl = G.go(sortie, G.si(G.egal(s1["m_dataOutString"], lettre)))
        dedans = bl["m_execOutTrue"]
        for mot in mots:
            m = G.go(dedans, mi(0, len(mot)))
            bm = G.chaine(m, G.si(G.egal(m["m_dataOutString"], mot)))
            # le « the » de « won the » est lu juste après par la règle « the » (le nom qui suit) : rien d'autre ici
            G.suite(bm["m_execOutTrue"], G.set(phrase, True), G.set(nphr, G.plus(G.get(nphr), 1)))
            dedans = bm["m_execOutFalse"]
        sortie = bl["m_execOutFalse"]
    # dans la phrase : fin de phrase = le point (sauf « 1. FC », « 2. Bundesliga », « 3. Liga ») ou FINS
    fin_phrase = [G.set(phrase, False), G.set(besoin, False)]
    G.chaine(*fin_phrase, D)
    b_point = G.go(b_phrase["m_execOutTrue"], G.si(G.egal(s1["m_dataOutString"], ".")))
    s2 = G.go(b_point["m_execOutTrue"], mi(-2, 2))
    ou1, ou2 = G.noeud("GeneralVisualFunction_OR"), G.noeud("GeneralVisualFunction_OR")
    G.src(ou1["m_dataInA"], G.egal(s2["m_dataOutString"], " 1"))
    G.src(ou1["m_dataInB"], G.egal(s2["m_dataOutString"], " 2"))
    G.src(ou2["m_dataInA"], ou1["m_dataOutBoolean"])
    G.src(ou2["m_dataInB"], G.egal(s2["m_dataOutString"], " 3"))
    b_abr = G.chaine(s2, ou1, ou2, G.si(ou2["m_dataOutBoolean"]))
    G.go(b_abr["m_execOutFalse"], fin_phrase[0])
    # « the » : la compétition d'avant est finie, une autre commence juste après
    s5 = G.go(b_point["m_execOutFalse"], mi(0, 5))
    G.go(b_abr["m_execOutTrue"], s5)
    b_the = G.chaine(s5, G.si(G.egal(s5["m_dataOutString"], " the ")))
    G.suite(b_the["m_execOutTrue"], G.set(cand, G.plus(i, 5)), G.set(besoin, True), D)
    # après une espace : fin de phrase (« finished runners-up »…), « consecutively », une année
    b_sp = G.go(b_the["m_execOutFalse"], G.si(G.egal(s1["m_dataOutString"], " ")))
    sortie = b_sp["m_execOutTrue"]
    for mot in FINS:
        m = G.go(sortie, mi(0, len(mot)))
        bm = G.chaine(m, G.si(G.egal(m["m_dataOutString"], mot)))
        G.go(bm["m_execOutTrue"], fin_phrase[0])
        sortie = bm["m_execOutFalse"]
    c_cur = G.go(sortie, G.compare(SUPERIEUR, G.get(cur), -1))
    b_cur = G.chaine(c_cur, G.si(c_cur["m_dataOutBoolean"]))
    # « Premier League Manager of the Month »… : une récompense, pas la compétition -> annulée
    sortie = b_cur["m_execOutTrue"]
    for mot in ANNULE:
        m = G.go(sortie, mi(0, len(mot)))
        bm = G.chaine(m, G.si(G.egal(m["m_dataOutString"], mot)))
        G.suite(bm["m_execOutTrue"], G.set(cur, -1), G.set(jetons, 0), G.set(mode, 0), G.set(serie, False))
        sortie = bm["m_execOutFalse"]
    s14 = G.go(sortie, mi(0, 14))
    b_cons = G.chaine(s14, G.si(G.egal(s14["m_dataOutString"], " consecutively")))
    G.go(b_cons["m_execOutTrue"], G.set(mode, 1))
    s3 = G.go(b_cons["m_execOutFalse"], mi(0, 3))
    ou = G.noeud("GeneralVisualFunction_OR")
    G.src(ou["m_dataInA"], G.egal(s3["m_dataOutString"], " 20"))
    G.src(ou["m_dataInB"], G.egal(s3["m_dataOutString"], " 19"))
    b_an = G.chaine(s3, ou, G.si(ou["m_dataOutBoolean"]))
    cm1 = G.compare(EGAL, G.get(mode), 1)
    G.suite(b_an["m_execOutTrue"], G.set(jetons, G.plus(G.get(jetons), 1)), cm1)
    b_m1 = G.chaine(cm1, G.si(cm1["m_dataOutBoolean"]))
    a1 = G.go(b_m1["m_execOutTrue"], mi(1, 4))
    G.chaine(a1, G.set(y1, a1["m_dataOutString"]), G.set(mode, 2))
    cm2 = G.go(b_m1["m_execOutFalse"], G.compare(EGAL, G.get(mode), 2))
    b_m2 = G.chaine(cm2, G.si(cm2["m_dataOutBoolean"]))
    a2 = G.go(b_m2["m_execOutTrue"], mi(1, 4))
    G.chaine(a2, G.set(y2, a2["m_dataOutString"]), G.set(mode, 3), G.set(serie, True))

    # ===== après la boucle : dernière compétition, puis les résultats dans les variables du BindingSetter =====
    G.suite(G.e_out(lecture), G.set(termine, True), D)
    sortie = G.e_out(G.go(b_fait["m_execOutTrue"], etape(5)))
    for n, (comp, _debuts, _nom) in enumerate(COMPETITIONS):
        ajout = G.go(sortie, G.set(brut, G.plus(G.get(brut), G.get(compte[n]))))
        cmax = G.go(G.e_out(ajout), G.compare(SUPERIEUR, G.get(compte[n]), VARIANTES))
        b_max = G.chaine(cmax, G.si(cmax["m_dataOutBoolean"]))
        ecrit = G.ecrire(T, var_comp(comp), G.get(compte[n]))
        G.suite(b_max["m_execOutTrue"], G.set(compte[n], VARIANTES), ecrit)
        G.go(b_max["m_execOutFalse"], ecrit)
        sortie = G.e_out(G.chaine(ecrit, G.set(total, G.plus(G.get(total), G.get(compte[n])))))
    ct = G.go(sortie, G.compare(SUPERIEUR, G.get(total), 0))
    b_t = G.chaine(ct, G.si(ct["m_dataOutBoolean"]))
    suite = G.ecrire(T, DIAG[3], G.get(nphr))
    G.chaine(suite, G.ecrire(T, DIAG[4], G.get(nnom)), G.ecrire(T, VAR_TOTAL, G.get(brut)), etape(6))
    G.go(G.e_out(G.go(b_t["m_execOutTrue"], G.ecrire(T, VAR_PORTE, 1))), suite)
    G.go(G.e_out(G.go(b_t["m_execOutFalse"], G.ecrire(T, VAR_PORTE, 0))), suite)
    return G.g


def graphe_image(cible, modeles):
    """la fonction « image fixe » : SetImageOrHide(Image, ImageID) de FM, l'ImageID venant de l'argument"""
    G = Graphe(cible, modeles, FN_IMAGE[2])
    G.entree("BindingBag", "SI.Bindable.BindingBag")
    G.entree("ImageElement", "SI.Bindable.SIImage")
    G.entree("ImageID", "System.String")
    entree, E = G.entrees()
    appel = G.noeud("InvokeNode")
    if appel.get("m_name") != "SetImageOrHide" or len(appel["m_inputDataSockets"]) != 2:
        return None
    for s in appel["m_inputDataSockets"]:
        G.src(s, E["ImageElement"] if s["m_name"] == "SIImage" else E["ImageID"])
    G.go(entree["m_outputExecSocket"], appel)
    return G.g


def poser_fonctions():
    """(ok, messages) : les 2 fonctions réécrites (ou déjà là)"""
    modeles = _graphes(MODELES_NOEUDS)
    if len(modeles) != len(MODELES_NOEUDS):
        manque = sorted(set(MODELES_NOEUDS) - set(modeles))
        return False, [f"fonctions de FM introuvables ({', '.join(manque)}) : vitrine non posée"]
    msgs = []
    for (guid, nom_fm, notre_nom), construire_g in ((FN_LECTEUR, graphe_lecteur), (FN_IMAGE, graphe_image)):
        obj = _par_guid(guid)
        if obj is None:
            return False, [f"fonction de FM {nom_fm} introuvable (mise à jour de FM ?) : vitrine non posée"]
        actuel = obj.read_typetree()
        if actuel.get("m_Name") == notre_nom:
            continue
        if str(actuel.get("m_Name", "")).startswith("UIPicker") and not str(actuel["m_Name"]).startswith(PREFIXE):
            return False, [f"{nom_fm} déjà réécrite par une autre option ({actuel['m_Name']}) : vitrine non posée"]
        cible = kc.original(FONCTIONS, obj) or actuel
        if cible.get("m_Name") != nom_fm:
            return False, [f"{nom_fm} : sauvegarde d'origine introuvable : vitrine non posée"]
        g = construire_g(cible, [modeles[n][1] for n in MODELES_NOEUDS])   # ordre voulu : 1er modèle de chaque nœud
        if g is None:
            return False, [f"modèle de nœud de FM inattendu pour {notre_nom} : vitrine non posée"]
        for n in elements.types_ref_manquants(obj, g):
            print(f"{notre_nom} : type {n} déclaré dans le bundle (recopié)")
        obj.save_typetree(g)
        nb._dirty.add(FONCTIONS)
        msgs.append(f"fonction de FM inutilisée {nom_fm} réécrite ({notre_nom}, {len(g['m_nodes'])} nœuds)")
    return True, msgs


def retirer_fonctions():
    fait = False
    for guid, nom_fm, notre_nom in (FN_LECTEUR, FN_IMAGE):
        obj = _par_guid(guid)
        if obj is None or not str(obj.read_typetree().get("m_Name", "")).startswith(PREFIXE):
            continue
        orig = kc.original(FONCTIONS, obj)
        if orig is None:
            print(f"{nom_fm} : pas de sauvegarde d'origine, rien fait")
            continue
        obj.save_typetree(orig)
        nb._dirty.add(FONCTIONS)
        fait = True
        print(f"{nom_fm} : remise d'origine")
    return fait


# ---------- la vitrine dans une page ----------
def premier(t, pred, racine=None):
    return next((r for r in t.walk(racine) if pred(r)), None)


def boite(t, modele, parent, css, nom="", classes=()):
    r = kc.vide(t, modele, parent, nom, None, classes)
    if not nom:
        t.sd(r)["name_UxmlAttributeFlags"] = 0
    t.styles.style(t, r, css)
    return r


def _arg_texte(s):
    b = s.encode("utf-8")
    return [b"SI.VisualScripting.StringVisualArg", b"\x01" + _enc_varint(len(b)) + b]


def _arg_chemin(type_chemin, chemin):
    p = chemin.encode()
    return [type_chemin, b"\x01" + _enc_varint(len(p)) + p]


class Pieces:
    """les éléments de FM recopiés : BindingSetter (GoOnHolidayWidget), interrupteur (TransferWindowHeaderBlock),
    image (CompetitionLogo)"""

    def __init__(self):
        self.s_set, _ = st.source("GoOnHolidayWidget")
        self.reglage = self.s_set and premier(self.s_set, lambda r: st.typ(self.s_set, r) == "BindingSetter" and
                                              self.s_set.sd(r).get("BindFunction"))
        self.s_sw, _ = st.source("TransferWindowHeaderBlock")
        self.sw = self.s_sw and premier(self.s_sw, lambda r: st.typ(self.s_sw, r) == "BindableSwitchElement")
        self.s_img, _ = st.source(st.SOURCE_LOGO)
        self.img = self.s_img and premier(self.s_img, lambda r: st.typ(self.s_img, r) == "SIImage" and isinstance(
            self.s_img.sd(r).get("Binding"), dict) and self.s_img.sd(r)["Binding"].get("m_kind") == 2)
        self.type_chemin = None
        if self.sw is not None:
            vf = self.s_sw.sd(self.sw)["Binding"]["m_visualFunction"]
            args = decode_args(vf["m_inputs"]["m_variable"]["m_argumentBytes"])
            if vf["m_target"]["m_guid"] == FN_INDEX and len(args) == 1 and bytes(args[0][0]).startswith(
                    TYPE_ARG_CHEMIN):
                self.type_chemin = bytes(args[0][0])

    def manque(self):
        return [n for n, x in (("BindingSetter (GoOnHolidayWidget)", self.reglage),
                               ("interrupteur (TransferWindowHeaderBlock)", self.type_chemin),
                               (f"image ({st.SOURCE_LOGO})", self.img)) if x is None]

    def _copie(self, t, source, modele, parent, nom):
        r = t.clone(modele, parent, None, src=source)
        for c in list(t.children(r)):
            t.remove(c)
        no_styles(t, r)
        t.elem(r)["m_Classes"], t.elem(r)["m_RuleIndex"] = [], -1
        t.sd(r)["name"], t.sd(r)["name_UxmlAttributeFlags"] = nom, 1 if nom else 0
        return r

    def lecteur(self, t, parent, chemin, nom):
        """BindingSetter de FM : ses variables (entiers à 0) + notre lecteur de biographie, appelé une fois"""
        r = self._copie(t, self.s_set, self.reglage, parent, nom)
        sd = t.sd(r)
        sd["ValueVariables"] = [{"m_name": v, "m_scopeValue": {"m_serializedData": "Int|0|"}}
                                for v in [VAR_PORTE] + [var_comp(c) for c, _d, _n in COMPETITIONS] + DIAG +
                                [VAR_TOTAL]]
        sd["ReferenceVariables"] = []
        sd["ValueVariables_UxmlAttributeFlags"] = sd["ReferenceVariables_UxmlAttributeFlags"] = 1
        f = copy.deepcopy(self.s_set.sd(self.reglage)["BindFunction"][0])
        f["m_target"]["m_guid"] = FN_LECTEUR[0]
        f["m_inputs"]["m_variable"]["m_argumentBytes"] = encode_args([_arg_chemin(self.type_chemin, chemin)])
        f["m_outputs"]["m_variable"]["m_argumentBytes"] = []
        sd["BindFunction"], sd["BindFunction_UxmlAttributeFlags"] = [f], 1
        return r

    def interrupteur(self, t, parent, variable, nom=""):
        """interrupteur de FM (sa fonction BindIndexToSwitch) sur une variable du BindingSetter"""
        r = self._copie(t, self.s_sw, self.sw, parent, nom)
        liaison = copy.deepcopy(t.sd(r)["Binding"])
        liaison["m_visualFunction"]["m_inputs"]["m_variable"]["m_argumentBytes"] = encode_args(
            [_arg_chemin(self.type_chemin, variable)])
        t.sd(r)["Binding"] = liaison
        t.styles.style(t, r, {"flex-shrink": 0})
        return r

    def image(self, t, parent, comp, css):
        """SIImage de FM avec notre fonction « image fixe » : le trophée continent_<comp>"""
        r = self._copie(t, self.s_img, self.img, parent, "")
        liaison = copy.deepcopy(t.sd(r)["Binding"])
        liaison["m_visualFunction"]["m_target"]["m_guid"] = FN_IMAGE[0]
        liaison["m_visualFunction"]["m_inputs"]["m_variable"]["m_argumentBytes"] = encode_args(
            [_arg_texte(f"continent_{comp}")])
        t.sd(r)["Binding"] = liaison
        t.styles.style(t, r, css)
        return r


def texte(t, modele, parent, valeur, classes, css):
    n = text_static(t, modele, parent, valeur)
    for c in list(t.children(n)):
        t.remove(c)
    t.sd(n)["name"], t.sd(n)["name_UxmlAttributeFlags"] = "", 0
    t.elem(n)["m_Classes"], t.elem(n)["m_RuleIndex"] = list(classes), -1
    t.styles.style(t, n, {"margin-top": 0, "margin-bottom": 0, **css})
    return n


def diagnostic(t, ve, corps, parent):
    """v3 : petite ligne grise « Lecture : étape · mode · lettres · phrases · noms » (variables DIAG)"""
    ligne = boite(t, ve, parent, {"flex-direction": "row", "flex-wrap": "wrap", "margin-top": 6, "opacity": 0.6})
    style = {"font-size": 11, "margin-top": 0, "margin-bottom": 0}
    texte(t, corps, ligne, L("Lecture :", "Reading:"), ["body-sm-strong", "global-text-secondary"], style)
    for k, var in enumerate(DIAG):
        if k:
            texte(t, corps, ligne, "·", ["body-sm-strong", "global-text-secondary"], style)
        n = text_direct(t, corps, ligne, var)
        for c in list(t.children(n)):
            t.remove(c)
        t.sd(n)["name"], t.sd(n)["name_UxmlAttributeFlags"] = "", 0
        t.elem(n)["m_Classes"], t.elem(n)["m_RuleIndex"] = ["body-sm-strong", "global-text-secondary"], -1
        t.styles.style(t, n, {**style, "margin-left": 4, "margin-right": 4})


def tuile(t, P, ve, txt, parent, comp, nom):
    """interrupteur d'une compétition : variante 0 vide, variante k = k trophées empilés + « k » + nom"""
    sw = P.interrupteur(t, parent, var_comp(comp), f"{PREFIXE}-c{comp}")
    boite(t, ve, sw, {"width": 0, "height": 0})
    for k in range(1, VARIANTES + 1):
        col = boite(t, ve, sw, {"align-items": "center", "flex-shrink": 0, "margin-right": 22, "margin-bottom": 16})
        pile = boite(t, ve, col, {"flex-direction": "row", "align-items": "flex-end", "height": IMG_H,
                                  "flex-shrink": 0})
        m = min(k, EMPILES)
        for j in range(m):   # les plus anciens derrière, un peu effacés ; le dernier devant, net
            P.image(t, pile, comp, {"width": IMG_L, "height": IMG_H, "min-width": IMG_L, "min-height": IMG_H,
                                    "flex-shrink": 0, "opacity": round(0.45 + 0.55 * (j + 1) / m, 2),
                                    **({"margin-left": CHEVAUCHE} if j else {})})
        texte(t, txt, col, f"{k}+" if k == VARIANTES else str(k), ["body-md", "global-text-primary"],
              {"font-size": 18, "color": (*OR, 1.0), "margin-top": 6, "-unity-text-align": "middle-center"})
        texte(t, txt, col, nom, ["body-sm-strong", "global-text-secondary"],
              {"font-size": 12, "max-width": 130, "-unity-text-align": "middle-center"})
    return sw


def construire(modele, t):
    chemin, sans = PAGES[modele]
    corps = premier(t, lambda r: st.typ(t, r) == "SIText" and t.binding(r, "TextBinding") == chemin)
    if corps is None:
        return [f"{modele} : texte de la biographie de FM introuvable (le jeu a changé ?)"]
    ve = premier(t, lambda r: st.typ(t, r) == "VisualElement")
    P = Pieces()
    if ve is None or P.manque():
        return [f"{modele} : éléments de FM introuvables ({', '.join(P.manque() or ['VisualElement'])})"]
    # juste après le texte de la biographie, dans sa zone qui défile : BindingSetter (lit la biographie une fois)
    # > interrupteur général (0 : aucun trophée, 1 : la vitrine) > carte > une case par compétition
    haut = P.lecteur(t, t.parent[corps], chemin, f"{PREFIXE}-v{VERSION}")
    t.styles.style(t, haut, {"flex-shrink": 0, "margin-top": 20})
    porte = P.interrupteur(t, haut, VAR_PORTE)
    zero = boite(t, ve, porte, {"flex-shrink": 0})
    if sans:
        texte(t, corps, zero, sans, ["body-md", "global-text-secondary"], {"opacity": 0.8})
        # (v3 : ligne de diagnostic ici, diagnostic() ; retirée en v4, la vitrine marche en jeu)
    carte = boite(t, ve, porte, {"flex-shrink": 0, "padding": 16, "border-radius": 12,
                                 "background-color": (*OR, 0.06), "border-top-width": 1, "border-bottom-width": 1,
                                 "border-left-width": 1, "border-right-width": 1, "border-color": (*OR, 0.22)})
    texte(t, corps, carte, L("Palmarès", "Honours"), ["body-md", "global-text-primary"],
          {"font-size": 18, "color": (*OR, 1.0), "margin-bottom": 14})
    grille = boite(t, ve, carte, {"flex-direction": "row", "flex-wrap": "wrap", "align-items": "flex-end"})
    for comp, _debuts, nom in COMPETITIONS:
        tuile(t, P, ve, corps, grille, comp, nom)
    return [f"{modele} : vitrine des trophées sous la biographie ({len(COMPETITIONS)} compétitions, "
            f"jusqu'à {EMPILES} trophées empilés) (v{VERSION})"]


UTILISATEURS = ["kevator_vitrine", "kevator_classement_en_ligne"]   # options qui se servent des 2 fonctions


class OptionVitrine(kc.Option):
    """l'option + ses 2 fonctions visuelles (dans le bundle des fonctions)"""

    def appliquer(self):
        actuels = {m: hp.ouvrir(m) for m in self.modeles}
        if any(o is None for o in actuels.values()):
            print(f"{self.titre} : modèles introuvables, rien fait")
            return 1
        ok, msgs = poser_fonctions()
        for x in msgs:
            print(f"{self.titre} : {x}")
        if not ok:
            return 1
        if all(self.a_jour(o[3]) for o in actuels.values()):
            print(f"{self.titre} : déjà appliqué (v{self.version})")
        else:
            travail = {m: hp.ouvrir(m, depart_original=True) for m in self.modeles}
            if any(self.marques(o[3]) for o in travail.values()):
                print(f"{self.titre} : pas de sauvegarde d'origine propre, rien fait")
                return 1
            msgs = []
            for m, o in travail.items():
                msgs += self.construire(m, o[3])
            for x in msgs:
                print(f"{self.titre} : {x}")
            if any("introuvable" in x for x in msgs):
                print(f"{self.titre} : rien enregistré")
                return 1
            for bundle, obj, tt, t in travail.values():
                t.finish()
                t.styles.save()
                for n in elements.types_ref_manquants(obj, tt):
                    print(f"{self.titre} : type {n} déclaré dans le bundle (recopié)")
                obj.save_typetree(tt)
                nb._dirty.add(bundle)
        nb.save_all()
        if not nb.DRY_RUN:
            with open(self.marker, "w", encoding="utf-8") as f:
                json.dump({"actif": True, "version": self.version}, f)
        return 0

    def retirer(self):
        if os.path.exists(self.marker) and not nb.DRY_RUN:
            os.remove(self.marker)
        autres = [m for m in UTILISATEURS if m != self.nom and os.path.exists(os.path.join(os.path.dirname(
            self.marker), m + ".actif"))]
        fait = False if autres else retirer_fonctions()
        if autres:
            print(f"{self.titre} : fonctions gardées (aussi utilisées par {', '.join(autres)})")
        for m in self.modeles:
            o = hp.ouvrir(m)
            if o is None or not self.marques(o[3]):
                continue
            bundle, obj, tt, t = o
            orig = kc.original(bundle, obj)
            if orig is None:
                print(f"{m} : pas de sauvegarde d'origine, rien fait (vérifier les fichiers du jeu dans Steam)")
                continue
            obj.save_typetree(orig)
            sheet = kc.original(bundle, obj, orig["inlineSheet"]["m_PathID"])
            if sheet is not None:
                t.styles.sh, t.styles.changed = sheet, True
                t.styles.save()
            nb._dirty.add(bundle)
            fait = True
            print(f"{m} : remis d'origine")
        if fait:
            nb.save_all()
        else:
            print(f"{self.titre} : rien à retirer")
        return 0


OPTION = OptionVitrine("kevator_vitrine", "vitrine des trophées", list(PAGES), PREFIXE, VERSION, construire)

if __name__ == "__main__":
    sys.exit(OPTION.main(sys.argv))
