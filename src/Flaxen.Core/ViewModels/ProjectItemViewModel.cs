using System.Windows.Input;
using Flaxen.Core.Models;

namespace Flaxen.Core.ViewModels;

public sealed class ProjectItemViewModel(ProjectInfo project, Func<ProjectItemViewModel, Task> openCode,
    Func<ProjectItemViewModel, Task> openFolder, Func<ProjectItemViewModel, Task> reveal,
    Action<ProjectItemViewModel> remove, Func<ProjectItemViewModel, Task> delete, Action<ProjectItemViewModel> openTerminal)
{
    public string Name => project.Name;
    public string Path => project.Path;
    public bool IsMissing => project.IsMissing;

    public ICommand OpenCodeCommand => field ??= new Command(() => _ = openCode(this), () => !IsMissing);
    public ICommand OpenTerminalCommand => field ??= new Command(() => openTerminal(this), () => !IsMissing);
    public ICommand OpenFolderCommand => field ??= new Command(() => _ = openFolder(this), () => !IsMissing);
    public ICommand RevealCommand => field ??= new Command(() => _ = reveal(this), () => !IsMissing);
    public ICommand RemoveCommand => field ??= new Command(() => remove(this));
    public ICommand DeleteCommand => field ??= new Command(() => _ = delete(this), () => !IsMissing);
}

public sealed class LocationItemViewModel(string path, Func<string, Task> remove)
{
    public string Path => path;
    public ICommand RemoveCommand => field ??= new Command(() => _ = remove(path));
}
