using System.Windows.Input;
using Flaxen.Core.Configuration;
using Flaxen.Core.Localization;
using Flaxen.Core.Models;
using Flaxen.Core.Services;

namespace Flaxen.Core.ViewModels;

/// <summary>The VS Code section of Settings. Choices here are saved immediately.</summary>
public sealed class VsCodeViewModel : ObservableObject
{
    private readonly AppSettings _settings;
    private readonly SettingsStore _store;
    private readonly VsCodeLocator _locator;
    private readonly IPathPicker _picker;
    private string _status = "";

    public VsCodeViewModel(AppSettings settings, SettingsStore store, VsCodeLocator locator, IPathPicker picker)
    {
        (_settings, _store, _locator, _picker) = (settings, store, locator, picker);
        BrowseCommand = new Command(() => _ = BrowseAsync());
        AutoCommand = new Command(() => _ = SaveAsync(""));
    }

    public string Status { get => _status; private set => Set(ref _status, value); }
    public ICommand BrowseCommand { get; }
    public ICommand AutoCommand { get; }

    public async Task BrowseAsync()
    {
        if (await _picker.PickFileAsync(Strings.PickCode) is not { } chosen) return;
        if (_locator.Usable(chosen) is not { } program) { Status = Strings.CodeInvalid; return; }
        await SaveAsync(program);
    }

    public async Task SaveAsync(string path)
    {
        _settings.VsCodePath = path;
        if (!_store.TrySave(_settings)) { Status = Strings.SaveFailed; return; }
        await DescribeAsync();
    }

    public async Task DescribeAsync()
    {
        var configured = _settings.VsCodePath;
        var program = await Task.Run(() => _locator.Resolve(configured));
        Status = configured.Length == 0
            ? program is null ? Strings.CodeNotFound : string.Format(Strings.CodeDetected, program)
            : program is null ? Strings.CodeConfiguredMissing : string.Format(Strings.CodeConfigured, program);
    }
}
