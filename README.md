<p align="center"><img src="docs/logo.svg" width="140" alt="A little 3D printer with a camera for a head"></p>

# Virtual Camera Bambu Studio

[![tests](https://github.com/Kosnix/virtual-camera-bambu-studio/actions/workflows/test.yml/badge.svg)](https://github.com/Kosnix/virtual-camera-bambu-studio/actions/workflows/test.yml)

**English** · [Français](README.fr.md)

Watch your Bambu Lab print grow in 3D, live, in your browser. The page replays the G-code you sliced in Bambu Studio in step with the real printer: the part, the head, the filament and the plate move as the print advances.

![The virtual camera with a three-colour print on a Bambu Lab A1](docs/printer.jpg)

No account, no cloud, nothing to install besides Python: your computer talks directly to the printer on your local network.

## What it does

- **Virtual camera.** Turn around the part while it prints, in the filament colours you chose. The last few seconds of plastic glow in the opposite colour, then fade.
- **Two sliders.** One goes layer by layer, the other through time. Both tell you when the print will reach that point. When you move them, an orange dot marks where the print really is.
- **Scheduled pauses.** The pauses you added in Bambu Studio show as yellow lines on both sliders, and in a list with their expected time. Click one to see the part at that moment.
- **Your printer, drawn in 3D.** The A1, P, X and H series each have their own shape and movements: on the A1 the plate slides, on the enclosed models it goes down.
- **Light switch.** Turn the printer's light on and off; the virtual one follows.
- **Real camera** next to the virtual one, with a full-screen view (A1 and P1 series).
- **Supports** can be hidden or highlighted.
- **Line types** in colours close to those of Bambu Studio.
- **All your colours.** Multi-colour prints show one spool per filament.
- **At a glance:** progress, time left, end time, temperatures, current action.
- **Notifications** when a print finishes, stops, pauses or reports an error.
- **Print history** with duration, filament and result.
- **Keeps the computer awake** during a print, and only then.

| An enclosed model | Line types | Highlighted supports |
|---|---|---|
| ![An X1 Carbon with its part inside](docs/enclosed.jpg) | ![Line types view](docs/line-types.jpg) | ![Supports highlighted in pink](docs/supports.jpg) |

The interface follows your system language: English, French, Spanish, Italian, Russian or Chinese.

## Install

You need [Python 3.9 or later](https://www.python.org/downloads/), [Bambu Studio](https://bambulab.com/en/download/studio), and a printer on the same network as your computer.

**macOS and Linux:** paste this line in a terminal.

```bash
curl -fsSL https://raw.githubusercontent.com/Kosnix/virtual-camera-bambu-studio/main/install.sh | bash
```

**Windows:** paste this line in PowerShell or the command prompt.

```bat
cmd /c "curl -fsSLo %TEMP%\vc.bat https://raw.githubusercontent.com/Kosnix/virtual-camera-bambu-studio/main/install.bat && %TEMP%\vc.bat"
```

It installs the program, puts its icon on the desktop and starts it. Double-click that icon the next times. Run the same line again to update: your history and settings are kept.

On Linux, the program is also in the applications menu. Some desktops ask you to right-click the icon and choose "Allow Launching" once; others, like GNOME on Fedora, show no icons on the desktop at all.

### First start, step by step

1. **Turn the printer on** and connect it to the same network as your computer.
2. **Find the access code** on the printer's screen. It is made of 8 characters. The menus change a little with the firmware:

   | Printer | Where to look |
   |---|---|
   | A1, A1 mini | Settings (third page) → LAN Only Mode |
   | P1P, P1S | Settings → WLAN, at the bottom |
   | X1 series | Settings → General or Network, under LAN Only |
   | H2 series and others | Settings → LAN Only Mode |

   Just open that page to read the code: you do not need to turn LAN Only mode on. If the code is missing or only shows zeros, turn the mode on, then off again.
3. **Start the program.** It looks for the printer and shows `Printer found`. If you have several, type the number of the right one.
4. **Type the access code** when you see `Access code (printer screen, network settings; hidden):`, then press Enter. **Nothing appears while you type, that is normal.** Upper and lower case matter.
5. **The page opens** at `http://localhost:8799`. The dot under the print's name turns green while it is printing.
6. **The 3D model** appears by itself. It comes from Bambu Studio on the same computer or, if Bambu Studio no longer has it, from the printer, which keeps the file it is printing.

The code is remembered, so you only type it once. It works like a password for your printer: do not share it.

### Changing the code or the printer

If the page says the access code was refused, or if the printer's code has changed, close the program's window, then run:

- **macOS:** `/usr/bin/python3 "$HOME/Library/Application Support/SuiviBambu/suivi.py" --config`
- **Linux:** `python3 ~/.local/share/SuiviBambu/suivi.py --config`
- **Windows (command prompt):** `"%APPDATA%\SuiviBambu\start.bat" --config`

### If the light button does nothing

The access code is enough to follow the print. It was also all the light needed on the A1 we tested, but recent firmware may refuse commands from other programs. Bambu Lab's **Developer Mode** allows them again: turn on LAN Only Mode in the same menu, then Developer Mode further down.

**Think twice before doing so:** the printer then leaves the Bambu Lab cloud, so the Bambu Handy app and remote printing stop working, and any device on your network that has the code can control the printer. Everything else here works without it. See [Bambu Lab's explanation](https://wiki.bambulab.com/en/knowledge-sharing/enable-developer-mode).

### On a NAS or a server, with Docker

The page is then available from every device at home, even when your computer is off. Bambu Studio is not needed: the 3D model comes from the printer.

Paste this in your NAS's Docker Compose screen, or save it as `compose.yaml` and run `docker compose up -d`. Fill in the access code; the printer is found by itself.

```yaml
# One service per printer. Open http://<this machine>:8799
services:
  virtual-camera:
    image: ghcr.io/kosnix/virtual-camera-bambu-studio:latest
    container_name: virtual-camera
    network_mode: host # lets it find the printer by itself
    restart: unless-stopped
    environment:
      PRINTER_CODE: "" # access code, from the printer's screen
      PRINTER_IP: "" # only needed if you have several printers
      BAMBU_LANG: en # en, fr, es, it, ru, zh
      PORT: 8799 # use another one for each extra printer
    volumes:
      - data:/data # history and settings; one per printer
volumes:
  data:
```

Then open `http://` followed by the address of the NAS and `:8799`.

- **Several printers:** copy the service under another name, and give each one its own `PRINTER_IP`, `PORT`, `container_name` and volume.
- **Docker Desktop (Mac, Windows):** replace `network_mode: host` with `ports: ["8799:8799"]` and fill in `PRINTER_IP`.
- **There is no password:** anyone on your network can see the page and the camera, and switch the light. Do not open this port to the internet.
- There are no notifications, and the plate is a plain one.
- **On a phone:** one finger turns the view, two fingers zoom and move it. The arrow at the top opens the details and settings.
- **Update:** `docker compose pull && docker compose up -d`.

### Without installing

Download the project and run `python3 suivi.py` (`py suivi.py` on Windows). Add `--demo` to replay your latest slice without a printer.

## Which printers?

| Printer | 3D view and information | Real camera | Drawn printer |
|---|---|---|---|
| A1 | ✅ tested on a real one | ✅ | ✅ |
| A1 mini, A2L | should work | should work on the A1 mini | ✅ |
| P1P, P1S | should work | should work | ✅ |
| P2S, X1, X2D and H2 series | should work | not on models that use another video system | ✅ |
| P3C, H3C | should work | unknown | simplified |

The printers are drawn from their main dimensions and pictures, so proportions are approximate.

Recent firmware may refuse light commands coming from other programs. The page tells you if the printer does not react.

Only the A1 has been tried for real. If you own another model, please [open an issue](https://github.com/Kosnix/virtual-camera-bambu-studio/issues) and say how it went.

The program is developed on macOS. On Windows and Linux, automated tests cover the connection, the camera and the light against a simulated printer.

## If something goes wrong

The options below go after the program, for example `python3 suivi.py --config` in its folder.

- **Printer not found:** start with `--ip 192.168.1.50`, using the address shown on the printer.
- **Wrong printer or wrong code:** start with `--config`.
- **The printer does not answer:** close extra Bambu Studio windows. It only accepts a few connections at once.
- **No matching G-code:** the program looks in Bambu Studio, then on the printer, and tries again every minute. If nothing comes, open the project in Bambu Studio and slice it again.
- **The head is ahead or late:** adjust "Head offset". The printer does not send its head position, so it is estimated from the G-code.

| Setting (environment variable) | Use |
|---|---|
| `BAMBU_LANG` | Force a language: `en`, `fr`, `es`, `it`, `ru`, `zh` |
| `BAMBU_GCODE` | The `bamboo_model` folder, if Bambu Studio keeps its slices elsewhere (Flatpak) |
| `BAMBU_STUDIO` | The `resources` folder of Bambu Studio, used for the plate shapes |
| `PORT` | Another port than 8799 |

## Privacy and safety

- Everything stays on your local network. Once installed, the program contacts nothing but your printer.
- The page is only reachable from your own computer (with Docker, from your local network), and other websites cannot send commands through it.
- The access code is stored in `~/.config/suivi-bambu.json`, not in this folder. It is only sent to a printer whose Bambu Lab certificate has been verified.

## How it works

The printer regularly announces its layer, percentage and time left. The same markers exist in the sliced G-code, so the program knows which line is being printed and replays the movements between two markers. The scene is drawn with WebGL 2.

| File | Role |
|---|---|
| `suivi.py` | Finds the printer, talks to it and serves the page |
| `page.html` | The interface and the 3D view |
| `langues.json` | Translations |
| `install.sh`, `install.bat` | Installers |
| `Dockerfile`, `compose.yaml` | Docker version |
| `icon.png`, `icon.ico` | The desktop icon |
| `printer.cer` | Bambu Lab's public certificates, taken from Bambu Studio |
| `test_suivi.py` | Tests with a simulated printer: `python3 test_suivi.py` |

To add a language, add its texts to `langues.json` and its code to `langue_systeme()` in `suivi.py`.

---

Independent project, not affiliated with or endorsed by Bambu Lab.
