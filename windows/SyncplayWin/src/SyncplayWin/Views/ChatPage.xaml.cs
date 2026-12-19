using System.Collections.Specialized;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Input;
using Microsoft.UI.Xaml.Navigation;
using SyncplayWin.Core.ViewModels;
using Windows.System;

namespace SyncplayWin.Views;

public sealed partial class ChatPage : Page
{
    public MainViewModel? ViewModel { get; private set; }

    public ChatPage()
    {
        InitializeComponent();
    }

    protected override void OnNavigatedTo(NavigationEventArgs e)
    {
        base.OnNavigatedTo(e);
        if (ViewModel is not null)
        {
            ViewModel.Messages.CollectionChanged -= Messages_CollectionChanged;
        }

        ViewModel = e.Parameter as MainViewModel;
        if (ViewModel is not null)
        {
            MessagesListView.ItemsSource = ViewModel.Messages;
            ViewModel.Messages.CollectionChanged += Messages_CollectionChanged;
            UpdateEmptyState();
        }
    }

    protected override void OnNavigatedFrom(NavigationEventArgs e)
    {
        base.OnNavigatedFrom(e);
        if (ViewModel is not null)
        {
            ViewModel.Messages.CollectionChanged -= Messages_CollectionChanged;
        }
    }

    private void Messages_CollectionChanged(object? sender, NotifyCollectionChangedEventArgs e)
    {
        UpdateEmptyState();
        if (ViewModel is { Messages.Count: > 0 })
        {
            MessagesListView.ScrollIntoView(ViewModel.Messages[^1]);
        }
    }

    private void UpdateEmptyState()
    {
        var hasMessages = ViewModel is { Messages.Count: > 0 };
        EmptyStatePanel.Visibility = hasMessages ? Visibility.Collapsed : Visibility.Visible;
        MessagesListView.Visibility = hasMessages ? Visibility.Visible : Visibility.Collapsed;
    }

    private void ChatInputBox_TextChanged(object sender, TextChangedEventArgs e)
    {
        SendButton.IsEnabled = !string.IsNullOrWhiteSpace(ChatInputBox.Text);
    }

    private async void ChatInputBox_KeyDown(object sender, KeyRoutedEventArgs e)
    {
        if (e.Key == VirtualKey.Enter)
        {
            e.Handled = true;
            await SendCurrentChatAsync();
        }
    }

    private async void SendButton_Click(object sender, RoutedEventArgs e)
    {
        await SendCurrentChatAsync();
    }

    private async Task SendCurrentChatAsync()
    {
        if (ViewModel is null || string.IsNullOrWhiteSpace(ChatInputBox.Text))
        {
            return;
        }

        ViewModel.ChatInput = ChatInputBox.Text;
        ChatInputBox.Text = string.Empty;
        await ViewModel.SendChatCommand.ExecuteAsync(null);
    }
}
