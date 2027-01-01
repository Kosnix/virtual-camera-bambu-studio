"""Fausse imprimante locale (MQTT + caméra) : python3 test_suivi.py"""
import http.client, io, json, os, re, socket, ssl, struct, subprocess, tempfile, threading, time, zipfile
import suivi as s

# chaque texte affiché existe dans les six langues, avec les mêmes {valeurs}
def lire(nom):
    with open(os.path.join(s.ICI, nom), encoding="utf-8") as f:
        return f.read()
page, trad = lire("page.html"), json.loads(lire("langues.json"))
html, js = page.split("<script>")
textes = {m[1] for m in re.findall(r"""\btr\((['"])(.+?)\1""", js + lire("suivi.py"))}
textes |= {x.strip() for x in re.findall(r">([^<>]*[A-Za-zÀ-ÿ]{2}[^<>]*)<", html.split("</style>")[1])}
textes |= set(re.findall(r'(?:aria-label|alt)="([^"]+)"', html)) | set(re.findall(r"\['([^']+)', \[\d", js)) | {"Déplacement"}
assert len(textes) > 90 and not textes - set(trad), textes - set(trad)
assert not set(trad) - textes - {re.search("<title>(.*)<", html)[1]}, set(trad) - textes
for fr, autres in trad.items():
    assert sorted(autres) == ["en", "es", "it", "ru", "zh"], fr
    for x in autres.values():
        assert x and sorted(re.findall(r"{\w+}", x)) == sorted(re.findall(r"{\w+}", fr)), x

# notifications et veille, sur le vrai système (dans l'intégration continue seulement)
if os.environ.get("CI"):
    n = s.notifier("Test", "notification")
    assert not s.WINDOWS or n.wait(90) == 0
    liberer = s.garder_eveille()
    print("veille :", "bloquée" if liberer else "impossible ici", "; réseaux :", len(s.reseaux()))
    assert liberer or not (s.WINDOWS or s.MAC)
    assert s.reseaux()
    if liberer:
        liberer()

for n in (0, 127, 128, 20000):
    a, b = socket.socketpair()
    threading.Thread(target=a.sendall, args=(s.paquet(0x30, b"x" * n),)).start()
    assert s.lire_paquet(b) == (0x30, b"x" * n)

F = [{"id": "a", "date": 3, "couches": 10, "plateau": 1}, {"id": "b", "date": 1, "couches": 10, "plateau": 2},
     {"id": "c", "date": 9, "couches": 5, "plateau": 2}]
assert s.choisir(F, {"total_layer_num": 10, "gcode_file": "/data/Metadata/plate_2.gcode"}) == "b"
assert s.choisir(F, {"total_layer_num": 10}) == "a"
assert s.choisir(F, {}) is None

assert s.alerte({}, {"gcode_state": "FINISH"}) is None  # état déjà là au lancement
assert s.alerte({"gcode_state": "RUNNING", "subtask_name": "x"}, {"gcode_state": "FINISH"}) == (s.tr("Impression terminée"), "x")
assert s.alerte({"gcode_state": "RUNNING"}, {"gcode_state": "RUNNING"}) is None
assert s.alerte({"gcode_state": "RUNNING", "print_error": 0}, {"print_error": 0x0300400C})[1].endswith("0300400C)")
assert s.alerte({"gcode_state": "RUNNING", "print_error": 0}, {"mc_percent": 3}) is None

# historique : une impression suivie du début à la fin, puis une arrêtée à 40 %, avec relance du suivi entre-temps
with tempfile.TemporaryDirectory() as d:
    s.DONNEES, s.notifier = d, lambda *a: None
    lister, s.lister = s.lister, lambda: [{"id": os.path.join(d, "g"), "couches": 9, "plateau": 1, "date": 1}]
    with open(os.path.join(d, "g"), "w") as f:
        f.write("; model printing time: 1h 0m 0s; total estimated time: 1h 10m 5s\n; total filament weight [g] : 10.50,2.50\n")
    assert s.infos_gcode(os.path.join(d, "g")) == (13.0, 4205)
    s.imprimante["ip"] = "x"
    s.fusionner({"gcode_state": "RUNNING", "subtask_id": "1", "subtask_name": "A", "total_layer_num": 9, "mc_percent": 0})
    assert s.doit_veiller()
    s.fusionner({"gcode_state": "FINISH"})
    assert not s.doit_veiller()
    s.fusionner({"gcode_state": "FINISH"})  # répété par l'imprimante : pas de doublon
    s.etat.clear()
    s.fusionner({"gcode_state": "RUNNING", "subtask_id": "2", "subtask_name": "B", "total_layer_num": 9, "mc_percent": 40, "mc_remaining_time": 40})
    s.fusionner({"gcode_state": "PAUSE"}); s.fusionner({"gcode_state": "RUNNING"}); s.fusionner({"gcode_state": "FAILED"})
    b, a = s.lire_historique()
    assert (a["nom"], a["resultat"], a["exact"], a["grammes"]) == ("A", "FINISH", True, 13.0)
    assert (b["nom"], b["resultat"], b["exact"], b["grammes"]) == ("B", "FAILED", False, 5.2)
    assert 1790 < b["fin"] - b["debut"] < 1815  # 1 h 10 estimée moins 40 min restantes
    s.imprimante.clear(); s.etat.clear()

# commandes : la lumière, et rien d'autre
s.etat.update(gcode_state="RUNNING", lights_report=[{"node": "chamber_light", "mode": "off"}])
assert s.commande("lumiere-on")["system"]["led_mode"] == "on" and s.lumiere() == "off" 
assert not any(map(s.commande, ("pause", "resume", "stop", "autre", "")))
s.etat.clear()

with tempfile.TemporaryDirectory() as d:
    cle, cert = os.path.join(d, "k"), os.path.join(d, "c")
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", cle, "-out", cert,
                    "-days", "2", "-subj", "/CN=SERIE1"], check=True, capture_output=True)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert, cle)
    s.CA = cert
    vrai = socket.create_connection
    ports = {}
    def ecoute(port, role):
        l = socket.create_server(("127.0.0.1", 0))
        ports[port] = l.getsockname()[1]
        def serveur():
            try:
                with ctx.wrap_socket(l.accept()[0], server_side=True) as c:
                    role(c)
            except OSError:  # le client a raccroché
                pass
        threading.Thread(target=serveur, daemon=True).start()
    s.socket.create_connection = lambda a, t=None, **_: vrai((a[0], ports[a[1]]), t)

    def mqtt(c):
        t, corps = s.lire_paquet(c)
        assert t == 0x10 and corps.endswith(s.chaine("bblp") + s.chaine("secret"))
        c.sendall(b"\x20\x02\x00\x00")
        t, corps = s.lire_paquet(c)
        assert t == 0x82 and b"device/SERIE1/report" in corps
        c.sendall(b"\x90\x03\x00\x01\x00")
        assert b"pushall" in s.lire_paquet(c)[1]
        for p in ({"layer_num": 4, "total_layer_num": 10}, {"layer_num": 5}):
            c.sendall(s.paquet(0x30, s.chaine("device/SERIE1/report") + json.dumps({"print": p}).encode()))
        # une page étrangère est refusée, la nôtre passe, et la commande arrive à l'imprimante
        while s.etat.get("layer_num") != 5:
            time.sleep(.05)
        s.etat["gcode_state"] = "RUNNING"
        web = s.Serveur(("127.0.0.1", 0), s.Page)
        s.PORT = web.server_address[1]
        threading.Thread(target=web.serve_forever, daemon=True).start()
        def poster(nom, origine):
            h = http.client.HTTPConnection("localhost", s.PORT)
            h.sock = vrai(("127.0.0.1", s.PORT))
            h.request("POST", "/commande/" + nom, headers={"Origin": origine} if origine else {})
            return h.getresponse().status
        ici = f"http://localhost:{s.PORT}"
        vus.extend([poster("lumiere-on", "http://ailleurs.example"), poster("lumiere-on", None), poster("stop", ici), poster("lumiere-on", ici)])
        vus.append(json.loads(s.lire_paquet(c)[1].partition(b"/request")[2]))
    vus = []
    s.imprimante["ip"] = "x"
    s.historiser = lambda avant: None
    ecoute(8883, mqtt)
    try:
        s.ecouter("127.0.0.1", "SERIE1", "secret")
    except ConnectionError:
        pass
    assert s.etat["layer_num"] == 5 and s.etat["total_layer_num"] == 10, s.etat
    assert vus[:4] == [403, 403, 409, 200] and vus[4] == s.commande("lumiere-on"), vus

    # G-code effacé par Bambu Studio : repris sur l'imprimante (faux serveur FTPS)
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("Metadata/plate_3.gcode", "; total layer number: 217\n")
    def ftp(c):
        recus, f = [], c.makefile("rw", encoding="utf-8", newline="")
        def dire(t):
            f.write(t + "\r\n")
            f.flush()
        dire("220 ok")
        for l in f:
            cmd, _, arg = l.strip().partition(" ")
            if cmd == "PASV":
                attente = []
                ecoute("data", lambda d: d.sendall(attente[0]))
                p = ports["data"]
                ports[p] = p
                dire("227 (127,0,0,1,%d,%d)" % divmod(p, 256))
            elif cmd in ("NLST", "RETR"):
                attente.append("autre.3mf\r\npièce.3mf\r\n".encode() if cmd == "NLST" else z.getvalue())
                assert cmd == "NLST" or arg == "/cache/pièce.3mf", arg
                dire("150 ok")
                dire("226 ok")
            elif cmd == "QUIT":
                return dire("221 ok")
            else:
                dire({"USER": "331 ok", "PASS": "230 ok"}.get(cmd, "200 ok"))
    ecoute(990, ftp)
    s.imprimante.update(ip="127.0.0.1", serie="SERIE1", code="secret")
    s.DONNEES, s.TRANCHES = os.path.join(d, "donnees"), d
    s.lister = lister
    s.etat.update(subtask_name="pièce", total_layer_num=217)
    assert s.choisir(s.lister(), s.etat) is None and s.telecharger()
    assert os.path.basename(s.choisir(s.lister(), s.etat)) == "plate_3.gcode"

    def cam(c):
        assert s.lire(c, 80)[16:] == struct.pack("32s32s", b"bblp", b"secret")
        for j in (b"\xff\xd8un\xff\xd9", b"\xff\xd8" + b"z" * 50000 + b"\xff\xd9"):
            c.sendall(struct.pack("<IIII", len(j), 0, 1, 0) + j)
            time.sleep(1)  # le temps de lire chaque image avant la suivante, même sur une machine lente
    ecoute(6000, cam)
    f = s.images("127.0.0.1", "SERIE1", "secret")
    assert next(f) == b"\xff\xd8un\xff\xd9" and len(next(f)) == 50004

    ecoute(6000, cam)
    s.imprimante.update(ip="127.0.0.1", serie="SERIE1", code="secret")
    n, image = s.image_suivante(0)
    assert n == 1 and image == b"\xff\xd8un\xff\xd9" and s.image_suivante(1)[0] == 2

    ecoute(6000, lambda c: None)
    try:
        s.connecter("127.0.0.1", 6000, "AUTRE")
        assert False, "mauvaise imprimante acceptée"
    except ConnectionError:
        pass
# page ouverte au réseau local (Docker) : adresses et noms locaux, jamais un nom de domaine
assert s.hote_permis(f"localhost:{s.PORT}") and not s.hote_permis("192.168.1.9:8799")
s.ECOUTE = "0.0.0.0"
assert all(map(s.hote_permis, ("192.168.1.9:8799", "nas:80", "nas.local", "localhost:1")))
assert not any(map(s.hote_permis, ("pirate.example", "pirate.example:8799", "1.2.3.4.pirate.example", "nas.local.example", "", None)))
print("ok")
