namespace Flaxen.Core.Models;

public sealed class AppSettings
{
    public string Theme { get; set; } = "System";
    public bool ReopenLastPage { get; set; }
    public PageKey LastPage { get; set; } = PageKey.Home;
    public double WindowWidth { get; set; } = 960;
    public double WindowHeight { get; set; } = 640;

    /// <summary>Directories whose immediate child folders are projects.</summary>
    public List<string> ProjectLocations { get; set; } = [];
    /// <summary>Project folders added or created one by one.</summary>
    public List<string> AddedProjects { get; set; } = [];
    /// <summary>Scanned folders the user removed from the launcher. Their files are untouched.</summary>
    public List<string> HiddenProjects { get; set; } = [];
    public ProjectViewMode ProjectView { get; set; } = ProjectViewMode.Cards;
    /// <summary>Empty means automatic detection.</summary>
    public string VsCodePath { get; set; } = "";
    /// <summary>Shell for new terminal sessions. Empty means the detected default.</summary>
    public string TerminalShell { get; set; } = "";
}

// The sidebar is ordered by these values. Settings files store the names, not the numbers.
public enum PageKey { Home, Projects, Terminal, Settings }

public enum ProjectViewMode { Cards, List }
