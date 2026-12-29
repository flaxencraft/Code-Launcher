using Flaxen.Core.Configuration;

namespace Flaxen.Core.Services;

/// <summary>Finds the VS Code program to start. File and environment access are injected for testing.</summary>
public sealed class VsCodeLocator(OsKind os, Func<string, string?> env, string home, Func<string, bool> fileExists)
{
    /// <summary>A configured path wins and is never silently replaced by a detected one.</summary>
    public string? Resolve(string? configured) =>
        string.IsNullOrWhiteSpace(configured) ? Detect() : Usable(configured);

    public string? Detect() => Candidates().Select(Usable).FirstOrDefault(p => p is not null);

    /// <summary>Turns a candidate or chosen file into something safe to start, or null.</summary>
    public string? Usable(string path)
    {
        if (!Path.IsPathFullyQualified(path)) return null;
        // On macOS a file picker returns the application bundle.
        if (os == OsKind.MacOS && path.TrimEnd('/').EndsWith(".app", StringComparison.OrdinalIgnoreCase))
            path = Path.Combine(path, "Contents", "Resources", "app", "bin", "code");

        // .cmd and .bat files run through cmd.exe, which would interpret characters such as & in a
        // project path. Start the program that the launcher script belongs to instead.
        var extension = Path.GetExtension(path);
        if (os == OsKind.Windows && (extension.Equals(".cmd", StringComparison.OrdinalIgnoreCase) || extension.Equals(".bat", StringComparison.OrdinalIgnoreCase)))
        {
            if (Path.GetDirectoryName(Path.GetDirectoryName(path)) is not { } install) return null;
            var program = Path.GetFileNameWithoutExtension(path).Contains("insiders", StringComparison.OrdinalIgnoreCase)
                ? "Code - Insiders.exe" : "Code.exe";
            path = Path.Combine(install, program);
        }
        return fileExists(path) ? path : null;
    }

    private IEnumerable<string> Candidates()
    {
        string? Variable(string name) => env(name) is { Length: > 0 } value ? value : null;
        // Relative PATH entries are ignored so the current directory cannot supply a fake "code".
        var onPath = (Variable("PATH") ?? "").Split(os == OsKind.Windows ? ';' : ':', StringSplitOptions.RemoveEmptyEntries)
            .Where(Path.IsPathFullyQualified).ToArray();
        IEnumerable<string> FromPath(params string[] names) => onPath.SelectMany(d => names.Select(n => Path.Combine(d, n)));

        switch (os)
        {
            case OsKind.Windows:
                var local = Variable("LOCALAPPDATA") ?? Path.Combine(home, "AppData", "Local");
                string?[] roots = [Path.Combine(local, "Programs"), Variable("ProgramFiles"), Variable("ProgramFiles(x86)")];
                foreach (var root in roots.OfType<string>()) yield return Path.Combine(root, "Microsoft VS Code", "Code.exe");
                foreach (var p in FromPath("code.cmd", "Code.exe")) yield return p;
                foreach (var root in roots.OfType<string>()) yield return Path.Combine(root, "Microsoft VS Code Insiders", "Code - Insiders.exe");
                foreach (var p in FromPath("code-insiders.cmd")) yield return p;
                break;
            case OsKind.MacOS:
                foreach (var app in new[] { "Visual Studio Code.app", "Visual Studio Code - Insiders.app" })
                {
                    yield return Path.Combine("/Applications", app);
                    yield return Path.Combine(home, "Applications", app);
                }
                foreach (var p in FromPath("code", "code-insiders")) yield return p;
                yield return "/usr/local/bin/code";
                yield return "/opt/homebrew/bin/code";
                break;
            default:
                foreach (var p in FromPath("code", "code-insiders")) yield return p;
                yield return "/usr/bin/code";
                yield return "/usr/share/code/bin/code";
                yield return "/snap/bin/code";
                yield return "/var/lib/flatpak/exports/bin/com.visualstudio.code";
                yield return Path.Combine(home, ".local", "share", "flatpak", "exports", "bin", "com.visualstudio.code");
                break;
        }
    }
}
