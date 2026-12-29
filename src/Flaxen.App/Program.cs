using Avalonia;
using Flaxen.Core.Configuration;
using Flaxen.Core.Services;

namespace Flaxen.App;

internal static class Program
{
    [STAThread]
    public static int Main(string[] args)
    {
        var paths = AppPaths.ForCurrentUser();
        var log = new FileLog(paths.LogDirectory);
        AppDomain.CurrentDomain.UnhandledException += (_, e) => log.Error("Unhandled exception.", e.ExceptionObject as Exception);
        TaskScheduler.UnobservedTaskException += (_, e) => { log.Error("Unobserved task exception.", e.Exception); e.SetObserved(); };
        try
        {
            log.Info("Starting.");
            return AppBuilder.Configure(() => new App(paths, log))
                .UsePlatformDetect()
                .LogToTrace()
                .StartWithClassicDesktopLifetime(args);
        }
        catch (Exception e)
        {
            log.Error("Fatal error.", e);
            Console.Error.WriteLine(e);
            return 1;
        }
    }
}
