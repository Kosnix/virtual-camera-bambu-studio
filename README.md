# Virtual Camera Bambu Studio

[![tests](https://github.com/Kosnix/virtual-camera-bambu-studio/actions/workflows/test.yml/badge.svg)](https://github.com/Kosnix/virtual-camera-bambu-studio/actions/workflows/test.yml)

**English** · [Français](README.fr.md)

Watch your Bambu Lab print grow in 3D, live, in your browser. The page replays the G-code you sliced in Bambu Studio in step with the real printer: the part, the head, the filament and the plate move as the print advances.

![The virtual camera with a three-colour print on a Bambu Lab A1](docs/printer.jpg)

No account, no cloud, nothing to install besides Python: your computer talks directly to the printer on your local network.

## What it does

- **Virtual camera.** Turn around the part while it prints, in the filament colours you chose. The last few seconds of plastic glow in the opposite colour, then fade.
- **Two sliders.** One goes layer by layer, the other through time. Both tell you when the print will reach that point.
- **Printer controls.** Pause, resume, stop and light. Pausing and stopping ask for confirmation.
- **Real camera** next to the virtual one, with a full-screen view (A1 and P1 series).
- **Supports** can be hidden or highlighted.
- **Line types** in colours close to those of Bambu Studio.
- **All your colours.** Multi-colour prints show one spool per filament.
- **At a glance:** progress, time left, end time, temperatures, current action.
- **Notifications** when a print finishes, stops, pauses or reports an error.
- **Print history** with duration, filament and result.
- **Keeps the computer awake** during a print, and only then.

| Line types | Highlighted supports |
|---|---|
| ![Line types view](docs/line-types.jpg) | ![Supports highlighted in pink](docs/supports.jpg) |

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

It installs the program, adds a shortcut (on the desktop, or in the applications menu on Linux) and starts it. Run the same line again to update: your history and settings are kept.

On first start, type your printer's **access code**. It is in the network settings on the printer's screen. The printer is then found automatically and the page opens at `http://localhost:8799`.

Keep your **sliced project open in Bambu Studio** on the same computer: that is where the 3D model comes from.

**Without installing:** download the project and run `python3 suivi.py` (`py suivi.py` on Windows). Add `--demo` to replay your latest slice without a printer.

## Which printers?

| Printer | 3D view and information | Real camera | Drawn printer |
|---|---|---|---|
| A1 | ✅ tested on a real one | ✅ | ✅ |
| A1 mini | should work, plate checked in simulation | should work | – |
| P1P, P1S | should work | should work | – |
| X1, P2S, H2 and others | should work, H2D plate checked in simulation | not on models that use another video system | – |

Recent firmware may refuse pause, stop and light commands coming from other programs. The page tells you if the printer does not react.

Only the A1 has been tried for real. If you own another model, please [open an issue](https://github.com/Kosnix/virtual-camera-bambu-studio/issues) and say how it went.

The program is developed on macOS. On Windows and Linux, automated tests cover the connection, the camera and the controls against a simulated printer.

## If something goes wrong

The options below go after the program, for example `python3 suivi.py --config` in its folder.

- **Printer not found:** start with `--ip 192.168.1.50`, using the address shown on the printer.
- **Wrong printer or wrong code:** start with `--config`.
- **The printer does not answer:** close extra Bambu Studio windows. It only accepts a few connections at once.
- **No matching G-code:** open the project in Bambu Studio and slice it again.
- **The head is ahead or late:** adjust "Head offset". The printer does not send its head position, so it is estimated from the G-code.

| Setting (environment variable) | Use |
|---|---|
| `BAMBU_LANG` | Force a language: `en`, `fr`, `es`, `it`, `ru`, `zh` |
| `BAMBU_GCODE` | The `bamboo_model` folder, if Bambu Studio keeps its slices elsewhere (Flatpak) |
| `BAMBU_STUDIO` | The `resources` folder of Bambu Studio, used for the plate shapes |
| `PORT` | Another port than 8799 |

## Privacy and safety

- Everything stays on your local network. Once installed, the program contacts nothing but your printer.
- The page is only reachable from your own computer, and other websites cannot send commands through it.
- The access code is stored in `~/.config/suivi-bambu.json`, not in this folder. It is only sent to a printer whose Bambu Lab certificate has been verified.

## How it works

The printer regularly announces its layer, percentage and time left. The same markers exist in the sliced G-code, so the program knows which line is being printed and replays the movements between two markers. The scene is drawn with WebGL 2.

| File | Role |
|---|---|
| `suivi.py` | Finds the printer, talks to it and serves the page |
| `page.html` | The interface and the 3D view |
| `langues.json` | Translations |
| `install.sh`, `install.bat` | Installers |
| `printer.cer` | Bambu Lab's public certificates, taken from Bambu Studio |
| `test_suivi.py` | Tests with a simulated printer: `python3 test_suivi.py` |

To add a language, add its texts to `langues.json` and its code to `langue_systeme()` in `suivi.py`.

---

Independent project, not affiliated with or endorsed by Bambu Lab.
