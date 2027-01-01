<p align="center"><img src="docs/logo.svg" width="140" alt="Une petite imprimante 3D avec une caméra en guise de tête"></p>

# Virtual Camera Bambu Studio

[English](README.md) · **Français**

Regarde ton impression Bambu Lab grandir en 3D, en direct, dans ton navigateur. La page rejoue le G-code tranché dans Bambu Studio au rythme de la vraie imprimante : la pièce, la tête, le filament et le plateau bougent à mesure que l'impression avance.

![La caméra virtuelle avec une impression en trois couleurs sur une Bambu Lab A1](docs/printer.jpg)

Pas de compte, pas de cloud, rien à installer à part Python : ton ordinateur parle directement à l'imprimante sur ton réseau local.

## Ce que ça fait

- **Caméra virtuelle.** Tourne autour de la pièce pendant qu'elle s'imprime, dans les couleurs de tes filaments. Les dernières secondes de plastique ressortent dans la couleur opposée, puis s'effacent en douceur.
- **Deux curseurs.** L'un avance couche par couche, l'autre dans le temps. Les deux t'indiquent à quelle heure l'impression en sera là. Quand tu les déplaces, un point orange marque où en est vraiment l'impression.
- **Pauses programmées.** Les pauses ajoutées dans Bambu Studio apparaissent en traits jaunes sur les deux curseurs, et dans une liste avec l'heure prévue. Clique sur l'une d'elles pour voir la pièce à ce moment-là.
- **Ton imprimante dessinée en 3D.** Les séries A1, P, X et H ont chacune leur forme et leurs mouvements : sur l'A1 le plateau coulisse, sur les modèles fermés il descend.
- **Lumière.** Allume et éteins celle de l'imprimante, la virtuelle suit.
- **Vraie caméra** à côté de la virtuelle, avec un plein écran (séries A1 et P1).
- **Supports** à masquer ou à mettre en surbrillance.
- **Types de lignes** dans des couleurs proches de celles de Bambu Studio.
- **Toutes tes couleurs.** Une impression multicolore affiche une bobine par filament.
- **D'un coup d'œil :** avancement, temps restant, heure de fin, températures, action en cours.
- **Notifications** quand une impression se termine, s'arrête, se met en pause ou signale une erreur.
- **Historique** avec la durée, le filament et le résultat.
- **Garde l'ordinateur éveillé** pendant une impression, et seulement là.

| Un modèle fermé | Types de lignes | Supports en surbrillance |
|---|---|---|
| ![Une X1 Carbon avec sa pièce à l'intérieur](docs/enclosed.jpg) | ![Vue par types de lignes](docs/line-types.jpg) | ![Supports en rose](docs/supports.jpg) |

L'interface suit la langue du système : français, anglais, espagnol, italien, russe ou chinois.

## Installer

Il te faut [Python 3.9 ou plus récent](https://www.python.org/downloads/), [Bambu Studio](https://bambulab.com/fr/download/studio) et une imprimante sur le même réseau que ton ordinateur.

**macOS et Linux :** colle cette ligne dans un terminal.

```bash
curl -fsSL https://raw.githubusercontent.com/Kosnix/virtual-camera-bambu-studio/main/install.sh | bash
```

**Windows :** colle cette ligne dans PowerShell ou l'invite de commandes.

```bat
cmd /c "curl -fsSLo %TEMP%\vc.bat https://raw.githubusercontent.com/Kosnix/virtual-camera-bambu-studio/main/install.bat && %TEMP%\vc.bat"
```

Elle installe le programme, met son icône sur le bureau et le lance. Les fois suivantes, double-clique sur cette icône. Pour mettre à jour, relance la même ligne : ton historique et tes réglages sont conservés.

Sous Linux, le programme est aussi dans le menu des applications. Certains bureaux demandent un clic droit sur l'icône puis « Autoriser le lancement », une seule fois ; d'autres, comme GNOME sur Fedora, n'affichent aucune icône sur le bureau.

### Premier lancement, pas à pas

1. **Allume l'imprimante** et connecte-la au même réseau que ton ordinateur.
2. **Trouve le code d'accès** sur l'écran de l'imprimante. Il fait 8 caractères. Les menus changent un peu selon la version du logiciel interne :

   | Imprimante | Où regarder |
   |---|---|
   | A1, A1 mini | Paramètres (troisième page) → mode LAN uniquement (*LAN Only Mode*) |
   | P1P, P1S | Paramètres → WLAN, tout en bas |
   | Série X1 | Paramètres → Général ou Réseau, sous *LAN Only* |
   | Série H2 et autres | Paramètres → mode LAN uniquement (*LAN Only Mode*) |

   Ouvre simplement cette page pour lire le code : pas besoin d'activer le mode LAN. Si le code n'apparaît pas ou n'affiche que des zéros, active ce mode puis désactive-le.
3. **Lance le programme.** Il cherche l'imprimante et affiche `Imprimante trouvée`. Si tu en as plusieurs, tape le numéro de la bonne.
4. **Tape le code d'accès** quand tu vois `Code d'accès (écran de l'imprimante, réglages réseau ; masqué) :`, puis appuie sur Entrée. **Rien ne s'affiche pendant que tu tapes, c'est normal.** Respecte les majuscules et les minuscules.
5. **La page s'ouvre** sur `http://localhost:8799`. Le point sous le nom de l'impression devient vert pendant qu'elle imprime.
6. **Le modèle 3D** apparaît tout seul. Il vient de Bambu Studio sur le même ordinateur ou, si Bambu Studio ne l'a plus, de l'imprimante, qui garde le fichier qu'elle imprime.

Le code est retenu, tu ne le tapes qu'une fois. C'est comme un mot de passe pour ton imprimante : ne le partage pas.

### Changer le code ou l'imprimante

Si la page dit que le code d'accès est refusé, ou si celui de l'imprimante a changé, ferme la fenêtre du programme, puis lance :

- **macOS :** `/usr/bin/python3 "$HOME/Library/Application Support/SuiviBambu/suivi.py" --config`
- **Linux :** `python3 ~/.local/share/SuiviBambu/suivi.py --config`
- **Windows (invite de commandes) :** `"%APPDATA%\SuiviBambu\start.bat" --config`

### Si le bouton de la lumière ne fait rien

Le code d'accès suffit pour suivre l'impression. Il a aussi suffi pour la lumière sur l'A1 testée, mais les logiciels internes récents peuvent refuser les commandes d'autres programmes. Le **mode développeur** (*Developer Mode*) de Bambu Lab les autorise de nouveau : active le mode LAN uniquement dans le même menu, puis le mode développeur plus bas.

**Réfléchis bien avant :** l'imprimante quitte alors le cloud Bambu Lab, donc l'application Bambu Handy et l'impression à distance ne marchent plus, et tout appareil de ton réseau qui a le code peut la commander. Tout le reste fonctionne sans ce mode. Voir [l'explication de Bambu Lab](https://wiki.bambulab.com/en/knowledge-sharing/enable-developer-mode) (en anglais).

### Sur un NAS ou un serveur, avec Docker

La page est alors visible depuis tous les appareils de la maison, même ordinateur éteint. Bambu Studio n'est pas nécessaire : le modèle 3D vient de l'imprimante.

Colle ceci dans l'écran Docker Compose de ton NAS, ou enregistre-le sous le nom `compose.yaml` et lance `docker compose up -d`. Remplis le code d'accès ; l'imprimante est trouvée toute seule.

```yaml
# Un service par imprimante. Page : http://<cette machine>:8799
services:
  virtual-camera:
    image: ghcr.io/kosnix/virtual-camera-bambu-studio:latest
    container_name: virtual-camera
    network_mode: host # pour trouver l'imprimante tout seul
    restart: unless-stopped
    environment:
      PRINTER_CODE: "" # code d'accès, sur l'écran de l'imprimante
      PRINTER_IP: "" # seulement si tu as plusieurs imprimantes
      BAMBU_LANG: fr # en, fr, es, it, ru, zh
      PORT: 8799 # un autre pour chaque imprimante en plus
    volumes:
      - data:/data # historique et réglages ; un par imprimante
volumes:
  data:
```

Ouvre ensuite `http://` suivi de l'adresse du NAS et de `:8799`.

- **Plusieurs imprimantes :** copie le service sous un autre nom, avec pour chacun son `PRINTER_IP`, son `PORT`, son `container_name` et son volume.
- **Docker Desktop (Mac, Windows) :** remplace `network_mode: host` par `ports: ["8799:8799"]` et remplis `PRINTER_IP`.
- **Il n'y a pas de mot de passe :** tous ceux qui sont sur ton réseau peuvent voir la page et la caméra, et allumer la lumière. N'ouvre pas ce port sur Internet.
- Il n'y a pas de notifications, et le plateau est une plaque simple.
- **Sur téléphone :** un doigt tourne la vue, deux doigts zooment et la déplacent. La flèche en haut ouvre les détails et les réglages.
- **Mettre à jour :** `docker compose pull && docker compose up -d`.

### Sans installer

Télécharge le projet et lance `python3 suivi.py` (`py suivi.py` sous Windows). Ajoute `--demo` pour rejouer ton dernier tranchage sans imprimante.

## Quelles imprimantes ?

| Imprimante | Vue 3D et informations | Vraie caméra | Imprimante dessinée |
|---|---|---|---|
| A1 | ✅ testé sur une vraie | ✅ | ✅ |
| A1 mini, A2L | devrait marcher | devrait marcher sur l'A1 mini | ✅ |
| P1P, P1S | devrait marcher | devrait marcher | ✅ |
| P2S, X1, X2D et série H2 | devrait marcher | pas sur les modèles qui utilisent un autre système vidéo | ✅ |
| P3C, H3C | devrait marcher | inconnu | simplifiée |

Les imprimantes sont dessinées d'après leurs dimensions principales et des photos : les proportions sont approximatives.

Les logiciels internes récents peuvent refuser les commandes de lumière venant d'autres programmes. La page te prévient si l'imprimante ne réagit pas.

Seule l'A1 a été essayée en vrai. Si tu as un autre modèle, [dis-nous ce que ça donne](https://github.com/Kosnix/virtual-camera-bambu-studio/issues).

Le programme est développé sur macOS. Sur Windows et Linux, des tests automatiques vérifient la connexion, la caméra et la lumière avec une imprimante simulée.

## En cas de problème

Les options ci-dessous se mettent après le programme, par exemple `python3 suivi.py --config` dans son dossier.

- **Imprimante introuvable :** lance avec `--ip 192.168.1.50`, en mettant l'adresse affichée sur l'imprimante.
- **Mauvaise imprimante ou mauvais code :** lance avec `--config`.
- **L'imprimante ne répond pas :** ferme les fenêtres Bambu Studio en trop. Elle n'accepte que quelques connexions à la fois.
- **Pas de G-code correspondant :** le programme cherche dans Bambu Studio, puis sur l'imprimante, et réessaie toutes les minutes. Si rien ne vient, ouvre le projet dans Bambu Studio et tranche-le de nouveau.
- **La tête est en avance ou en retard :** règle « Avance de la tête ». L'imprimante n'envoie pas la position de sa tête, elle est donc estimée d'après le G-code.

Les variables d'environnement et le fonctionnement interne sont décrits dans le [README anglais](README.md#if-something-goes-wrong).

## Vie privée et sécurité

- Tout reste sur ton réseau local. Une fois installé, le programme ne contacte rien d'autre que ton imprimante.
- La page n'est accessible que depuis ton ordinateur (avec Docker, depuis ton réseau local), et un autre site ne peut pas envoyer de commande à travers elle.
- Le code d'accès est enregistré dans `~/.config/suivi-bambu.json`, pas dans ce dossier. Il n'est envoyé qu'à une imprimante dont le certificat Bambu Lab a été vérifié.

---

Projet indépendant, sans lien avec Bambu Lab ni approbation de sa part.
