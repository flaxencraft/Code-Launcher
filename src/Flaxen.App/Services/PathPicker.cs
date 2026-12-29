using Avalonia.Controls;
using Avalonia.Platform.Storage;
using Flaxen.Core.Services;

namespace Flaxen.App.Services;

/// <summary>The operating system's own folder and file dialogs.</summary>
public sealed class PathPicker(Func<TopLevel?> owner, IAppLog log) : IPathPicker
{
    public async Task<string?> PickFolderAsync(string title)
    {
        if (owner() is not { } top) return null;
        try
        {
            var picked = await top.StorageProvider.OpenFolderPickerAsync(new FolderPickerOpenOptions { Title = title, AllowMultiple = false });
            return picked.Count > 0 ? picked[0].TryGetLocalPath() : null;
        }
        catch (Exception e) { log.Error("The folder picker failed.", e); return null; }
    }

    public async Task<string?> PickFileAsync(string title)
    {
        if (owner() is not { } top) return null;
        try
        {
            var picked = await top.StorageProvider.OpenFilePickerAsync(new FilePickerOpenOptions { Title = title, AllowMultiple = false });
            return picked.Count > 0 ? picked[0].TryGetLocalPath() : null;
        }
        catch (Exception e) { log.Error("The file picker failed.", e); return null; }
    }
}
