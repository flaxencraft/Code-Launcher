namespace Flaxen.Core.Configuration;

public enum OsKind { Windows, MacOS, Linux }

/// <summary>Per-user directories. Names differ from a plain "FlaxenLauncher" to avoid touching the Python app's files.</summary>
public sealed record AppPaths(string ConfigDirectory, string DataDirectory, string LogDirectory)
{
    public static AppPaths ForCurrentUser() => Resolve(
        OperatingSystem.IsWindows() ? OsKind.Windows : OperatingSystem.IsMacOS() ? OsKind.MacOS : OsKind.Linux,
        Environment.GetEnvironmentVariable,
        Environment.GetFolderPath(Environment.SpecialFolder.UserProfile));

    public static AppPaths Resolve(OsKind os, Func<string, string?> env, string home)
    {
        // Relative or empty overrides are ignored, as the XDG specification requires.
        string Dir(string variable, params string[] fallback) =>
            env(variable) is { } value && Path.IsPathRooted(value) ? value : Path.Combine([home, .. fallback]);

        switch (os)
        {
            case OsKind.Windows:
                var roaming = Path.Combine(Dir("APPDATA", "AppData", "Roaming"), "FlaxenLauncher.NET");
                var local = Path.Combine(Dir("LOCALAPPDATA", "AppData", "Local"), "FlaxenLauncher.NET");
                return new(roaming, local, Path.Combine(local, "logs"));
            case OsKind.MacOS:
                var support = Path.Combine(home, "Library", "Application Support", "FlaxenLauncher.NET");
                return new(support, support, Path.Combine(home, "Library", "Logs", "FlaxenLauncher.NET"));
            default:
                const string name = "flaxen-launcher-dotnet";
                return new(
                    Path.Combine(Dir("XDG_CONFIG_HOME", ".config"), name),
                    Path.Combine(Dir("XDG_DATA_HOME", ".local", "share"), name),
                    Path.Combine(Dir("XDG_STATE_HOME", ".local", "state"), name, "logs"));
        }
    }
}
