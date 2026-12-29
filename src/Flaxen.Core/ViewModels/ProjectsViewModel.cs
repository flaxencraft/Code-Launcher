using System.Windows.Input;
using Flaxen.Core.Localization;
using Flaxen.Core.Models;
using Flaxen.Core.Services;

namespace Flaxen.Core.ViewModels;

public sealed class ProjectsViewModel : PageViewModel
{
    private readonly ProjectLibrary _library;
    private readonly ExternalLauncher _launcher;
    private readonly IPathPicker _picker;
    private readonly DialogViewModel _dialog;
    private readonly IAppLog _log;
    private List<ProjectItemViewModel> _all = [];
    private IReadOnlyList<ProjectItemViewModel> _items = [];
    private IReadOnlyList<LocationItemViewModel> _locations = [];
    private string _search = "", _scanErrors = "", _newName = "", _newParent = "", _createError = "";
    private bool _isLoading, _isCreating, _showLocations, _isDeleting;
    private int _scan;

    public ProjectsViewModel(ProjectLibrary library, ExternalLauncher launcher, IPathPicker picker,
        DialogViewModel dialog, IAppLog log) : base(PageKey.Projects, Strings.ProjectsTitle)
    {
        (_library, _launcher, _picker, _dialog, _log) = (library, launcher, picker, dialog, log);
        ShowCardsCommand = new Command(() => SetView(ProjectViewMode.Cards));
        ShowListCommand = new Command(() => SetView(ProjectViewMode.List));
        RefreshCommand = new Command(() => _ = RefreshAsync());
        AddLocationCommand = new Command(() => _ = AddLocationAsync());
        AddProjectCommand = new Command(() => _ = AddProjectAsync());
        ToggleLocationsCommand = new Command(() => ShowLocations = !ShowLocations);
        RestoreHiddenCommand = new Command(() => _ = ApplyAsync(_library.RestoreHidden()));
        NewProjectCommand = new Command(StartCreate);
        BrowseParentCommand = new Command(() => _ = BrowseParentAsync());
        CreateCommand = new Command(() => _ = CreateAsync());
        CancelCreateCommand = new Command(() => IsCreating = false);
        LoadLocations();
    }

    public override bool IsWide => true;

    /// <summary>A project asked for a terminal. The shell decides what that means.</summary>
    public event Action<string>? TerminalRequested;

    public IReadOnlyList<ProjectItemViewModel> Items { get => _items; private set => Set(ref _items, value); }
    public IReadOnlyList<LocationItemViewModel> Locations { get => _locations; private set => Set(ref _locations, value); }

    public string Search { get => _search; set { if (Set(ref _search, value ?? "")) Filter(); } }
    public bool IsCardView => _library.ViewMode == ProjectViewMode.Cards;
    public bool IsListView => !IsCardView;

    public bool IsLoading { get => _isLoading; private set { if (Set(ref _isLoading, value)) RaiseEmpty(); } }
    public bool IsEmpty => !IsLoading && Items.Count == 0;
    public string EmptyMessage =>
        _all.Count > 0 ? Strings.NoMatches :
        _library.Locations.Count == 0 ? Strings.NoProjects : Strings.NoFoldersFound;

    public string ScanErrors { get => _scanErrors; private set { if (Set(ref _scanErrors, value)) Raise(nameof(HasScanErrors)); } }
    public bool HasScanErrors => ScanErrors.Length > 0;

    public bool ShowLocations { get => _showLocations; set => Set(ref _showLocations, value); }
    public string LocationsButton => string.Format(Strings.LocationsButton, _library.Locations.Count);
    public bool HasNoLocations => _library.Locations.Count == 0;
    public bool HasHidden => _library.HiddenCount > 0;
    public string RestoreText => string.Format(Strings.RestoreHidden, _library.HiddenCount);

    public bool IsCreating { get => _isCreating; private set => Set(ref _isCreating, value); }
    public string NewName { get => _newName; set { if (Set(ref _newName, value ?? "")) CreateError = ""; } }
    public string NewParent { get => _newParent; private set => Set(ref _newParent, value); }
    public string CreateError { get => _createError; private set { if (Set(ref _createError, value)) Raise(nameof(HasCreateError)); } }
    public bool HasCreateError => CreateError.Length > 0;

    public ICommand ShowCardsCommand { get; }
    public ICommand ShowListCommand { get; }
    public ICommand RefreshCommand { get; }
    public ICommand AddLocationCommand { get; }
    public ICommand AddProjectCommand { get; }
    public ICommand ToggleLocationsCommand { get; }
    public ICommand RestoreHiddenCommand { get; }
    public ICommand NewProjectCommand { get; }
    public ICommand BrowseParentCommand { get; }
    public ICommand CreateCommand { get; }
    public ICommand CancelCreateCommand { get; }

    public async Task RefreshAsync()
    {
        var scan = ++_scan; // a slower, older scan must not overwrite a newer one
        IsLoading = true;
        try
        {
            var result = await _library.ScanAsync();
            if (scan != _scan) return;
            _all = [.. result.Projects.Select(p => new ProjectItemViewModel(p,
                i => LaunchAsync(_launcher.OpenInCodeAsync(i.Path)),
                i => LaunchAsync(_launcher.OpenFolderAsync(i.Path)),
                i => LaunchAsync(_launcher.RevealAsync(i.Path)),
                i => _ = ApplyAsync(_library.RemoveProject(i.Path)),
                DeleteAsync,
                i => TerminalRequested?.Invoke(i.Path)))];
            ScanErrors = string.Join(Environment.NewLine, result.Errors);
            Filter();
        }
        catch (Exception e)
        {
            _log.Error("Project scan failed.", e);
            if (scan == _scan) ScanErrors = Strings.ScanFailed;
        }
        finally
        {
            if (scan == _scan) IsLoading = false;
        }
    }

    public async Task AddLocationAsync()
    {
        if (await _picker.PickFolderAsync(Strings.PickLocation) is { } path) await ApplyAsync(_library.AddLocation(path));
    }

    public async Task AddProjectAsync()
    {
        if (await _picker.PickFolderAsync(Strings.PickProject) is { } path) await ApplyAsync(_library.AddProject(path));
    }

    public void StartCreate()
    {
        NewName = "";
        CreateError = "";
        if (NewParent.Length == 0 && _library.Locations.Count > 0) NewParent = _library.Locations[0];
        IsCreating = true;
    }

    public async Task BrowseParentAsync()
    {
        if (await _picker.PickFolderAsync(Strings.PickParent) is { } path) { NewParent = path; CreateError = ""; }
    }

    public async Task CreateAsync()
    {
        var result = _library.CreateProject(NewName, NewParent);
        if (!result.Ok) { CreateError = result.Message; return; }
        IsCreating = false;
        await ApplyAsync(result);
    }

    private async Task RemoveLocationAsync(string path)
    {
        if (await _dialog.ConfirmAsync(Strings.RemoveLocationTitle, string.Format(Strings.RemoveLocationMessage, path), Strings.Remove))
            await ApplyAsync(_library.RemoveLocation(path));
    }

    private async Task DeleteAsync(ProjectItemViewModel item)
    {
        if (_isDeleting) return;
        if (_library.DeleteBlocker(item.Path) is { } blocked) { _dialog.Notify(blocked, isError: true); return; }
        if (!await _dialog.ConfirmAsync(Strings.DeleteTitle, string.Format(Strings.DeleteMessage, item.Path), Strings.DeleteConfirm)) return;
        _isDeleting = true;
        try
        {
            var result = await _library.DeleteProjectAsync(item.Path);
            _dialog.Notify(result.Message, !result.Ok);
        }
        finally { _isDeleting = false; }
        await RefreshAsync(); // also after a failure, which may have removed part of the folder
    }

    private async Task LaunchAsync(Task<string> launch)
    {
        var error = await launch;
        _dialog.Notify(error, isError: error.Length > 0);
    }

    private async Task ApplyAsync(OperationResult result)
    {
        _dialog.Notify(result.Message, !result.Ok);
        LoadLocations();
        await RefreshAsync();
    }

    private void SetView(ProjectViewMode mode)
    {
        if (!_library.SetViewMode(mode)) _dialog.Notify(Strings.SaveFailed, isError: true);
        Raise(nameof(IsCardView));
        Raise(nameof(IsListView));
    }

    private void LoadLocations()
    {
        Locations = [.. _library.Locations.Select(l => new LocationItemViewModel(l, RemoveLocationAsync))];
        Raise(nameof(LocationsButton));
        Raise(nameof(HasNoLocations));
        Raise(nameof(HasHidden));
        Raise(nameof(RestoreText));
    }

    private void Filter()
    {
        var text = Search.Trim();
        Items = [.. _all.Where(p => p.Name.Contains(text, StringComparison.CurrentCultureIgnoreCase))];
        RaiseEmpty();
    }

    private void RaiseEmpty()
    {
        Raise(nameof(IsEmpty));
        Raise(nameof(EmptyMessage));
    }
}
