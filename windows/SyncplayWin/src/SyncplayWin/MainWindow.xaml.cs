using System.ComponentModel;
using Microsoft.UI.Windowing;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Data;
using Microsoft.UI.Xaml.Input;
using SyncplayWin.Core.Models;
using SyncplayWin.Core.ViewModels;
using SyncplayWin.Helpers;
using SyncplayWin.Views;
using SyncplayWin.Views.Dialogs;
using Windows.Graphics;
using Windows.System;

namespace SyncplayWin;

public sealed partial class MainWindow : Window
{
    public MainViewModel ViewModel { get; }
    public SettingsViewModel SettingsViewModel { get; }

    public MainWindow(MainViewModel viewModel, SettingsViewModel settingsViewModel)
    {
        ViewModel = viewModel;
        SettingsViewModel = settingsViewModel;

        // Register lightweight converters used in pane templates.
        Application.Current.Resources["BoolToReadyGlyph"] = new BoolToReadyGlyphConverter();
        Application.Current.Resources["NullToCollapsed"] = new NullToCollapsedConverter();

        InitializeComponent();

        ExtendsContentIntoTitleBar = true;
        SetTitleBar(AppTitleBar);
        AppWindow.Resize(new SizeInt32(980, 640));

        ViewModel.PropertyChanged += OnViewModelPropertyChanged;
        UpdateUsersList();
        UpdateReadyGlyph();

        // Select initial page (Chat & Activity)
        NavView.SelectedItem = NavView.MenuItems[0];

        // Ctrl+, accelerator (VirtualKey 188 = VK_OEM_COMMA)
        var settingsAccel = new KeyboardAccelerator
        {
            Key = (VirtualKey)188,
            Modifiers = VirtualKeyModifiers.Control,
        };
        settingsAccel.Invoked += SettingsAccelerator_Invoked;
        RootGrid.KeyboardAccelerators.Add(settingsAccel);

        RootGrid.Loaded += OnRootGridLoaded;
    }

    private void OnRootGridLoaded(object sender, RoutedEventArgs e)
    {
        ViewModel.StartBridge();
    }

    private void OnViewModelPropertyChanged(object? sender, PropertyChangedEventArgs e)
    {
        if (e.PropertyName is nameof(MainViewModel.UsersInCurrentRoom) or nameof(MainViewModel.RoomName))
        {
            UpdateUsersList();
        }
        else if (e.PropertyName == nameof(MainViewModel.IsReady))
        {
            UpdateReadyGlyph();
        }
        else if (e.PropertyName == nameof(MainViewModel.BannerError))
        {
            if (string.IsNullOrWhiteSpace(ViewModel.BannerError))
            {
                ErrorInfoBar.IsOpen = false;
            }
            else
            {
                ErrorInfoBar.Message = ViewModel.BannerError;
                ErrorInfoBar.IsOpen = true;
            }
        }
    }

    private void UpdateUsersList()
    {
        var users = ViewModel.UsersInCurrentRoom;
        RoomUsersRepeater.ItemsSource = users;
        RoomUsersSection.Visibility = users.Count > 0 ? Visibility.Visible : Visibility.Collapsed;
    }

    private void UpdateReadyGlyph()
    {
        ReadyGlyphIcon.Glyph = ViewModel.IsReady ? "\uE73E" : "\uEA3A";
    }

    private void NavView_SelectionChanged(NavigationView sender, NavigationViewSelectionChangedEventArgs args)
    {
        if (args.IsSettingsSelected)
        {
            ViewModel.SelectedSection = NavigationSection.Settings;
            ContentFrame.Navigate(typeof(SettingsPage), SettingsViewModel);
            return;
        }

        if (args.SelectedItemContainer is NavigationViewItem item)
        {
            switch (item.Tag as string)
            {
                case "playlist":
                    ViewModel.SelectedSection = NavigationSection.Playlist;
                    ContentFrame.Navigate(typeof(PlaylistPage), ViewModel);
                    break;
                case "rooms":
                    ViewModel.SelectedSection = NavigationSection.Rooms;
                    ContentFrame.Navigate(typeof(RoomsPage), ViewModel);
                    break;
                default:
                    ViewModel.SelectedSection = NavigationSection.Chat;
                    ContentFrame.Navigate(typeof(ChatPage), ViewModel);
                    break;
            }
        }
    }

    private async void OpenMediaButton_Click(object sender, RoutedEventArgs e)
    {
        var path = await FilePickerHelper.PickFileAsync(this);
        if (!string.IsNullOrWhiteSpace(path))
        {
            await ViewModel.OpenFileCommand.ExecuteAsync(path);
        }
    }

    private void JoinRoomFlyout_Opening(object sender, object e)
    {
        RoomInputBox.Text = ViewModel.RoomName;
    }

    private async void RoomInputBox_KeyDown(object sender, KeyRoutedEventArgs e)
    {
        if (e.Key == VirtualKey.Enter)
        {
            e.Handled = true;
            await JoinEnteredRoomAsync();
        }
    }

    private async void JoinRoomConfirmButton_Click(object sender, RoutedEventArgs e)
    {
        await JoinEnteredRoomAsync();
    }

    private async Task JoinEnteredRoomAsync()
    {
        var room = RoomInputBox.Text.Trim();
        if (!string.IsNullOrEmpty(room))
        {
            await ViewModel.JoinRoomCommand.ExecuteAsync(room);
            JoinRoomFlyout.Hide();
        }
    }

    private async void ReadyToggleButton_Click(object sender, RoutedEventArgs e)
    {
        await ViewModel.ToggleReadyCommand.ExecuteAsync(null);
    }

    private async void PlayButton_Click(object sender, RoutedEventArgs e)
    {
        await ViewModel.PlayCommand.ExecuteAsync(null);
    }

    private async void PauseButton_Click(object sender, RoutedEventArgs e)
    {
        await ViewModel.PauseCommand.ExecuteAsync(null);
    }

    private async void SeekDialogButton_Click(object sender, RoutedEventArgs e)
    {
        var dialog = new SeekDialog { XamlRoot = RootGrid.XamlRoot };
        if (await dialog.ShowAsync() == ContentDialogResult.Primary && dialog.Seconds.HasValue)
        {
            await ViewModel.SeekCommand.ExecuteAsync(dialog.Seconds.Value);
        }
    }

    private async void UndoSeekButton_Click(object sender, RoutedEventArgs e)
    {
        await ViewModel.UndoSeekCommand.ExecuteAsync(null);
    }

    private async void OpenStreamUrlButton_Click(object sender, RoutedEventArgs e)
    {
        var dialog = new StreamUrlDialog { XamlRoot = RootGrid.XamlRoot };
        if (await dialog.ShowAsync() == ContentDialogResult.Primary && !string.IsNullOrWhiteSpace(dialog.UrlText))
        {
            await ViewModel.OpenUrlCommand.ExecuteAsync(dialog.UrlText);
        }
    }

    private void ErrorInfoBar_Closed(InfoBar sender, InfoBarClosedEventArgs args)
    {
        ViewModel.DismissBannerErrorCommand.Execute(null);
    }

    private void OpenMediaAccelerator_Invoked(KeyboardAccelerator sender, KeyboardAcceleratorInvokedEventArgs args)
    {
        args.Handled = true;
        OpenMediaButton_Click(sender, new RoutedEventArgs());
    }

    private void SettingsAccelerator_Invoked(KeyboardAccelerator sender, KeyboardAcceleratorInvokedEventArgs args)
    {
        args.Handled = true;
        NavView.SelectedItem = NavView.SettingsItem;
    }

    private sealed class BoolToReadyGlyphConverter : IValueConverter
    {
        public object Convert(object value, Type targetType, object parameter, string language)
            => value is true ? "\uE73E" : "\uEA3A";

        public object ConvertBack(object value, Type targetType, object parameter, string language)
            => throw new NotSupportedException();
    }

    private sealed class NullToCollapsedConverter : IValueConverter
    {
        public object Convert(object value, Type targetType, object parameter, string language)
            => value is string s && !string.IsNullOrWhiteSpace(s) ? Visibility.Visible : Visibility.Collapsed;

        public object ConvertBack(object value, Type targetType, object parameter, string language)
            => throw new NotSupportedException();
    }
}
