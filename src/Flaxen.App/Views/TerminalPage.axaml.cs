using System.Collections.Specialized;
using System.ComponentModel;
using Avalonia.Controls;
using Avalonia.Threading;
using Flaxen.Core.Services;
using Flaxen.Core.Terminal;
using Flaxen.Core.ViewModels;
using Flaxen.Pty;
using Iciclecreek.Terminal;
using XTerm.Options;

namespace Flaxen.App.Views;

/// <summary>
/// Keeps one terminal control per session for as long as the session exists. The controls only draw and
/// forward input; the processes belong to the sessions.
/// </summary>
public partial class TerminalPage : UserControl
{
    private readonly Dictionary<TerminalSession, TerminalControl> _terminals = [];
    private TerminalViewModel? _page;
    private IAppLog? _log;
    private Panel? _host;

    public TerminalPage()
    {
        InitializeComponent();
        // In a short window the space belongs to the terminal.
        SizeChanged += (_, e) =>
        {
            var roomy = e.NewSize.Height >= 480;
            if (this.FindControl<TextBlock>("Heading") is { } heading) heading.IsVisible = roomy;
            if (this.FindControl<TextBlock>("Details") is { } details) details.IsVisible = roomy;
        };
    }

    public void Connect(TerminalViewModel page, TerminalManager manager, IAppLog log)
    {
        (_page, _log) = (page, log);
        _host = this.FindControl<Panel>("Host");
        manager.Sessions.CollectionChanged += OnSessionsChanged;
        page.PropertyChanged += (_, e) => { if (e.PropertyName == nameof(TerminalViewModel.Selected)) ShowSelected(); };
        page.ClearRequested += session => { if (_terminals.TryGetValue(session, out var t)) { t.ClearScreen(); t.Focus(); } };
    }

    private void OnSessionsChanged(object? sender, NotifyCollectionChangedEventArgs e)
    {
        foreach (TerminalSession session in e.NewItems ?? Array.Empty<TerminalSession>())
            session.PropertyChanged += OnSessionChanged;
        foreach (TerminalSession session in e.OldItems ?? Array.Empty<TerminalSession>())
        {
            session.PropertyChanged -= OnSessionChanged;
            if (!_terminals.Remove(session, out var terminal)) continue;
            // Let go before the session ends the process.
            terminal.DetachConnection();
            _host?.Children.Remove(terminal);
            terminal.Dispose();
        }
    }

    private void OnSessionChanged(object? sender, PropertyChangedEventArgs e)
    {
        if (sender is TerminalSession { Process: PortaTerminalProcess process } session && !_terminals.ContainsKey(session))
            Attach(session, process);
    }

    private void Attach(TerminalSession session, PortaTerminalProcess process)
    {
        if (_host is null) return;
        var terminal = new TerminalControl
        {
            Process = "", // an empty name stops the control from launching a shell of its own
            BufferSize = 5000,
            FontSize = 13,
            // Keeps the standard colors readable on both light and dark backgrounds.
            Options = new TerminalOptions { MinimumContrastRatio = 4.5 },
            IsVisible = session == _page?.Selected
        };
        _terminals[session] = terminal;
        _host.Children.Add(terminal);
        try
        {
            terminal.AttachConnection(process.Connection);
        }
        catch (Exception e)
        {
            _log?.Error("The terminal view could not be attached.", e);
            return;
        }

        // Attaching does not tell an existing pseudo-terminal the size of the control.
        Dispatcher.UIThread.Post(() =>
        {
            if (!_terminals.ContainsKey(session)) return;
            try { if (!process.HasExited) process.Connection.Resize(terminal.Terminal.Cols, terminal.Terminal.Rows); }
            catch (Exception e) { _log?.Error("The terminal could not be resized.", e); }
            if (terminal.IsVisible) terminal.Focus();
        }, DispatcherPriority.Background);
    }

    private void ShowSelected()
    {
        foreach (var (session, terminal) in _terminals) terminal.IsVisible = session == _page?.Selected;
        if (_page?.Selected is { } selected && _terminals.TryGetValue(selected, out var visible))
            Dispatcher.UIThread.Post(() => visible.Focus(), DispatcherPriority.Background);
    }
}
