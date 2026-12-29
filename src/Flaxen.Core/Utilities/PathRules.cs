using Flaxen.Core.Configuration;

namespace Flaxen.Core.Utilities;

public static class PathRules
{
    /// <summary>Windows and macOS file systems are case-insensitive by default.</summary>
    public static StringComparer Comparer(OsKind os) =>
        os == OsKind.Linux ? StringComparer.Ordinal : StringComparer.OrdinalIgnoreCase;

    /// <summary>Full path without a trailing separator, or null when the text is not an absolute path.</summary>
    public static string? Normalize(string? path)
    {
        if (string.IsNullOrWhiteSpace(path) || !Path.IsPathFullyQualified(path)) return null;
        try { return Path.TrimEndingDirectorySeparator(Path.GetFullPath(path)); }
        catch (Exception e) when (e is ArgumentException or PathTooLongException or NotSupportedException) { return null; }
    }

    /// <summary>True when <paramref name="path"/> lies somewhere below <paramref name="parent"/>.</summary>
    public static bool IsInside(string path, string parent, OsKind os)
    {
        var prefix = Path.EndsInDirectorySeparator(parent) ? parent : parent + Path.DirectorySeparatorChar;
        return path.Length > prefix.Length &&
               path.StartsWith(prefix, os == OsKind.Linux ? StringComparison.Ordinal : StringComparison.OrdinalIgnoreCase);
    }
}
