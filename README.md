# Flaxen Launcher (.NET)

> **Status: Phase 4 (integrated terminal) awaiting build and review.** Earlier phases are complete.

## Prerequisites
- .NET 10 SDK (10.0.100 or later)
- Internet access to nuget.org for the first restore
- Linux: a desktop session with X11 or XWayland, plus libx11, libice, libsm, fontconfig and at least one font

## Build, test, run (from the folder with FlaxenLauncher.sln)
    dotnet restore
    dotnet build -c Release
    dotnet run --project tests/Flaxen.Core.Tests -c Release
    dotnet run --project src/Flaxen.App -c Release

## Structure
    src/Flaxen.Core        No UI or NuGet dependencies, so it is testable on its own
      Models/              Settings data and page keys
      Configuration/       Per-OS directories, settings load and save
      Services/            File logging
      ViewModels/          Shell, navigation, pages
      Localization/        All UI text
      Utilities/           Atomic file writing
    src/Flaxen.App         Avalonia desktop application
      Program.cs           Entry point, fatal exception handling
      App.axaml(.cs)       Lifecycle, dependency injection, theme, UI exceptions
      Views/               Main window, Home, Settings
      Styles/Palette.axaml   All colors, Light and Dark
      Styles/Controls.axaml  Buttons, inputs, selectors, checkboxes, navigation
      Styles/Theme.axaml     Typography, pages, cards, dividers, sidebar
      Assets/app.ico       Original Flaxen Launcher icon
    tests/Flaxen.Core.Tests   Console test runner

## Dependencies (Flaxen.App only)
| Package | Version | Why |
|---|---|---|
| Avalonia | 12.2.1 | Cross-platform UI |
| Avalonia.Desktop | 12.2.1 | Windows, Linux and macOS backends |
| Avalonia.Themes.Fluent | 12.2.1 | Base control theme with light and dark |
| Microsoft.Extensions.DependencyInjection | 10.0.15 | Service wiring |

.NET 10 is the current LTS release. The MVVM base classes are a few lines of local code, which keeps Core free of packages. The tests use no framework for the same reason; moving them to xUnit is a sensible later step.

## Application icon
`Assets/app.ico` is an unmodified copy of `assets/app.ico` from the Python [Flaxen Launcher](https://github.com/flaxencraft/Flaxen-Launcher) (256x256, SHA-256 `be0cdbb8cc0a3cdb06f8aa16e9ad3269377bb9cb324112904e06c7d411a69943`).

| Where | Windows | Linux | macOS |
|---|---|---|---|
| Sidebar image | Yes | Yes | Yes |
| Window icon (title bar, taskbar) | Yes | Yes, if the window manager shows it | No, macOS has no window icon |
| Executable file icon | Yes | Not applicable | Not applicable |
| Application launcher or Dock | From the executable | Needs a .desktop file | Needs an .app bundle with .icns |

The .desktop file and .app bundle belong to packaging and are not part of Phase 1.

## UI conventions
| Need | Use |
|---|---|
| Primary / secondary button | `Button Classes="accent"` / plain `Button` |
| Page, page header | `StackPanel Classes="page"`, `StackPanel Classes="header"` |
| Titles and text | `TextBlock Classes="title"`, `"section"`, `"secondary"` |
| Card, divider | `Border Classes="card"`, `Border Classes="divider"` |
| Color | `{DynamicResource ...Brush}` from Palette.axaml, never a literal |

Spacing steps are 4, 8, 12, 16, 24 and 32. System follows the OS light or dark setting; accent colors are the app's own.

## Projects
- **Locations** are folders that contain projects. Their immediate child folders are listed; nothing deeper. Hidden and system folders are skipped, so add those with "Add existing project".
- **Remove from launcher** never touches files. "Restore removed projects" is under Locations.
- **Delete folder permanently** asks first and bypasses the Recycle Bin or Trash. Drive roots, the home folder, standard user folders and folders containing a location are refused. Links are removed, not followed.
- **VS Code** is detected automatically or chosen in Settings. On Windows the launcher starts `Code.exe`, never `code.cmd`, so symbols such as `&` in a path are safe.

## Terminal
- Each session is its own shell in a pseudo-terminal (ConPTY on Windows, a POSIX PTY elsewhere), so prompts, editors and Ctrl+C behave as in a normal terminal. Start one from the Terminal page, or "Open in terminal" in a project's menu.
- Shells are detected: PowerShell, Windows PowerShell and Command Prompt on Windows; `$SHELL` first, then bash, zsh, fish and sh elsewhere. macOS shells start as login shells.
- Ctrl+C interrupts, or copies when text is selected. "End process" ends the shell and what it started; "Close session" also discards the output. Both ask first.
- Sessions end when the launcher exits. They are not restored on the next start.

### Projects and structure
- `Flaxen.Core/Terminal`: shell detection, sessions and their manager. No UI or PTY dependency.
- `Flaxen.Pty`: the only code that starts processes in a pseudo-terminal.
- `Views/TerminalPage`: one terminal control per session. It never owns a process.

### Libraries (all three MIT)
| Library | Role |
|---|---|
| Porta.Pty 2.2.7 | Cross-platform PTY, derived from Microsoft's vs-pty.net |
| Iciclecreek.Avalonia.Terminal 4.3.0 | Avalonia 12 terminal control |
| XTerm.NET (with the control) | Escape-sequence emulation |

Trade-offs: the three come from one maintainer and change often, so versions are pinned. They add native components (a PTY shim, the Windows console host) and packages such as SkiaSharp.HarfBuzz, whose licenses and those of other indirect packages were not reviewed. Terminal.Avalonia was passed over as much younger, and RoyalTerminal as a far larger stack. Redirected standard input and output was rejected because programs would not see a terminal.

## User files
| OS | Settings | Logs |
|---|---|---|
| Windows | %APPDATA%\FlaxenLauncher.NET | %LOCALAPPDATA%\FlaxenLauncher.NET\logs |
| macOS | ~/Library/Application Support/FlaxenLauncher.NET | ~/Library/Logs/FlaxenLauncher.NET |
| Linux | $XDG_CONFIG_HOME or ~/.config/flaxen-launcher-dotnet | $XDG_STATE_HOME or ~/.local/state/flaxen-launcher-dotnet/logs |

The names are deliberately distinct so this version does not touch the Python app's files.
A data directory is also resolved (`AppPaths.DataDirectory`) but nothing is stored there yet.

## Cross-platform rules for later phases
Phase 1 starts no external processes and has no OS-specific integrations. When one is needed, define an interface in Core/Services, implement it per OS, and register it in App.axaml.cs. Build paths with Path.Combine.

## Verification
Environment: Ubuntu 24.04, .NET SDK 10.0.116, 29 December 2026.

| Check | Result |
|---|---|
| Core and tests, Release build with -warnaserror | Passed, 0 warnings, 0 errors |
| Core tests | 38/38 passed |
| Real shell tests (`Flaxen.Pty.Tests`) on Linux, against Porta.Pty built **from source** (main branch) | 7/7 passed |
| Service registration and TerminalPage code with a real shell, stand-ins for the UI controls | Passed |
| XAML bindings against view models | 115 checked, 0 unresolved |
| Theme keys, strings, contrast | No problems (one expected note for the app's own cursor color) |
| Restore of the pinned packages, app build and launch | **Not run**: api.nuget.org unreachable |
| Terminal rendering and typing on screen | **Not seen** |
| Windows and macOS | **Not tested** |

## Test on Windows
1. `dotnet build -c Release --no-incremental`
2. `dotnet run --project tests/Flaxen.Core.Tests -c Release`
3. `dotnet run --project tests/Flaxen.Pty.Tests -c Release` (starts real cmd.exe sessions)
4. `dotnet run --project src/Flaxen.App -c Release`, then try: typing, arrows, Tab, Ctrl+C, resizing, scrollback, two sessions, switching pages, Light and Dark, and exit while a command runs (check Task Manager).

## Known limitations
- A shell that exits by itself (`exit`) may leave background jobs running, as other terminals do. `nohup` jobs survive termination on Linux and macOS.
- Linux x64 and arm64 are the library's supported builds; musl distributions such as Alpine are not expected to work.
- Exiting the launcher does not ask about running sessions.
- An exited session keeps its terminal open until you close it, so the output stays readable.
- At the minimum window size the terminal is very small.
- Terminal font, size, scrollback (5000 lines) and shell arguments are not configurable.
- A second launcher window can overwrite the first one's settings.
- No installer, app bundle, .desktop file, log rotation or LICENSE file.
