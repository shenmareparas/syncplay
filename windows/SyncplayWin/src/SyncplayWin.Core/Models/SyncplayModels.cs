using System.Text.Json.Serialization;

namespace SyncplayWin.Core.Models;

public sealed record SyncplayUserItem
{
    [JsonPropertyName("username")]
    public string Username { get; init; } = string.Empty;

    [JsonPropertyName("room")]
    public string Room { get; init; } = string.Empty;

    [JsonPropertyName("ready")]
    public bool Ready { get; init; }

    [JsonPropertyName("isController")]
    public bool? IsController { get; init; }

    [JsonPropertyName("file")]
    public string? File { get; init; }

    [JsonPropertyName("duration")]
    public double? Duration { get; init; }
}

public sealed record SyncplayMessageItem
{
    public Guid Id { get; init; } = Guid.NewGuid();
    public string Text { get; init; } = string.Empty;
    public bool IsMotd { get; init; }
    public bool IsError { get; init; }
    public DateTimeOffset Timestamp { get; init; } = DateTimeOffset.Now;
}

public sealed record DiscoveredPlayer
{
    [JsonPropertyName("name")]
    public string Name { get; init; } = string.Empty;

    [JsonPropertyName("path")]
    public string Path { get; init; } = string.Empty;

    public override string ToString() => string.IsNullOrWhiteSpace(Name) ? Path : $"{Name} ({Path})";
}

public sealed record SyncplayConfig
{
    public string Host { get; init; } = "syncplay.pl";
    public int Port { get; init; } = 8995;
    public string Username { get; init; } = string.Empty;
    public string Room { get; init; } = string.Empty;
    public string PlayerPath { get; init; } = string.Empty;
    public bool SharedPlaylistEnabled { get; init; } = true;
    public bool PauseOnLeave { get; init; }
    public string UnpauseAction { get; init; } = "IfOthersReady";
    public bool SlowOnDesync { get; init; } = true;
    public bool RewindOnDesync { get; init; } = true;
    public bool ChatInputEnabled { get; init; } = true;
    public bool ShowOsd { get; init; } = true;
    public string FilenamePrivacyMode { get; init; } = "SendRaw";

    public string ServerAddress => $"{Host}:{Port}";

    public Dictionary<string, object?> ToBridgeDictionary() => new()
    {
        ["host"] = Host,
        ["port"] = Port,
        ["name"] = Username,
        ["room"] = Room,
        ["playerPath"] = PlayerPath,
        ["sharedPlaylistEnabled"] = SharedPlaylistEnabled,
        ["pauseOnLeave"] = PauseOnLeave,
        ["unpauseAction"] = UnpauseAction,
        ["slowOnDesync"] = SlowOnDesync,
        ["rewindOnDesync"] = RewindOnDesync,
        ["chatInputEnabled"] = ChatInputEnabled,
        ["showOSD"] = ShowOsd,
        ["filenamePrivacyMode"] = FilenamePrivacyMode,
    };
}

public sealed record BridgeCommand(
    [property: JsonPropertyName("action")] string Action,
    [property: JsonPropertyName("payload")] Dictionary<string, object?> Payload);

public enum NavigationSection
{
    Chat,
    Playlist,
    Rooms,
    Settings,
}
