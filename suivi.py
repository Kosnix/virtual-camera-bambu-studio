#!/usr/bin/env python3
"""Suivi en direct d'une impression Bambu Lab, couche par couche.

  python3 suivi.py          suit l'imprimante (code d'accès demandé la 1re fois)
  python3 suivi.py --config  choisit une autre imprimante ou change le code
  python3 suivi.py --ip 192.168.1.50  si la recherche automatique ne la trouve pas
  python3 suivi.py --demo   simule une impression avec le dernier G-code tranché

La seule commande envoyée à l'imprimante est celle de sa lumière, sur un clic dans la page.
"""
import concurrent.futures, ctypes, ftplib, getpass, glob, io, json, locale, os, queue, re, signal, socket, socketserver, ssl, struct, subprocess, sys, tempfile, threading, time, webbrowser, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote
from urllib.request import urlopen

ICI = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.expanduser("~/.config/suivi-bambu.json")
MAC, WINDOWS = sys.platform == "darwin", os.name == "nt"
# Bambu Studio, pour la forme des plateaux (facultatif) ; BAMBU_STUDIO=dossier « resources » s'il est ailleurs
RESSOURCES = os.environ.get("BAMBU_STUDIO") or next(filter(os.path.isdir, [
    "/Applications/BambuStudio.app/Contents/Resources",
    os.path.join(os.environ.get("ProgramFiles", "C:\\Program Files"), "Bambu Studio", "resources"),
    "/usr/share/BambuStudio", "/opt/bambu-studio/resources",
    "/var/lib/flatpak/app/com.bambulab.BambuStudio/current/active/files/share/BambuStudio"]), "")
PROFILS = os.path.join(RESSOURCES, "profiles", "BBL")
# G-code tranchés ; BAMBU_GCODE=dossier « bamboo_model » si Bambu Studio les met ailleurs (Flatpak)
TRANCHES = os.environ.get("BAMBU_GCODE") or os.path.join(tempfile.gettempdir(), "bamboo_model")
CA = os.path.join(ICI, "printer.cer")  # autorités de certification des imprimantes Bambu Lab
DONNEES = os.path.join(os.path.expanduser("~/Library/Application Support") if MAC else
                       os.environ.get("APPDATA") if WINDOWS else os.path.expanduser("~/.local/share"), "SuiviBambu")
PORT = int(os.environ.get("PORT", 8799))
ECOUTE = os.environ.get("BAMBU_HOST") or "127.0.0.1"  # 0.0.0.0 dans Docker : page visible sur le réseau local

def langue_systeme():
    """fr, en, es, it, ru ou zh d'après le système (BAMBU_LANG pour forcer) ; anglais sinon."""
    l = os.environ.get("BAMBU_LANG")
    if not l and MAC:
        l = subprocess.run(["defaults", "read", "-g", "AppleLanguages"], capture_output=True, text=True).stdout.strip('( "\n')
    elif not l and WINDOWS:
        l = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage())
    l = (l or os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or "en")[:2].lower()
    return l if l in ("fr", "es", "it", "ru", "zh") else "en"

LANGUE = langue_systeme()
with open(os.path.join(ICI, "langues.json"), encoding="utf-8") as f:
    TRAD = {fr: trad[LANGUE] for fr, trad in json.load(f).items()} if LANGUE != "fr" else {}

def tr(texte, **valeurs):
    """Texte français traduit dans la langue du système."""
    return TRAD.get(texte, texte).format(**valeurs)

etat = {"connexion": ""}  # "ok", "" pendant la connexion, sinon le problème en clair
imprimante = {}  # ip, serie, code ; vide en démo
a_envoyer = queue.Queue()  # vidée par « ecouter », seul à écrire sur la connexion

def commande(nom):
    """Message à envoyer pour cette commande, ou None si elle est inconnue. Seule la lumière se commande."""
    if nom in ("lumiere-on", "lumiere-off"):
        return {"system": {"sequence_id": "0", "command": "ledctrl", "led_node": "chamber_light", "led_mode": nom[8:],
                           "led_on_time": 500, "led_off_time": 500, "loop_times": 0, "interval_time": 0}}

def lumiere():
    """« on », « off », ou None si l'imprimante n'en parle pas."""
    return next((l.get("mode") for l in etat.get("lights_report") or [] if l.get("node") == "chamber_light"), None)

def notifier(titre, texte):
    if MAC:
        cmd = ["osascript", "-e", "on run a", "-e", "display notification (item 2 of a) with title "
               "(item 1 of a) sound name \"Glass\"", "-e", "end run", titre, texte]
    elif WINDOWS:  # textes passés par l'environnement : jamais interprétés comme du code
        cmd = ["powershell", "-NoProfile", "-Command", "Add-Type -AssemblyName System.Windows.Forms, System.Drawing; "
               "$n = New-Object System.Windows.Forms.NotifyIcon; $n.Icon = [System.Drawing.SystemIcons]::Information; "
               "$n.Visible = $true; $n.ShowBalloonTip(10000, $env:TITRE, $env:TEXTE, 'Info'); Start-Sleep 10; $n.Dispose()"]
    else:
        cmd = ["notify-send", "--", titre, texte]
    try:
        return subprocess.Popen(cmd, env=dict(os.environ, TITRE=titre, TEXTE=texte),
                                creationflags=0x08000000 if WINDOWS else 0)  # sans fenêtre de console
    except OSError:
        print(titre, ":", texte)

def alerte(avant, recu):
    """Notification à envoyer pour ce changement d'état, ou None."""
    e, nom = recu.get("gcode_state"), recu.get("subtask_name") or avant.get("subtask_name") or tr("Impression")
    if avant.get("gcode_state") and e != avant["gcode_state"]:
        titre = {"FINISH": tr("Impression terminée"), "FAILED": tr("Impression arrêtée"), "PAUSE": tr("Impression en pause")}.get(e)
        if titre:
            return titre, nom
    if recu.get("print_error") and "print_error" in avant and recu["print_error"] != avant["print_error"]:
        return tr("Erreur de l'imprimante"), f"{nom} (code {recu['print_error']:08X})"

def infos_gcode(chemin):
    """(grammes de filament, durée estimée en secondes) d'après l'en-tête du G-code."""
    with open(chemin, encoding="utf-8", errors="replace") as f:
        tete = f.read(4096)
    g = re.search(r"total filament weight \[g\] : ([\d., ]+)", tete)
    d = re.search(r"total estimated time: ([^\n;]+)", tete)
    unites = {"d": 86400, "h": 3600, "m": 60, "s": 1}
    return (sum(float(x) for x in g[1].split(",") if x.strip()) if g else None,
            sum(int(n) * unites[u] for n, u in re.findall(r"(\d+)([dhms])", d[1])) if d else None)

def historiser(avant):
    """Ouvre une fiche quand une impression démarre, la range dans l'historique quand elle finit.
    La fiche en cours est sur disque : relancer le suivi ne la perd pas."""
    fiche_cours = os.path.join(DONNEES, "en_cours.json")
    e, tache = etat.get("gcode_state"), etat.get("subtask_id") or etat.get("subtask_name")
    try:
        with open(fiche_cours, encoding="utf-8") as f:
            fiche = json.load(f)
    except (OSError, ValueError):
        fiche = None
    def ranger(resultat, vue):
        if resultat == "FAILED" and fiche["grammes"]:
            fiche["grammes"] = round(fiche["grammes"] * (etat.get("mc_percent") or 0) / 100, 1)
        fiche.update(resultat=resultat, fin=time.time() if vue else None)
        with open(os.path.join(DONNEES, "historique.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(fiche, ensure_ascii=False) + "\n")
        os.remove(fiche_cours)
    if fiche and e in ("FINISH", "FAILED"):
        ranger(e, avant in ("RUNNING", "PAUSE"))
    elif e == "RUNNING" and etat.get("total_layer_num") and (not fiche or fiche["tache"] != tache):
        if fiche:
            ranger("INCONNU", False)
        choix = choisir(lister(), etat)
        grammes, duree = infos_gcode(choix) if choix else (None, None)
        reste, debut, exact = (etat.get("mc_remaining_time") or 0) * 60, time.time(), (etat.get("mc_percent") or 0) < 2
        if not exact:  # suivi lancé en cours de route : début estimé
            debut = debut - max(0, duree - reste) if duree else None
        os.makedirs(DONNEES, exist_ok=True)
        with open(fiche_cours, "w", encoding="utf-8") as f:
            json.dump({"tache": tache, "nom": etat.get("subtask_name"), "debut": debut, "exact": exact,
                       "couches": etat["total_layer_num"], "grammes": grammes}, f, ensure_ascii=False)

def lire_historique():
    try:
        with open(os.path.join(DONNEES, "historique.jsonl"), encoding="utf-8") as f:
            return [json.loads(l) for l in f if l.strip()][::-1]
    except OSError:
        return []

def doit_veiller():
    """Une impression est en cours et l'imprimante a donné signe de vie depuis moins de 10 minutes."""
    return etat.get("gcode_state") in ("RUNNING", "PAUSE", "PREPARE") and time.time() - etat.get("vu", 0) < 600

def garder_eveille():
    """Empêche la mise en veille automatique ; renvoie de quoi la rétablir, ou None si c'est impossible."""
    if WINDOWS:
        veille = ctypes.windll.kernel32.SetThreadExecutionState
        return (lambda: veille(0x80000000)) if veille(0x80000001) else None
    moi = str(os.getpid())  # les deux commandes s'arrêtent d'elles-mêmes avec ce script
    cmd = ["caffeinate", "-i", "-w", moi] if MAC else [
        "systemd-inhibit", "--what=idle", "--who=Virtual Camera", "--why=3D print", "tail", "--pid=" + moi, "-f", "/dev/null"]
    try:
        p = subprocess.Popen(cmd, start_new_session=True, stderr=subprocess.DEVNULL)
    except OSError:
        return None
    time.sleep(.5)
    if p.poll() is not None:
        return None
    def liberer():
        os.killpg(p.pid, signal.SIGTERM)
        p.wait()
    return liberer

def eveil():
    """Garde l'ordinateur éveillé pendant une impression, et seulement là."""
    liberer = None
    while True:
        if doit_veiller() and not liberer:
            liberer = garder_eveille()
        elif liberer and not doit_veiller():
            liberer()
            liberer = None
        etat["eveil"] = bool(liberer)
        time.sleep(10)

def fusionner(recu):
    """L'A1 n'envoie que les champs modifiés. « sync » date le dernier repère de progression."""
    reperes = ("layer_num", "mc_percent", "mc_remaining_time")
    if any(k in recu and recu[k] != etat.get(k) for k in reperes):
        etat["sync"] = time.time()
    a, avant = alerte(etat, recu), etat.get("gcode_state")
    etat.update(recu, vu=time.time())
    if imprimante and ("gcode_state" in recu or "subtask_id" in recu):
        try:
            historiser(avant)
        except (OSError, ValueError) as e:
            print("Historique :", e, file=sys.stderr)
    if a:
        notifier(*a)


# --- G-code tranchés par Bambu Studio ---------------------------------------
_totaux = {}

def total_couches(chemin, mtime):
    if (chemin, mtime) not in _totaux:
        with open(chemin, encoding="utf-8", errors="replace") as f:
            m = re.search(r"; total layer number: (\d+)", f.read(4096))
        _totaux[chemin, mtime] = int(m[1]) if m else 0
    return _totaux[chemin, mtime]

def copies():
    """G-code récupéré sur l'imprimante par « recuperer »."""
    return glob.glob(os.path.join(DONNEES, "plate_*.gcode"))

def lister():
    base = os.path.join(TRANCHES, "*", "*", "Metadata")
    res = []
    for p in glob.glob(os.path.join(base, "plate_*.gcode")) + glob.glob(os.path.join(base, ".*.gcode")) + copies():
        try:
            t = os.path.getmtime(p)
            n = total_couches(p, t)
        except OSError:
            continue  # Bambu Studio vient de le supprimer
        if n:
            # « plate_3.gcode » = plateau 3 ; « .PID.2.gcode » = fichier de travail, plateau inconnu
            m = re.fullmatch(r"plate_(\d+)\.gcode", os.path.basename(p))
            res.append({"id": p, "date": t, "couches": n, "plateau": int(m[1]) if m else None})
    return sorted(res, key=lambda f: -f["date"])

def choisir(fichiers, e):
    """Même nombre de couches, puis même numéro de plateau, puis le plus récent."""
    ok = [f for f in fichiers if f["couches"] == e.get("total_layer_num")]
    m = re.search(r"plate_(\d+)", e.get("gcode_file") or "")
    plateau = int(m[1]) if m else None
    ok.sort(key=lambda f: (f["plateau"] != plateau, -f["date"]))
    return ok[0]["id"] if ok else None


# --- MQTT 3.1.1, juste ce qu'il faut ----------------------------------------
def chaine(s):
    b = s.encode()
    return struct.pack(">H", len(b)) + b

def paquet(type_, corps):
    n, taille = len(corps), b""
    while True:
        n, o = divmod(n, 128)
        taille += bytes([o | (128 if n else 0)])
        if not n:
            return bytes([type_]) + taille + corps

def lire(s, n):
    b = b""
    while len(b) < n:
        r = s.recv(n - len(b))
        if not r:
            raise ConnectionError(tr("connexion fermée par l'imprimante"))
        b += r
    return b

def lire_paquet(s, premier=None):
    t = (premier or lire(s, 1))[0]
    n = dec = 0
    while True:
        o = lire(s, 1)[0]
        n |= (o & 127) << dec
        dec += 7
        if o < 128:
            return t, lire(s, n)

def numero(s):
    return next(v for rdn in s.getpeercert()["subject"] for k, v in rdn if k == "commonName")

def reseaux():
    """Débuts d'adresse (« 192.168.1 ») des réseaux locaux de cet ordinateur."""
    if WINDOWS:
        ips = socket.gethostbyname_ex(socket.gethostname())[2]
    else:  # « broadcast » : Wi-Fi et Ethernet, mais pas les VPN
        cmd, motif = (["/sbin/ifconfig"], r"inet (\S+) netmask \S+ broadcast") if MAC else (["ip", "-4", "addr"], r"inet ([\d.]+)/\d+ .*brd(?!.* (?:docker|br-[0-9a-f]{12}))")
        ips = re.findall(motif, subprocess.run(cmd, capture_output=True, text=True).stdout)
    return sorted({ip.rpartition(".")[0] for ip in ips if not ip.startswith(("127.", "169.254."))})

def essayer(ip, serie=None):
    """(ip, n° de série) si c'est une imprimante authentifiée par son certificat Bambu Lab."""
    for port in (6000, 8883):  # 8883 pour les modèles sans caméra sur le port 6000 (X1, H2…)
        try:
            socket.create_connection((ip, port), 1.5).close()
            with connecter(ip, port) as s:
                n = numero(s)
                return (ip, n) if serie in (None, n) else None
        except ConnectionRefusedError:
            continue
        except OSError:
            return None

def chercher(serie=None):
    """Imprimantes trouvées sur le réseau local : [(ip, n° de série)]."""
    # ponytail: réseaux en /24 seulement ; --ip pour les autres
    with concurrent.futures.ThreadPoolExecutor(64) as ex:
        return list(filter(None, ex.map(lambda ip: essayer(ip, serie), [f"{b}.{i}" for b in reseaux() for i in range(1, 255)])))

def connecter(ip, port, serie=None):
    ctx = ssl.create_default_context(cafile=CA)
    ctx.verify_flags &= ~getattr(ssl, "VERIFY_X509_STRICT", 0)  # Python 3.13 refuse sinon ces certificats
    ctx.check_hostname = False  # le certificat porte le n° de série, pas l'IP
    s = ctx.wrap_socket(socket.create_connection((ip, port), 10))
    if serie and numero(s) != serie:  # jamais le code d'accès à une autre machine
        s.close()
        raise ConnectionError(tr("cette adresse n'est plus celle de l'imprimante"))
    return s

def ecouter(ip, serie, code):
    with connecter(ip, 8883, serie) as s:
        s.settimeout(20)
        s.sendall(paquet(0x10, chaine("MQTT") + b"\x04\xc2" + struct.pack(">H", 60)
                         + chaine("suivi-%d" % os.getpid()) + chaine("bblp") + chaine(code)))
        t, corps = lire_paquet(s)
        if t != 0x20 or corps[1]:
            raise PermissionError(tr("code d'accès refusé (relance avec --config)"))
        s.sendall(paquet(0x82, b"\x00\x01" + chaine(f"device/{serie}/report") + b"\x00"))
        def envoyer(message):
            s.sendall(paquet(0x30, chaine(f"device/{serie}/request") + json.dumps(message).encode()))
        envoyer({"pushing": {"sequence_id": "0", "command": "pushall"}})
        while not a_envoyer.empty():  # jamais une vieille commande après une coupure
            a_envoyer.get()
        etat["connexion"] = "ok"
        ping = recu = time.time()
        while True:
            if time.time() - ping > 20:
                s.sendall(b"\xc0\x00")
                ping = time.time()
            while not a_envoyer.empty():
                envoyer(a_envoyer.get())
            s.settimeout(.5)  # attente courte, pour envoyer vite les commandes
            try:
                premier = lire(s, 1)
            except socket.timeout:
                if time.time() - recu > 60:
                    raise
                continue
            finally:
                s.settimeout(20)
            recu = time.time()
            t, corps = lire_paquet(s, premier)
            if t >> 4 == 3:
                deb = 2 + struct.unpack(">H", corps[:2])[0] + (2 if t & 6 else 0)
                fusionner(json.loads(corps[deb:]).get("print", {}))

def images(ip, serie, code):
    """Caméra des A1/P1 : port 6000, une suite d'images JPEG."""
    with connecter(ip, 6000, serie) as s:
        s.sendall(struct.pack("<IIII32s32s", 0x40, 0x3000, 0, 0, b"bblp", code.encode()))
        while True:
            n = struct.unpack("<I", lire(s, 16)[:4])[0]
            if n > 10_000_000:
                raise ValueError("image invalide")
            yield lire(s, n)

class Ftp(ftplib.FTP_TLS):
    """Fichiers de l'imprimante, en lecture : port 990, chiffré dès la connexion."""
    def __init__(self, ip, serie, code):
        super().__init__(timeout=20)
        self.host, self.sock = ip, connecter(ip, 990, serie)
        self.af, self.file = self.sock.family, self.sock.makefile("r", encoding=self.encoding)
        self.welcome = self.getresp()
        self.login("bblp", code)
        self.prot_p()
    def ntransfercmd(self, cmd, rest=None):
        c, taille = ftplib.FTP.ntransfercmd(self, cmd, rest)
        return self.sock.context.wrap_socket(c, session=self.sock.session), taille  # même session exigée
    def lire(self, cmd):
        self.voidcmd("TYPE I")
        with self.transfercmd(cmd) as c:
            b = b"".join(iter(lambda: c.recv(65536), b""))
        self.voidresp()
        return b

def telecharger():
    """Copie le G-code de l'impression en cours depuis l'imprimante. Vrai si elle l'avait."""
    nom, fichier = etat.get("subtask_name") or "", os.path.basename(etat.get("gcode_file") or "")
    voulus = {nom + ".3mf", nom + ".gcode.3mf", fichier}
    with Ftp(**imprimante) as ftp:
        for dossier in ("/cache/", "/"):
            try:
                noms = ftp.lire("NLST " + dossier).decode(errors="replace").splitlines()
            except ftplib.error_perm:  # dossier absent
                continue
            trouve = next((n for n in map(os.path.basename, noms) if n in voulus and n.endswith(".3mf")), None)
            if trouve:
                with zipfile.ZipFile(io.BytesIO(ftp.lire("RETR " + dossier + trouve))) as z:
                    plateaux = [n for n in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)]
                    if not plateaux:
                        return False
                    n = next((p for p in plateaux if os.path.basename(p) == fichier), plateaux[0])
                    os.makedirs(DONNEES, exist_ok=True)
                    chemin = os.path.join(DONNEES, os.path.basename(n))
                    with open(chemin + ".tmp", "wb") as f:
                        f.write(z.read(n))
                    os.replace(chemin + ".tmp", chemin)
                return True
    return False

def recuperer():
    """Bambu Studio efface ses G-code quand on change de projet : l'imprimante, elle, garde le sien."""
    tache, fait, essai = None, False, 0
    while True:
        time.sleep(3)
        if etat.get("gcode_state") not in ("RUNNING", "PAUSE") or not etat.get("total_layer_num"):
            continue
        try:
            t = etat.get("subtask_id"), etat.get("subtask_name")
            if t != tache:
                for f in copies():  # celui d'une autre impression
                    os.remove(f)
                tache, fait, essai = t, False, 0
            if not fait and time.time() - essai > 60 and not choisir(lister(), etat):
                essai = time.time()
                fait = telecharger()
        except (OSError, EOFError, ValueError, zipfile.BadZipFile, ftplib.Error) as e:
            print("G-code :", e, file=sys.stderr)

cam = threading.Condition()
cam_etat = {"demande": 0, "actif": False, "n": 0, "image": b""}

def filmer():
    """Une seule connexion caméra, partagée entre tous les onglets, coupée quand plus personne ne regarde."""
    try:
        for image in images(**imprimante):
            with cam:
                cam_etat.update(image=image, n=cam_etat["n"] + 1)
                cam.notify_all()
            if time.time() - cam_etat["demande"] > 15:
                break
    except Exception as e:
        print("Caméra :", e, file=sys.stderr)
    with cam:
        cam_etat["actif"] = False

def image_suivante(vu):
    """(numéro, JPEG) de la première image différente de « vu », ou None."""
    with cam:
        cam_etat["demande"] = time.time()
        if not cam_etat["actif"]:
            cam_etat["actif"] = True
            vu = cam_etat["n"]  # la dernière image date d'avant la coupure
            threading.Thread(target=filmer, daemon=True).start()
        if cam.wait_for(lambda: cam_etat["n"] != vu, 12):
            return cam_etat["n"], cam_etat["image"]

def suivre():
    while True:
        try:
            ecouter(**imprimante)
        except socket.timeout:
            etat["connexion"] = tr("L'imprimante ne répond pas. Si elle est allumée, ferme les fenêtres Bambu Studio en trop : elle n'accepte que quelques connexions.")
        except Exception as e:
            etat["connexion"] = tr("Imprimante injoignable : {e}", e=e)
        print(etat["connexion"], file=sys.stderr)
        time.sleep(5)
        try:
            # la même adresse d'abord, puis tout le réseau : l'IP a peut-être changé
            trouve = essayer(imprimante["ip"], imprimante["serie"]) or next(iter(chercher(imprimante["serie"])), None)
        except OSError:
            trouve = None  # ordinateur hors réseau
        if trouve:
            imprimante["ip"] = trouve[0]
        else:
            etat["connexion"] = tr("Imprimante introuvable sur le réseau, la recherche continue…")
            time.sleep(15)

def demo():
    f = lister()
    with open(f[0]["id"], encoding="utf-8", errors="replace") as g:
        reperes = re.findall(r"^M73 (?:P(\d+) R(\d+)|L(\d+))", g.read(), re.M)
    # accéléré 30 fois : une minute d'impression en 2 s
    etat.update(connexion="ok", subtask_name="Demo", gcode_state="RUNNING", spd_mag=3000,
                nozzle_temper=220, nozzle_target_temper=220, bed_temper=65, bed_target_temper=65,
                total_layer_num=f[0]["couches"], gcode_file="plate_%s.gcode" % f[0]["plateau"])
    while True:
        for p, r, l in reperes:
            fusionner({"layer_num": int(l)} if l else {"mc_percent": int(p), "mc_remaining_time": int(r)})
            time.sleep(1)


def fichier_plateau(modele):
    """Plateau 3D de ce modèle d'imprimante, d'après les profils de Bambu Studio."""
    machines = os.path.join(PROFILS, "machine")
    if modele + ".json" not in os.listdir(machines):  # jamais un chemin venu de la page
        raise KeyError(modele)
    with open(os.path.join(machines, modele + ".json"), encoding="utf-8") as f:
        return os.path.join(PROFILS, os.path.basename(json.load(f)["bed_model"]))


# --- Page web ----------------------------------------------------------------
def hote_permis(hote):
    """Refuse les noms de domaine : un site pourrait faire pointer le sien vers cette machine."""
    if ECOUTE == "127.0.0.1":
        return hote in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")
    return bool(re.fullmatch(r"(\d+\.\d+\.\d+\.\d+|[\w-]+(\.local)?)(:\d+)?", hote or "", re.ASCII))

class Page(BaseHTTPRequestHandler):
    def do_POST(self):
        # seule notre page peut commander l'imprimante, pas un autre site ouvert dans le navigateur
        hote = self.headers.get("Host")
        if not hote_permis(hote) or self.headers.get("Origin") != f"http://{hote}":
            return self.send_error(403)
        if not imprimante or etat.get("connexion") != "ok":
            return self.send_error(503)
        message = commande(self.path.rpartition("/commande/")[2])
        if not message:
            return self.send_error(409)
        a_envoyer.put(message)
        self.rep(b"{}", "application/json")

    def do_GET(self):
        if not hote_permis(self.headers.get("Host")):
            return self.send_error(403)
        if self.path == "/":
            with open(os.path.join(ICI, "page.html"), encoding="utf-8") as f:
                page = f.read().replace('lang="fr"', f'lang="{LANGUE}"', 1).replace(
                    "const TRAD = {}", "const TRAD = " + json.dumps(TRAD).replace("<", "\\u003c"), 1)
            return self.rep(page.encode(), "text/html; charset=utf-8")
        if self.path.startswith("/camera"):
            return self.camera()
        if self.path == "/historique":
            return self.rep(json.dumps(lire_historique()).encode(), "application/json")
        if self.path == "/logo.svg" or self.path.startswith("/plateau.stl"):
            try:
                with open(fichier_plateau(unquote(self.path.partition("?")[2])) if "stl" in self.path else
                          os.path.join(PROFILS, "bbl-3dp-logo.svg"), "rb") as f:
                    return self.rep(f.read(), "model/stl" if "stl" in self.path else "image/svg+xml")
            except (OSError, ValueError, KeyError):
                return self.send_error(404)
        fichiers = lister()
        if self.path == "/etat":
            cles = ("connexion", "subtask_name", "gcode_state", "layer_num", "total_layer_num",
                    "mc_percent", "mc_remaining_time", "spd_mag", "nozzle_temper",
                    "nozzle_target_temper", "bed_temper", "bed_target_temper", "eveil")
            r = {k: etat.get(k) for k in cles}
            r["lumiere"] = lumiere()
            r["age"] = time.time() - etat.get("sync", time.time())
            r.update(fichiers=[dict(f, id=str(hash(f["id"]))) for f in fichiers])
            c = choisir(fichiers, etat)
            r["choisi"] = c and str(hash(c))
            return self.rep(json.dumps(r).encode(), "application/json")
        for f in fichiers:
            if self.path == "/gcode/" + str(hash(f["id"])):
                with open(f["id"], "rb") as g:
                    return self.rep(g.read(), "text/plain; charset=utf-8")
        self.send_error(404)

    def camera(self):
        if not imprimante:
            return self.send_error(503)
        vu = self.path.partition("?")[2]
        r = image_suivante(int(vu) if vu.isdigit() else 0)
        if not r:
            return self.send_error(502)
        self.rep(r[1], "image/jpeg", r[0])

    def rep(self, corps, type_, numero_image=0):
        self.send_response(200)
        self.send_header("Content-Type", type_)
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-N", str(numero_image))
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *a):
        pass


def config():
    c = {}
    if os.path.exists(CONFIG) and "--config" not in sys.argv:
        with open(CONFIG, encoding="utf-8") as f:
            c = json.load(f)
    ip, code = os.environ.get("PRINTER_IP"), os.environ.get("PRINTER_CODE")  # paramètres du conteneur Docker
    if ip and ip != c.get("ip"):
        c = {"ip": ip}  # peut-être une autre imprimante : son numéro de série est relu
    if code:
        c["code"] = code
    elif ECOUTE != "127.0.0.1" and not c.get("code"):
        sys.exit(tr("Indique le code d'accès de l'imprimante dans PRINTER_CODE."))
    if "--ip" in sys.argv[:-1]:
        c["ip"] = sys.argv[sys.argv.index("--ip") + 1]
    print(tr("Recherche de l'imprimante sur le réseau…"), flush=True)
    serie = c.get("serie")
    directe = c.get("ip") and essayer(c["ip"], serie)
    trouvees = [directe] if directe else chercher(serie)
    if len(trouvees) > 1:
        for i, (ip, n) in enumerate(trouvees, 1):
            print(f"  {i}. {ip}  (…{n[-4:]})")
        if code:  # personne pour répondre
            sys.exit(tr("Plusieurs imprimantes : indique l'adresse de la bonne dans PRINTER_IP."))
        choix = input(tr("Quelle imprimante ? Numéro : ")).strip()
        trouvees = [trouvees[int(choix) - 1]] if choix.isdigit() and 0 < int(choix) <= len(trouvees) else trouvees[:1]
    if trouvees:
        print(tr("Imprimante trouvée : {ip}", ip=trouvees[0][0]))
    elif not serie:
        sys.exit(tr("Imprimante introuvable. Vérifie qu'elle est allumée et sur le même réseau que cet ordinateur, ou relance avec --ip suivi de son adresse."))
    ip, serie = trouvees[0] if trouvees else (c.get("ip", ""), serie)
    code = c.get("code") or getpass.getpass(tr("Code d'accès (écran de l'imprimante, réglages réseau ; masqué) : ")).strip()
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    with os.fdopen(os.open(CONFIG, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump({"serie": serie, "code": code, "ip": ip}, f)
    return {"ip": ip, "serie": serie, "code": code}


class Serveur(ThreadingHTTPServer):
    # HTTPServer cherche le nom de l'ordinateur sur le réseau, ce qui peut bloquer 30 s sur Mac
    server_bind = socketserver.TCPServer.server_bind


def deja_lance():
    try:
        with urlopen(f"http://127.0.0.1:{PORT}/etat", timeout=3) as r:
            return "connexion" in json.load(r)
    except (OSError, ValueError):
        return False


if __name__ == "__main__":
    for flux in (sys.stdout, sys.stderr):
        flux.reconfigure(errors="replace")  # consoles Windows sans tous les alphabets
    if deja_lance():
        print(tr("Le suivi tourne déjà, la page s'ouvre."))
        webbrowser.open(f"http://localhost:{PORT}")
        sys.exit()
    if "--demo" in sys.argv:
        cible = demo
        if not lister():
            sys.exit(tr("Aucun G-code trouvé : tranche un modèle dans Bambu Studio."))
    else:
        cible = suivre
        imprimante.update(config())
        threading.Thread(target=eveil, daemon=True).start()
        threading.Thread(target=recuperer, daemon=True).start()
    serveur = Serveur((ECOUTE, PORT), Page)
    threading.Thread(target=cible, daemon=True).start()
    print(tr("Suivi ouvert sur {url} (Ctrl+C pour arrêter)", url=f"http://localhost:{PORT}"), flush=True)
    if "--sans-navigateur" not in sys.argv:
        webbrowser.open(f"http://localhost:{PORT}")
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        pass
