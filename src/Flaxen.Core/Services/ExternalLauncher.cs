using System.ComponentModel;
using System.Diagnostics;
using Flaxen.Core.Configuration;
using Flaxen.Core.Localization;
using Flaxen.Core.Models;

namespace Flaxen.Core.Services;

public interface IProcessRunner { void Start(ProcessStartInfo info); }

public sealed class ProcessRunner : IProcessRunner
{
    public void Start(ProcessStartInfo info) => Process.Start(info)?.Dispose();
}

/// <summary>Opens folders in VS Code and the file manager. Messages are empty on success.</summary>
public sealed class ExternalLauncher(VsCodeLocator locator, IProcessRunner runner, AppSettings settings, IAppLog log, OsKind os)
{
    public static ProcessStartInfo CodeStartInfo(string program, string folder)
    {
        var info = new ProcessStartInfo(program) { UseShellExecute = false };
        info.ArgumentList.Add(folder); // passed as one argument, spaces and symbols included
        // Set inside VS Code's own terminal; it would make Code.exe behave as plain Node.js.
        info.Environment.Remove("ELECTRON_RUN_AS_NODE");
        return info;
    }

    public static ProcessStartInfo FolderStartInfo(OsKind os, string folder)
    {
        // The trailing separator stops Windows from picking a program that shares the folder's name.
        if (os == OsKind.Windows)
            return new(Path.EndsInDirectorySeparator(folder) ? folder : folder + Path.DirectorySeparatorChar) { UseShellExecute = true };
        var info = new ProcessStartInfo(os == OsKind.MacOS ? "/usr/bin/open" : "xdg-open") { UseShellExecute = false };
        info.ArgumentList.Add(folder);
        return info;
    }

    public static ProcessStartInfo RevealStartInfo(OsKind os, string folder)
    {
        switch (os)
        {
            case OsKind.Windows:
                // Explorer needs exactly this quoting. Windows paths cannot contain a quote.
                return new("explorer.exe") { Arguments = $"/select,\"{folder}\"", UseShellExecute = false };
            case OsKind.MacOS:
                var info = new ProcessStartInfo("/usr/bin/open") { UseShellExecute = false };
                info.ArgumentList.Add("-R");
                info.ArgumentList.Add(folder);
                return info;
            default: // Linux has no standard way to select an item, so show the parent folder.
                return FolderStartInfo(os, Path.GetDirectoryName(folder) ?? folder);
        }
    }

    public Task<string> OpenInCodeAsync(string folder) => RunAsync(folder, () =>
        locator.Resolve(settings.VsCodePath) is { } program ? CodeStartInfo(program, folder) : null,
        string.IsNullOrWhiteSpace(settings.VsCodePath) ? Strings.CodeNotFound : Strings.CodeConfiguredMissing);

    public Task<string> OpenFolderAsync(string folder) => RunAsync(folder, () => FolderStartInfo(os, folder), "");

    public Task<string> RevealAsync(string folder) => RunAsync(folder, () => RevealStartInfo(os, folder), "");

    // Detection and process start both touch the disk, so they run off the UI thread.
    private Task<string> RunAsync(string folder, Func<ProcessStartInfo?> prepare, string unavailable) => Task.Run(() =>
    {
        if (!Directory.Exists(folder)) return Strings.FolderNotFound;
        try
        {
            if (prepare() is not { } info) return unavailable;
            runner.Start(info);
            return "";
        }
        catch (Exception e) when (e is Win32Exception or InvalidOperationException or IOException or UnauthorizedAccessException or PlatformNotSupportedException)
        {
            log.Error($"Could not open {folder}.", e);
            return string.Format(Strings.LaunchFailed, e.Message);
        }
    });
}
