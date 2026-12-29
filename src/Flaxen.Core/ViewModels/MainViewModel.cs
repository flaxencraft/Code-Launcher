using Flaxen.Core.Models;

namespace Flaxen.Core.ViewModels;

/// <summary>The application shell. Holds the registered pages and the current one.</summary>
public sealed class MainViewModel : ObservableObject
{
    public const double CompactBelow = 720;
    private readonly AppSettings _settings;
    private PageViewModel _current;
    private bool _isCompact;
    private string _error = "";

    public MainViewModel(IEnumerable<PageViewModel> pages, AppSettings settings, DialogViewModel? dialog = null)
    {
        Dialog = dialog ?? new();
        _settings = settings;
        Pages = [.. pages.OrderBy(p => p.Key)];
        var start = settings.ReopenLastPage ? settings.LastPage : PageKey.Home;
        _current = Pages.First(p => p.Key == start);
        Terminal = Pages.OfType<TerminalViewModel>().FirstOrDefault();
        if (Terminal is { } terminal)
            foreach (var projects in Pages.OfType<ProjectsViewModel>())
                projects.TerminalRequested += path =>
                {
                    Navigate(PageKey.Terminal);
                    _ = terminal.OpenAt(path);
                };
    }

    public IReadOnlyList<PageViewModel> Pages { get; }
    public DialogViewModel Dialog { get; }

    public PageViewModel Current
    {
        get => _current;
        // A ListBox can momentarily report no selection; keep the current page then.
        set
        {
            if (value is null || !Set(ref _current, value)) return;
            _settings.LastPage = value.Key;
            Raise(nameof(IsTerminalPage));
            Raise(nameof(PageContent));
        }
    }

    // The terminal page stays in the window permanently so that its screens survive navigation.
    public TerminalViewModel? Terminal { get; }
    public bool IsTerminalPage => Current is TerminalViewModel;
    public PageViewModel? PageContent => IsTerminalPage ? null : Current;

    public void Navigate(PageKey key) => Current = Pages.First(p => p.Key == key);
    public bool IsCompact { get => _isCompact; private set => Set(ref _isCompact, value); }
    public void SetWidth(double width) => IsCompact = width < CompactBelow;
    public string Error { get => _error; set => Set(ref _error, value); }
}
