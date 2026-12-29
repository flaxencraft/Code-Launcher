using Flaxen.Core.Configuration;
using Flaxen.Core.Localization;
using Flaxen.Core.Models;
using Flaxen.Core.Utilities;

namespace Flaxen.Core.Services;

public sealed record OperationResult(bool Ok, string Message);

/// <summary>Changes to the project list. Every successful change is saved at once.</summary>
public sealed class ProjectLibrary(AppSettings settings, SettingsStore store, IAppLog log, OsKind os, string home)
{
    private readonly StringComparer _paths = PathRules.Comparer(os);

    public OsKind Os => os;
    public IReadOnlyList<string> Locations => settings.ProjectLocations;
    public int HiddenCount => settings.HiddenProjects.Count;
    public ProjectViewMode ViewMode => settings.ProjectView;

    public bool SetViewMode(ProjectViewMode mode)
    {
        settings.ProjectView = mode;
        return store.TrySave(settings);
    }

    /// <summary>Scans on a worker thread from a copy of the lists, so the UI stays responsive.</summary>
    public Task<ScanResult> ScanAsync(CancellationToken cancel = default)
    {
        string[] locations = [.. settings.ProjectLocations], added = [.. settings.AddedProjects], hidden = [.. settings.HiddenProjects];
        return Task.Run(() => ProjectScanner.Scan(locations, added, hidden, os, cancel), cancel);
    }

    public OperationResult AddLocation(string path)
    {
        if (Existing(path) is not { } location) return new(false, Strings.InvalidFolder);
        if (settings.ProjectLocations.Contains(location, _paths)) return new(false, Strings.LocationDuplicate);
        settings.ProjectLocations.Add(location);
        return Save(Strings.LocationAdded);
    }

    public OperationResult RemoveLocation(string path)
    {
        settings.ProjectLocations.RemoveAll(l => _paths.Equals(l, path));
        return Save(Strings.LocationRemoved);
    }

    public OperationResult AddProject(string path)
    {
        if (Existing(path) is not { } project) return new(false, Strings.InvalidFolder);
        var wasHidden = settings.HiddenProjects.RemoveAll(h => _paths.Equals(h, project)) > 0;
        var listed = settings.AddedProjects.Contains(project, _paths);
        var scanned = IsScanned(project);
        if (listed || (scanned && !wasHidden)) return new(false, Strings.ProjectDuplicate);
        if (!scanned) settings.AddedProjects.Add(project);
        return Save(Strings.ProjectAdded);
    }

    /// <summary>Forgets a project. Never touches the folder.</summary>
    public OperationResult RemoveProject(string path)
    {
        settings.AddedProjects.RemoveAll(a => _paths.Equals(a, path));
        if (IsChildOfLocation(path) && !settings.HiddenProjects.Contains(path, _paths)) settings.HiddenProjects.Add(path);
        return Save(Strings.ProjectRemoved);
    }

    public OperationResult RestoreHidden()
    {
        settings.HiddenProjects.Clear();
        return Save(Strings.HiddenRestored);
    }

    public OperationResult CreateProject(string name, string parent)
    {
        if (ProjectNameError(name, os) is { } problem) return new(false, problem);
        if (Existing(parent) is not { } folder) return new(false, Strings.ParentInvalid);
        var target = Path.Combine(folder, name);
        if (Directory.Exists(target) || File.Exists(target)) return new(false, Strings.TargetExists);
        try { Directory.CreateDirectory(target); }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or ArgumentException or NotSupportedException)
        {
            log.Error($"Could not create {target}.", e);
            return new(false, string.Format(Strings.CreateFailed, e.Message));
        }
        settings.HiddenProjects.RemoveAll(h => _paths.Equals(h, target));
        if (!IsScanned(target)) settings.AddedProjects.Add(target);
        return Save(Strings.ProjectCreated);
    }

    /// <summary>Why a folder must never be deleted from the launcher, or null if it may be.</summary>
    public string? DeleteBlocker(string path)
    {
        if (PathRules.Normalize(path) is not { } target) return Strings.InvalidFolder;
        bool IsOrContains(string other) => PathRules.Normalize(other) is { } o && (_paths.Equals(target, o) || PathRules.IsInside(o, target, os));
        if (Path.GetPathRoot(target) is { } root && _paths.Equals(target, Path.TrimEndingDirectorySeparator(root))) return Strings.DeleteProtected;
        if (IsOrContains(home) || IsUserFolder(target) || settings.ProjectLocations.Any(IsOrContains)) return Strings.DeleteProtected;
        return null;
    }

    /// <summary>Permanently deletes the folder. Links inside it are removed without following them.</summary>
    public async Task<OperationResult> DeleteProjectAsync(string path)
    {
        if (DeleteBlocker(path) is { } blocked) return new(false, blocked);
        var target = PathRules.Normalize(path)!;
        if (!Directory.Exists(target)) return new(false, Strings.FolderNotFound);
        try
        {
            await Task.Run(() => DeleteTree(target));
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            log.Error($"Could not delete {target}.", e);
            return new(false, string.Format(Strings.DeleteFailed, e.Message));
        }
        settings.AddedProjects.RemoveAll(a => _paths.Equals(a, target));
        settings.HiddenProjects.RemoveAll(h => _paths.Equals(h, target));
        log.Info($"Deleted project folder {target}.");
        return Save(Strings.ProjectDeleted);
    }

    private static void DeleteTree(string target)
    {
        var directory = new DirectoryInfo(target);
        // Git marks its object files read-only, which stops deletion on Windows.
        if (!directory.Attributes.HasFlag(FileAttributes.ReparsePoint))
        {
            var options = new EnumerationOptions { RecurseSubdirectories = true, AttributesToSkip = FileAttributes.ReparsePoint };
            foreach (var file in directory.EnumerateFiles("*", options))
                if (file.IsReadOnly) file.IsReadOnly = false;
        }
        directory.Delete(recursive: true);
    }

    public static string? ProjectNameError(string name, OsKind os)
    {
        if (string.IsNullOrWhiteSpace(name)) return Strings.NameRequired;
        if (name != name.Trim() || name is "." or ".." || name.Length > 255) return Strings.NameInvalid;
        if (name.Contains('/') || name.Contains('\\') || name.Any(char.IsControl)) return Strings.NameInvalid;
        if (os != OsKind.Windows) return null;
        if (name.IndexOfAny(['<', '>', ':', '"', '|', '?', '*']) >= 0 || name.EndsWith('.')) return Strings.NameInvalid;
        var stem = name.Split('.')[0].TrimEnd().ToUpperInvariant();
        var reserved = stem is "CON" or "PRN" or "AUX" or "NUL" ||
                       (stem.Length == 4 && (stem.StartsWith("COM") || stem.StartsWith("LPT")) && stem[3] is >= '1' and <= '9');
        return reserved ? Strings.NameReserved : null;
    }

    private static string? Existing(string path) =>
        PathRules.Normalize(path) is { } full && Directory.Exists(full) ? full : null;

    private bool IsChildOfLocation(string path) =>
        Path.GetDirectoryName(path) is { } parent &&
        settings.ProjectLocations.Any(l => _paths.Equals(Path.TrimEndingDirectorySeparator(l), Path.TrimEndingDirectorySeparator(parent)));

    // Scanning skips hidden folders, so those must be listed individually even inside a location.
    private bool IsScanned(string path) =>
        IsChildOfLocation(path) && (File.GetAttributes(path) & (FileAttributes.Hidden | FileAttributes.System)) == 0;

    private static readonly string[] UserFolders =
        ["Desktop", "Documents", "Downloads", "Pictures", "Music", "Videos", "Movies", "AppData", "Library", "OneDrive"];

    private bool IsUserFolder(string path) =>
        Path.GetDirectoryName(path) is { } parent && PathRules.Normalize(home) is { } root && _paths.Equals(parent, root) &&
        UserFolders.Contains(Path.GetFileName(path), _paths);

    private OperationResult Save(string success) =>
        store.TrySave(settings) ? new(true, success) : new(false, Strings.SaveFailed);
}
