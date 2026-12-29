namespace Flaxen.Core.Models;

public sealed record ProjectInfo(string Name, string Path, bool IsMissing);

public sealed record ScanResult(IReadOnlyList<ProjectInfo> Projects, IReadOnlyList<string> Errors);
