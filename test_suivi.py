"""Fausse imprimante locale (MQTT + caméra) : python3 test_suivi.py"""
import http.client, json, os, re, socket, ssl, struct, subprocess, tempfile, threading, time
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
    s.lister = lambda: [{"id": os.path.join(d, "g"), "couches": 9, "plateau": 1, "date": 1}]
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

# commandes : seulement quand elles ont un sens
s.etat.update(gcode_state="RUNNING", lights_report=[{"node": "chamber_light", "mode": "off"}])
assert s.commande("pause")["print"]["command"] == "pause" and s.commande("stop") and not s.commande("resume")
assert s.commande("lumiere-on")["system"]["led_mode"] == "on" and s.lumiere() == "off" and not s.commande("autre")
s.etat["gcode_state"] = "FINISH"
assert not any(map(s.commande, ("pause", "resume", "stop")))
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
            with ctx.wrap_socket(l.accept()[0], server_side=True) as c:
                role(c)
        threading.Thread(target=serveur, daemon=True).start()
    s.socket.create_connection = lambda a, t=None: vrai((a[0], ports[a[1]]), t)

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
        web = s.ThreadingHTTPServer(("127.0.0.1", 0), s.Page)
        s.PORT = web.server_port
        threading.Thread(target=web.serve_forever, daemon=True).start()
        def poster(nom, origine):
            h = http.client.HTTPConnection("localhost", s.PORT)
            h.sock = vrai(("127.0.0.1", s.PORT))
            h.request("POST", "/commande/" + nom, headers={"Origin": origine} if origine else {})
            return h.getresponse().status
        ici = f"http://localhost:{s.PORT}"
        vus.extend([poster("pause", "http://ailleurs.example"), poster("pause", None), poster("resume", ici), poster("pause", ici)])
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
    assert vus == [403, 403, 409, 200, {"print": {"sequence_id": "0", "command": "pause", "param": ""}}], vus

    def cam(c):
        assert s.lire(c, 80)[16:] == struct.pack("32s32s", b"bblp", b"secret")
        for j in (b"\xff\xd8un\xff\xd9", b"\xff\xd8" + b"z" * 50000 + b"\xff\xd9"):
            c.sendall(struct.pack("<IIII", len(j), 0, 1, 0) + j)
        time.sleep(.3)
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
print("ok")
