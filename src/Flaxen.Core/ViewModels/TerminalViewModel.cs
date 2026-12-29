using System.ComponentModel;
using System.Windows.Input;
using Flaxen.Core.Configuration;
using Flaxen.Core.Localization;
using Flaxen.Core.Models;
using Flaxen.Core.Services;
using Flaxen.Core.Terminal;

namespace Flaxen.Core.ViewModels;

public sealed class TerminalViewModel : PageViewModel
{
    private readonly TerminalManager _manager;
    private readonly AppSettings _settings;
    private readonly SettingsStore _store;
    private readonly IPathPicker _picker;
    private readonly DialogViewModel _dialog;
    private TerminalSession? _selected;
    private ShellInfo? _shell;
    private string _workingDirectory;

    public TerminalViewModel(TerminalManager manager, ShellDetector detector, AppSettings settings,
        SettingsStore store, IPathPicker picker, DialogViewModel dialog, string home)
        : base(PageKey.Terminal, Strings.Terminal)
    {
        (_manager, _settings, _store, _picker, _dialog) = (manager, settings, store, picker, dialog);
        Shells = detector.Detect();
        _shell = Shells.FirstOrDefault(s => s.Path == settings.TerminalShell) ?? Shells.FirstOrDefault();
        _workingDirectory = settings.ProjectLocations.FirstOrDefault(Directory.Exists) ?? home;
        NewSessionCommand = new Command(() => _ = OpenAsync());
        BrowseCommand = new Command(() => _ = BrowseAsync());
        InterruptCommand = new Command(() => Selected?.Interrupt());
        ClearCommand = new Command(() => { if (Selected is { } s) ClearRequested?.Invoke(s); });
        TerminateCommand = new Command(() => _ = TerminateAsync());
        CloseCommand = new Command(() => _ = CloseAsync());
    }

    /// <summary>The view owns the screen contents, so clearing is its job.</summary>
    public event Action<TerminalSession>? ClearRequested;

    public IReadOnlyList<ShellInfo> Shells { get; }
    public IEnumerable<TerminalSession> Sessions => _manager.Sessions;

    public ShellInfo? SelectedShell
    {
        get => _shell;
        set
        {
            if (value is null || !Set(ref _shell, value)) return;
            _settings.TerminalShell = value.Path;
            if (!_store.TrySave(_settings)) _dialog.Notify(Strings.SaveFailed, isError: true);
        }
    }

    public string WorkingDirectory { get => _workingDirectory; private set => Set(ref _workingDirectory, value); }

    public TerminalSession? Selected
    {
        get => _selected;
        set
        {
            var previous = _selected;
            if (!Set(ref _selected, value)) return;
            if (previous is not null) previous.PropertyChanged -= OnSelectedChanged;
            if (value is not null) value.PropertyChanged += OnSelectedChanged;
            RaiseState();
        }
    }

    public bool HasSelection => Selected is not null;
    public bool IsRunning => Selected?.IsRunning == true;
    public bool IsEmpty => _manager.Sessions.Count == 0;
    public string Status => Selected is { } s ? $"{s.Status}  ·  {s.WorkingDirectory}" : "";

    public ICommand NewSessionCommand { get; }
    public ICommand BrowseCommand { get; }
    public ICommand InterruptCommand { get; }
    public ICommand ClearCommand { get; }
    public ICommand TerminateCommand { get; }
    public ICommand CloseCommand { get; }

    public async Task BrowseAsync()
    {
        if (await _picker.PickFolderAsync(Strings.PickWorkingDirectory) is { } path) WorkingDirectory = path;
    }

    /// <summary>Starts a session in another folder, for example from a project.</summary>
    public Task OpenAt(string directory)
    {
        WorkingDirectory = directory;
        return OpenAsync();
    }

    public async Task OpenAsync()
    {
        if (SelectedShell is not { } shell) { _dialog.Notify(Strings.NoShell, isError: true); return; }
        if (!Directory.Exists(WorkingDirectory)) { _dialog.Notify(Strings.FolderNotFound, isError: true); return; }
        var session = _manager.Create(shell, WorkingDirectory);
        Selected = session;
        RaiseState();
        await session.StartAsync();
    }

    public async Task TerminateAsync()
    {
        if (Selected is not { IsRunning: true } session) return;
        if (await _dialog.ConfirmAsync(Strings.EndProcessTitle, string.Format(Strings.EndProcessMessage, session.Name), Strings.EndProcess))
            await session.TerminateAsync();
    }

    public async Task CloseAsync()
    {
        if (Selected is not { } session) return;
        if (session.IsRunning &&
            !await _dialog.ConfirmAsync(Strings.CloseSessionTitle, string.Format(Strings.CloseSessionMessage, session.Name), Strings.CloseSession))
            return;
        var index = _manager.Sessions.IndexOf(session);
        var closing = _manager.CloseAsync(session);
        Selected = _manager.Sessions.Count == 0 ? null : _manager.Sessions[Math.Clamp(index, 0, _manager.Sessions.Count - 1)];
        RaiseState();
        await closing;
    }

    private void OnSelectedChanged(object? sender, PropertyChangedEventArgs e) => RaiseState();

    private void RaiseState()
    {
        Raise(nameof(HasSelection));
        Raise(nameof(IsRunning));
        Raise(nameof(IsEmpty));
        Raise(nameof(Status));
    }
}
