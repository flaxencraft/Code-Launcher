# Flaxen Launcher

[Bahasa Indonesia](README_ID.md)

A Windows desktop app for finding project folders, opening them in Visual Studio Code, and running commands in a built-in terminal.

The interface is available in **English** (default) and **Indonesian**.

## Language

Open **Settings > General > Language** and choose **English** or **Bahasa Indonesia**. The change applies immediately and is remembered after a restart. Yes/No buttons and file pickers follow the Windows display language.

## Features

- English and Indonesian interface
- First-run setup guide
- Folder scanning with adjustable depth, search, Favorites, and Recent Projects
- Project details: file count, folder count, access status, and last modified time
- Open a project in Visual Studio Code
- Create project folders, and delete them **permanently**
- Built-in CMD/PowerShell terminal
- Node.js detection and configuration (automatic, a chosen `node.exe`, or a portable folder)

## Requirements

- Windows 10 (1809 or later) or Windows 11
- Python 3.10 or later (to run from source)
- Visual Studio Code, installed with the **Add to PATH** option
- Node.js, only for `node`/`npm` commands ([download](https://nodejs.org/en/download))

## Installation

```
git clone [<repository-URL>](https://github.com/flaxencraft/Flaxen-Launcher.git)
cd Flaxen-Launcher-main
py -m pip install -r requirements.txt
```

## Running from source

```
py main.pyw
```

You can also double-click `main.pyw`.

## Usage

1. On first launch, follow the setup guide or skip it (**Skip guide**). You can run it again from **Settings > General**.
2. Click **Add Scan Location** and choose a parent folder. Each subfolder is treated as a project.
3. Click a project to see its details. Double-click it, or use **Open in VS Code**, to open it.
4. Use **☆ Favorite** to mark a favorite. **Remove from list** removes a project from the list without deleting its folder.
5. **Terminal** (top right) opens a shell in the selected project folder.
6. Change the scan depth in **Settings > Project**, then click **Rescan**.

You can also open a single folder with **Select Project Folder**, or make a new one with **Create Project Folder**.

> **Warning:** **Delete Project Folder** permanently deletes the folder and everything in it. It does not go to the Recycle Bin. Check the path carefully before confirming.

File and folder counts and the last modified time cover only the top level of a project. The list shows up to 60 items; use search to find the rest.

## Node.js settings

Open **Settings > Node.js**:

| Option | Description |
|---|---|
| Automatic | Searches PATH, then standard Windows install locations |
| Choose node.exe | Uses a specific file |
| Portable folder | Uses a Node.js folder from the ZIP release |

Click **Check** to see the version, location, and npm status. If a manual choice is broken or missing, the app warns you and uses automatic detection for the time being. The npm cache and global package folders are optional.

## Data location

`%APPDATA%\ProjectLauncher\` holds `config.json`, `recent.json`, and `logs\app.log`. The folder keeps the name `ProjectLauncher` so that existing settings are still found. Data from older versions in `%USERPROFILE%\.project_launcher\` is read automatically and left unchanged.

To use a different folder, set the `PROJECT_LAUNCHER_HOME` environment variable (old data is then not read).

## Troubleshooting

| Problem | Solution |
|---|---|
| Node.js not found | Install Node.js and click **Check**, or choose its location |
| VS Code does not open | Reinstall with **Add to PATH**, then restart the app |
| VS Code uses a different Node.js | Close all VS Code windows, then reopen from the launcher |
| `npm` is blocked in PowerShell | Use `npm.cmd` or the CMD shell |
| Settings file is damaged | A copy is saved as `config.bak`; the app uses default settings |
| Other errors | Click **Technical details** or check `logs\app.log` |

## Building an executable

```
py -m pip install -r requirements.txt pyinstaller
py -m PyInstaller FlaxenLauncher.spec
```

Output: `dist\FlaxenLauncher.exe`

The GitHub Actions workflow builds the same file. Run it manually from the **Actions** tab to get it as an artifact, or push a `v*` tag (for example `v1.0.0`) to also attach it to a GitHub Release.

## Project structure

```
main.pyw                entry point
launcher/app.py         application flow
launcher/ui.py          base interface
launcher/sidebar.py     project list
launcher/settings.py    Settings window
launcher/onboarding.py  setup guide
launcher/dialogs.py     error dialog and Node.js panel
launcher/config.py      data location, defaults, and validation
launcher/i18n.py        English and Indonesian text
launcher/node.py        Node.js detection
tests/                  unit tests (no GUI)
```

## Contributing

Open an issue or pull request. Before submitting, run:

```
py -m unittest discover -s tests -v
```

Do not commit personal paths, logs, or configuration files.

## Credits

- **Flaxen Zikari**: Project Creator and Developer
- **ChatGPT (GPT-6)**: AI Assistant, design and development assistance
- **Claude (Sonnet 5.6)**: AI Assistant, coding and development assistance

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 Flaxen Zikari.
