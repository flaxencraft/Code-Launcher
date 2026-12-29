namespace Flaxen.Core.Services;

/// <summary>Native pickers, implemented by the UI. Null means the user cancelled.</summary>
public interface IPathPicker
{
    Task<string?> PickFolderAsync(string title);
    Task<string?> PickFileAsync(string title);
}
