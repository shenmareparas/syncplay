namespace SyncplayWin.Core.Services;

public static class RepoPathResolver
{
    public const string ClientEntryFile = "syncplayClient.py";
    public const string BundledCoreExeName = "syncplay-core.exe";

    public static string? ResolveBundledCoreExe(string? baseDirectory = null)
    {
        var dir = baseDirectory ?? AppContext.BaseDirectory;
        var candidates = new[]
        {
            Path.Combine(dir, "core", BundledCoreExeName),
            Path.Combine(dir, BundledCoreExeName),
        };

        foreach (var candidate in candidates)
        {
            if (File.Exists(candidate))
            {
                return Path.GetFullPath(candidate);
            }
        }

        return null;
    }

    public static string? ResolveRepoRoot(string? startingDirectory = null, string? envOverride = null)
    {
        var candidate = envOverride ?? Environment.GetEnvironmentVariable("SYNCPLAY_REPO_ROOT");
        if (!string.IsNullOrWhiteSpace(candidate) && File.Exists(Path.Combine(candidate, ClientEntryFile)))
        {
            return Path.GetFullPath(candidate);
        }

        var current = new DirectoryInfo(startingDirectory ?? AppContext.BaseDirectory);
        while (current is not null)
        {
            if (File.Exists(Path.Combine(current.FullName, ClientEntryFile)))
            {
                return current.FullName;
            }
            current = current.Parent;
        }

        return null;
    }

    public static string ResolvePythonExecutable(string repoRoot, string? envOverride = null)
    {
        var explicitPython = envOverride ?? Environment.GetEnvironmentVariable("SYNCPLAY_PYTHON");
        if (!string.IsNullOrWhiteSpace(explicitPython))
        {
            return explicitPython;
        }

        var venvPythonWindows = Path.Combine(repoRoot, ".venv", "Scripts", "python.exe");
        if (File.Exists(venvPythonWindows))
        {
            return venvPythonWindows;
        }

        var venvPythonPosix = Path.Combine(repoRoot, ".venv", "bin", "python");
        if (File.Exists(venvPythonPosix))
        {
            return venvPythonPosix;
        }

        return OperatingSystem.IsWindows() ? "python.exe" : "python3";
    }
}
