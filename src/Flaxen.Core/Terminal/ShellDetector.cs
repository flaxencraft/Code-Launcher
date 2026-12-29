using Flaxen.Core.Configuration;

namespace Flaxen.Core.Terminal;

public sealed record ShellInfo(string Name, string Path, IReadOnlyList<string> Arguments)
{
    public override string ToString() => Name;
}

/// <summary>Lists installed shells, the default first. File and environment access are injected for testing.</summary>
public sealed class ShellDetector(OsKind os, Func<string, string?> env, Func<string, bool> fileExists)
{
    public IReadOnlyList<ShellInfo> Detect()
    {
        // macOS terminals start login shells, which is where Homebrew and similar tools extend PATH.
        IReadOnlyList<string> arguments = os == OsKind.MacOS ? ["-l"] : [];
        var comparer = os == OsKind.Windows ? StringComparer.OrdinalIgnoreCase : StringComparer.Ordinal;
        var names = new HashSet<string>(comparer);
        var found = new List<ShellInfo>();
        foreach (var path in Candidates())
        {
            if (!Path.IsPathFullyQualified(path) || !fileExists(path)) continue;
            var name = Path.GetFileNameWithoutExtension(path);
            // One entry per shell: /bin/bash and /usr/bin/bash are the same program.
            if (names.Add(name)) found.Add(new(Friendly(name), path, arguments));
        }
        return found;
    }

    private static string Friendly(string name) => name.ToLowerInvariant() switch
    {
        "pwsh" => "PowerShell",
        "powershell" => "Windows PowerShell",
        "cmd" => "Command Prompt",
        _ => name
    };

    private IEnumerable<string> Candidates()
    {
        string? Variable(string key) => env(key) is { Length: > 0 } value ? value : null;
        // Relative PATH entries are ignored so the current directory cannot supply a fake shell.
        var onPath = (Variable("PATH") ?? "").Split(os == OsKind.Windows ? ';' : ':', StringSplitOptions.RemoveEmptyEntries)
            .Where(Path.IsPathFullyQualified).ToArray();

        if (os == OsKind.Windows)
        {
            foreach (var directory in onPath) yield return Path.Combine(directory, "pwsh.exe");
            if (Variable("ProgramFiles") is { } programs) yield return Path.Combine(programs, "PowerShell", "7", "pwsh.exe");
            var system = Variable("SystemRoot") is { } root ? Path.Combine(root, "System32") : null;
            if (system is not null) yield return Path.Combine(system, "WindowsPowerShell", "v1.0", "powershell.exe");
            if (Variable("ComSpec") is { } comspec) yield return comspec;
            if (system is not null) yield return Path.Combine(system, "cmd.exe");
            yield break;
        }

        if (Variable("SHELL") is { } preferred) yield return preferred;
        string[] usual = os == OsKind.MacOS ? ["zsh", "bash", "fish", "sh"] : ["bash", "zsh", "fish", "sh"];
        foreach (var name in usual)
        {
            foreach (var directory in new[] { "/bin", "/usr/bin", "/usr/local/bin", "/opt/homebrew/bin" })
                yield return Path.Combine(directory, name);
            foreach (var directory in onPath) yield return Path.Combine(directory, name);
        }
    }
}
