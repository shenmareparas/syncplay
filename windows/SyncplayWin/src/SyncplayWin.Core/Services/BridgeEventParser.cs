using System.Text.Json;
using SyncplayWin.Core.Models;

namespace SyncplayWin.Core.Services;

public abstract record BridgeEvent;

public sealed record MessageBridgeEvent(string Text, bool IsMotd) : BridgeEvent;
public sealed record ErrorBridgeEvent(string Text, bool Critical) : BridgeEvent;
public sealed record DebugBridgeEvent(string Text) : BridgeEvent;
public sealed record RoomUpdatedBridgeEvent(string Room) : BridgeEvent;
public sealed record UserlistUpdatedBridgeEvent(IReadOnlyList<SyncplayUserItem> Users) : BridgeEvent;
public sealed record PlaylistUpdatedBridgeEvent(IReadOnlyList<string> Items, string? Current) : BridgeEvent;
public sealed record PlaylistIndexUpdatedBridgeEvent(string? Current) : BridgeEvent;
public sealed record PlayersListedBridgeEvent(IReadOnlyList<DiscoveredPlayer> Players) : BridgeEvent;
public sealed record PublicServersListedBridgeEvent(IReadOnlyList<string> Servers) : BridgeEvent;
public sealed record ConfigUpdatedBridgeEvent(SyncplayConfig Config) : BridgeEvent;
public sealed record ConnectionStateBridgeEvent(bool Connected, string Status) : BridgeEvent;
public sealed record SslUpdatedBridgeEvent(bool Enabled, string Info) : BridgeEvent;
public sealed record UnknownBridgeEvent(string EventType) : BridgeEvent;

public static class BridgeEventParser
{
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNameCaseInsensitive = true,
    };

    public static BridgeEvent? ParseLine(string? line)
    {
        if (string.IsNullOrWhiteSpace(line))
        {
            return null;
        }

        try
        {
            using var doc = JsonDocument.Parse(line);
            var root = doc.RootElement;
            if (!root.TryGetProperty("type", out var typeProp) || typeProp.ValueKind != JsonValueKind.String)
            {
                return null;
            }

            var type = typeProp.GetString() ?? string.Empty;
            var payload = root.TryGetProperty("payload", out var payloadProp) && payloadProp.ValueKind == JsonValueKind.Object
                ? payloadProp
                : default;

            return type switch
            {
                "message" => new MessageBridgeEvent(
                    GetString(payload, "text"),
                    GetBool(payload, "isMotd")),
                "error" => new ErrorBridgeEvent(
                    GetString(payload, "text"),
                    GetBool(payload, "critical")),
                "debug" => new DebugBridgeEvent(GetString(payload, "text")),
                "room_updated" => new RoomUpdatedBridgeEvent(GetString(payload, "room")),
                "userlist_updated" => new UserlistUpdatedBridgeEvent(ParseUsers(payload)),
                "playlist_updated" => new PlaylistUpdatedBridgeEvent(
                    ParseStringList(payload, "items"),
                    GetNullableString(payload, "current")),
                "playlist_index_updated" => new PlaylistIndexUpdatedBridgeEvent(
                    GetNullableString(payload, "current")),
                "players_listed" => new PlayersListedBridgeEvent(ParsePlayers(payload)),
                "public_servers_listed" => new PublicServersListedBridgeEvent(ParseStringList(payload, "servers")),
                "config_updated" => ParseConfigEvent(payload),
                "connection_state" => new ConnectionStateBridgeEvent(
                    GetBool(payload, "connected"),
                    GetString(payload, "status", "Offline")),
                "ssl_updated" => new SslUpdatedBridgeEvent(
                    GetBool(payload, "enabled"),
                    GetString(payload, "info")),
                _ => new UnknownBridgeEvent(type),
            };
        }
        catch (JsonException)
        {
            return null;
        }
    }

    private static IReadOnlyList<SyncplayUserItem> ParseUsers(JsonElement payload)
    {
        if (payload.ValueKind != JsonValueKind.Object || !payload.TryGetProperty("users", out var usersProp))
        {
            return Array.Empty<SyncplayUserItem>();
        }

        return JsonSerializer.Deserialize<List<SyncplayUserItem>>(usersProp.GetRawText(), JsonOptions)
               ?? new List<SyncplayUserItem>();
    }

    private static IReadOnlyList<DiscoveredPlayer> ParsePlayers(JsonElement payload)
    {
        if (payload.ValueKind != JsonValueKind.Object || !payload.TryGetProperty("players", out var playersProp))
        {
            return Array.Empty<DiscoveredPlayer>();
        }

        return JsonSerializer.Deserialize<List<DiscoveredPlayer>>(playersProp.GetRawText(), JsonOptions)
               ?? new List<DiscoveredPlayer>();
    }

    private static IReadOnlyList<string> ParseStringList(JsonElement payload, string propertyName)
    {
        if (payload.ValueKind != JsonValueKind.Object || !payload.TryGetProperty(propertyName, out var listProp) || listProp.ValueKind != JsonValueKind.Array)
        {
            return Array.Empty<string>();
        }

        var result = new List<string>();
        foreach (var item in listProp.EnumerateArray())
        {
            if (item.ValueKind == JsonValueKind.String && item.GetString() is { } s)
            {
                result.Add(s);
            }
        }
        return result;
    }

    private static ConfigUpdatedBridgeEvent ParseConfigEvent(JsonElement payload)
    {
        if (payload.ValueKind != JsonValueKind.Object || !payload.TryGetProperty("config", out var cfg) || cfg.ValueKind != JsonValueKind.Object)
        {
            return new ConfigUpdatedBridgeEvent(new SyncplayConfig());
        }

        var config = new SyncplayConfig
        {
            Host = GetNullableString(cfg, "host") ?? "syncplay.pl",
            Port = GetInt(cfg, "port", 8995),
            Username = GetString(cfg, "name"),
            Room = GetString(cfg, "room"),
            PlayerPath = GetString(cfg, "playerPath"),
            SharedPlaylistEnabled = GetBool(cfg, "sharedPlaylistEnabled", true),
            PauseOnLeave = GetBool(cfg, "pauseOnLeave", false),
            UnpauseAction = GetNullableString(cfg, "unpauseAction") ?? "IfOthersReady",
            SlowOnDesync = GetBool(cfg, "slowOnDesync", true),
            RewindOnDesync = GetBool(cfg, "rewindOnDesync", true),
            ChatInputEnabled = GetBool(cfg, "chatInputEnabled", true),
            ShowOsd = GetBool(cfg, "showOSD", true),
            FilenamePrivacyMode = GetNullableString(cfg, "filenamePrivacyMode") ?? "SendRaw",
        };

        return new ConfigUpdatedBridgeEvent(config);
    }

    private static string GetString(JsonElement obj, string name, string fallback = "")
        => GetNullableString(obj, name) ?? fallback;

    private static string? GetNullableString(JsonElement obj, string name)
    {
        if (obj.ValueKind == JsonValueKind.Object && obj.TryGetProperty(name, out var prop) && prop.ValueKind == JsonValueKind.String)
        {
            return prop.GetString();
        }
        return null;
    }

    private static bool GetBool(JsonElement obj, string name, bool fallback = false)
    {
        if (obj.ValueKind == JsonValueKind.Object && obj.TryGetProperty(name, out var prop))
        {
            if (prop.ValueKind == JsonValueKind.True) return true;
            if (prop.ValueKind == JsonValueKind.False) return false;
            if (prop.ValueKind == JsonValueKind.String && bool.TryParse(prop.GetString(), out var parsed)) return parsed;
        }
        return fallback;
    }

    private static int GetInt(JsonElement obj, string name, int fallback)
    {
        if (obj.ValueKind == JsonValueKind.Object && obj.TryGetProperty(name, out var prop))
        {
            if (prop.ValueKind == JsonValueKind.Number && prop.TryGetInt32(out var val)) return val;
            if (prop.ValueKind == JsonValueKind.String && int.TryParse(prop.GetString(), out var parsed)) return parsed;
        }
        return fallback;
    }
}
