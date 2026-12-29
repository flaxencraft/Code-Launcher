using Flaxen.Core.Configuration;
using Flaxen.Core.Localization;
using Flaxen.Core.Models;
using Flaxen.Core.Utilities;

namespace Flaxen.Core.Services;

public static class ProjectScanner
{
    // Hidden and system folders (.git, $RECYCLE.BIN) are not projects.
    private static readonly EnumerationOptions Children = new()
    {
        IgnoreInaccessible = false, // so that an unreadable location is reported, not shown as empty
        AttributesToSkip = FileAttributes.Hidden | FileAttributes.System
    };

    /// <summary>Lists the immediate child folders of each location plus the added folders, without duplicates.</summary>
    public static ScanResult Scan(IReadOnlyList<string> locations, IReadOnlyList<string> added,
        IReadOnlyList<string> hidden, OsKind os, CancellationToken cancel = default)
    {
        var comparer = PathRules.Comparer(os);
        var skip = new HashSet<string>(hidden.Select(PathRules.Normalize).OfType<string>(), comparer);
        var found = new Dictionary<string, ProjectInfo>(comparer);
        var errors = new List<string>();

        void Add(string? path)
        {
            if (path is null || skip.Contains(path) || found.ContainsKey(path)) return;
            var name = Path.GetFileName(path);
            found[path] = new(name.Length > 0 ? name : path, path, !Directory.Exists(path));
        }

        foreach (var location in locations.Select(PathRules.Normalize).OfType<string>().Distinct(comparer))
        {
            cancel.ThrowIfCancellationRequested();
            if (!Directory.Exists(location)) { errors.Add(string.Format(Strings.LocationMissing, location)); continue; }
            try
            {
                foreach (var child in Directory.EnumerateDirectories(location, "*", Children)) Add(PathRules.Normalize(child));
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException or System.Security.SecurityException)
            {
                errors.Add(string.Format(Strings.LocationUnreadable, location));
            }
        }

        foreach (var path in added) Add(PathRules.Normalize(path));

        return new([.. found.Values.OrderBy(p => p.Name, StringComparer.CurrentCultureIgnoreCase).ThenBy(p => p.Path, comparer)], errors);
    }
}
