using System.Windows.Input;
using Flaxen.Core.Configuration;
using Flaxen.Core.Localization;
using Flaxen.Core.Models;

namespace Flaxen.Core.ViewModels;

public abstract class PageViewModel(PageKey key, string title) : ObservableObject
{
    public PageKey Key { get; } = key;
    public string Title { get; } = title;
    /// <summary>Wide pages use more of the window than text-like pages.</summary>
    public virtual bool IsWide => false;
}

public sealed class HomeViewModel() : PageViewModel(PageKey.Home, Strings.Home);

public sealed class SettingsViewModel : PageViewModel
{
    private readonly AppSettings _settings;
    private string _theme;
    private bool _reopenLastPage;
    private string _status = "";

    public SettingsViewModel(AppSettings settings, SettingsStore store, AppPaths paths, VsCodeViewModel? vsCode = null)
        : base(PageKey.Settings, Strings.Settings)
    {
        _settings = settings;
        VsCode = vsCode;
        _theme = settings.Theme;
        _reopenLastPage = settings.ReopenLastPage;
        SettingsPath = store.FilePath;
        LogPath = paths.LogDirectory;
        SaveCommand = new Command(() =>
        {
            _settings.Theme = Theme;
            _settings.ReopenLastPage = ReopenLastPage;
            ThemeSaved?.Invoke(Theme);
            Status = store.TrySave(_settings) ? Strings.Saved : Strings.SaveFailed;
        });
    }

    public VsCodeViewModel? VsCode { get; }
    public event Action<string>? ThemeSaved;
    public IReadOnlyList<string> Themes { get; } = ["System", "Light", "Dark"];
    public string Theme { get => _theme; set { if (Set(ref _theme, value)) Status = ""; } }
    public bool ReopenLastPage { get => _reopenLastPage; set { if (Set(ref _reopenLastPage, value)) Status = ""; } }
    public string Status { get => _status; private set => Set(ref _status, value); }
    public string SettingsPath { get; }
    public string LogPath { get; }
    public ICommand SaveCommand { get; }
}
