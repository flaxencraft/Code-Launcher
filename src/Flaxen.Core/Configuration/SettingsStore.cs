using System.Text.Json;
using System.Text.Json.Serialization;
using Flaxen.Core.Models;
using Flaxen.Core.Services;
using Flaxen.Core.Utilities;

namespace Flaxen.Core.Configuration;

public sealed class SettingsStore(AppPaths paths, IAppLog log)
{
    private static readonly JsonSerializerOptions Json = new()
    {
        WriteIndented = true,
        Converters = { new JsonStringEnumConverter() }
    };

    public string FilePath => Path.Combine(paths.ConfigDirectory, "settings.json");

    /// <summary>Never throws. A damaged file is kept as settings.json.bad and defaults are used.</summary>
    public AppSettings Load()
    {
        if (!File.Exists(FilePath)) return new();
        try
        {
            var settings = JsonSerializer.Deserialize<AppSettings>(File.ReadAllText(FilePath), Json) ?? new();
            if (settings.Theme is not ("System" or "Light" or "Dark")) settings.Theme = "System";
            if (!Enum.IsDefined(settings.LastPage)) settings.LastPage = PageKey.Home;
            if (!Enum.IsDefined(settings.ProjectView)) settings.ProjectView = ProjectViewMode.Cards;
            settings.ProjectLocations = Clean(settings.ProjectLocations);
            settings.AddedProjects = Clean(settings.AddedProjects);
            settings.HiddenProjects = Clean(settings.HiddenProjects);
            settings.VsCodePath ??= "";
            settings.TerminalShell ??= "";
            // An oversized number such as 1e999 reads as infinity, which cannot be written back.
            var defaults = new AppSettings();
            if (!double.IsFinite(settings.WindowWidth)) settings.WindowWidth = defaults.WindowWidth;
            if (!double.IsFinite(settings.WindowHeight)) settings.WindowHeight = defaults.WindowHeight;
            return settings;
        }
        catch (Exception e) when (e is JsonException or IOException or UnauthorizedAccessException)
        {
            log.Error("Could not load settings; using defaults.", e);
            try { File.Copy(FilePath, FilePath + ".bad", overwrite: true); }
            catch (Exception copy) when (copy is IOException or UnauthorizedAccessException) { log.Error("Backup failed.", copy); }
            return new();
        }
    }

    // A hand-edited file can hold null, empty or relative entries.
    private static List<string> Clean(List<string>? entries) =>
        [.. (entries ?? []).Where(e => e is not null && Path.IsPathFullyQualified(e))];

    public bool TrySave(AppSettings settings)
    {
        try
        {
            AtomicFile.Write(FilePath, JsonSerializer.Serialize(settings, Json));
            return true;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            log.Error("Could not save settings.", e);
            return false;
        }
    }
}
