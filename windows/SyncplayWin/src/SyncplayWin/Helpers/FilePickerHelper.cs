using Windows.Storage.Pickers;
using WinRT.Interop;

namespace SyncplayWin.Helpers;

public static class FilePickerHelper
{
    public static async Task<string?> PickFileAsync(Microsoft.UI.Xaml.Window window, IReadOnlyList<string>? fileTypeFilters = null)
    {
        var picker = new FileOpenPicker
        {
            ViewMode = PickerViewMode.List,
            SuggestedStartLocation = PickerLocationId.VideosLibrary,
        };

        if (fileTypeFilters is { Count: > 0 })
        {
            foreach (var ext in fileTypeFilters)
            {
                picker.FileTypeFilter.Add(ext);
            }
        }
        else
        {
            picker.FileTypeFilter.Add("*");
        }

        var hwnd = WindowNative.GetWindowHandle(window);
        InitializeWithWindow.Initialize(picker, hwnd);

        var file = await picker.PickSingleFileAsync();
        return file?.Path;
    }
}
