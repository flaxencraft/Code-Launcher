using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.ApplicationLifetimes;
using Avalonia.Markup.Xaml;
using Avalonia.Styling;
using Avalonia.Threading;
using Flaxen.App.Services;
using Flaxen.Core.Terminal;
using Flaxen.Pty;
using Flaxen.App.Views;
using Flaxen.Core.Configuration;
using Flaxen.Core.Localization;
using Flaxen.Core.Services;
using Flaxen.Core.ViewModels;
using Microsoft.Extensions.DependencyInjection;

namespace Flaxen.App;

public partial class App(AppPaths paths, IAppLog log) : Application
{
    // Avalonia's runtime XAML loader and previewer need a public parameterless constructor (AVLN3001).
    // Program.cs uses the two-argument constructor, so the app keeps a single log instance.
    public App() : this(AppPaths.ForCurrentUser()) { }

    private App(AppPaths paths) : this(paths, new FileLog(paths.LogDirectory)) { }

    public override void Initialize() => AvaloniaXamlLoader.Load(this);

    public override void OnFrameworkInitializationCompleted()
    {
        if (ApplicationLifetime is IClassicDesktopStyleApplicationLifetime desktop)
        {
            var os = OperatingSystem.IsWindows() ? OsKind.Windows : OperatingSystem.IsMacOS() ? OsKind.MacOS : OsKind.Linux;
            var home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);

            var services = new ServiceCollection()
                .AddSingleton(paths)
                .AddSingleton(log)
                .AddSingleton<SettingsStore>()
                .AddSingleton(p => p.GetRequiredService<SettingsStore>().Load())
                .AddSingleton<DialogViewModel>()
                .AddSingleton<IPathPicker>(_ => new PathPicker(() => desktop.MainWindow, log))
                .AddSingleton<IProcessRunner, ProcessRunner>()
                .AddSingleton(_ => new VsCodeLocator(os, Environment.GetEnvironmentVariable, home, File.Exists))
                .AddSingleton(p => new ProjectLibrary(p.GetRequiredService<Core.Models.AppSettings>(),
                    p.GetRequiredService<SettingsStore>(), log, os, home))
                .AddSingleton(p => new ExternalLauncher(p.GetRequiredService<VsCodeLocator>(),
                    p.GetRequiredService<IProcessRunner>(), p.GetRequiredService<Core.Models.AppSettings>(), log, os))
                .AddSingleton<VsCodeViewModel>()
                .AddSingleton<SettingsViewModel>()
                .AddSingleton<ProjectsViewModel>()
                .AddSingleton<ITerminalProcessFactory, PortaTerminalFactory>()
                .AddSingleton(_ => new ShellDetector(os, Environment.GetEnvironmentVariable, File.Exists))
                .AddSingleton(p => new TerminalManager(p.GetRequiredService<ITerminalProcessFactory>(),
                    action => Dispatcher.UIThread.Post(action), log))
                .AddSingleton(p => new TerminalViewModel(p.GetRequiredService<TerminalManager>(),
                    p.GetRequiredService<ShellDetector>(), p.GetRequiredService<Core.Models.AppSettings>(),
                    p.GetRequiredService<SettingsStore>(), p.GetRequiredService<IPathPicker>(),
                    p.GetRequiredService<DialogViewModel>(), home))
                .AddSingleton<PageViewModel>(p => p.GetRequiredService<TerminalViewModel>())
                .AddSingleton<PageViewModel>(p => p.GetRequiredService<ProjectsViewModel>())
                .AddSingleton<PageViewModel, HomeViewModel>()
                .AddSingleton<PageViewModel>(p => p.GetRequiredService<SettingsViewModel>())
                .AddSingleton<MainViewModel>()
                .BuildServiceProvider();

            var main = services.GetRequiredService<MainViewModel>();
            var settingsPage = services.GetRequiredService<SettingsViewModel>();
            var settings = services.GetRequiredService<Core.Models.AppSettings>();
            var store = services.GetRequiredService<SettingsStore>();

            void ApplyTheme(string theme) => RequestedThemeVariant = theme switch
            {
                "Light" => ThemeVariant.Light,
                "Dark" => ThemeVariant.Dark,
                _ => ThemeVariant.Default
            };
            ApplyTheme(settings.Theme);
            settingsPage.ThemeSaved += ApplyTheme;

            Dispatcher.UIThread.UnhandledException += (_, e) =>
            {
                log.Error("UI exception.", e.Exception);
                main.Error = Strings.UnexpectedError;
                e.Handled = true;
            };

            var window = new MainWindow { DataContext = main };
            window.Width = Math.Max(settings.WindowWidth, window.MinWidth);
            window.Height = Math.Max(settings.WindowHeight, window.MinHeight);
            window.Closing += (_, _) =>
            {
                if (window.WindowState == Avalonia.Controls.WindowState.Normal)
                {
                    settings.WindowWidth = window.ClientSize.Width;
                    settings.WindowHeight = window.ClientSize.Height;
                }
                store.TrySave(settings);
            };
            var terminals = services.GetRequiredService<TerminalManager>();
            window.FindControl<TerminalPage>("TerminalPage")?.Connect(services.GetRequiredService<TerminalViewModel>(), terminals, log);
            desktop.Exit += (_, _) =>
            {
                log.Info("Exiting.");
                // Safe to block: ending sessions never needs the UI thread. No shell should outlive the window.
                if (!terminals.ShutdownAsync().Wait(TimeSpan.FromSeconds(5)))
                    log.Info("Some terminal processes had not ended after 5 seconds.");
                services.Dispose();
            };
            desktop.MainWindow = window;

            // Posted so that the awaits inside resume on the UI thread.
            var projects = services.GetRequiredService<ProjectsViewModel>();
            var vsCode = services.GetRequiredService<VsCodeViewModel>();
            Dispatcher.UIThread.Post(() => { _ = projects.RefreshAsync(); _ = vsCode.DescribeAsync(); });
        }
        base.OnFrameworkInitializationCompleted();
    }
}
