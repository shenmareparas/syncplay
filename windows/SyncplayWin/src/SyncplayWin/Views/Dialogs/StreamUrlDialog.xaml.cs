using Microsoft.UI.Xaml.Controls;

namespace SyncplayWin.Views.Dialogs;

public sealed partial class StreamUrlDialog : ContentDialog
{
    public string UrlText => UrlTextBox.Text.Trim();

    public StreamUrlDialog()
    {
        InitializeComponent();
    }

    private void UrlTextBox_TextChanged(object sender, TextChangedEventArgs e)
    {
        IsPrimaryButtonEnabled = !string.IsNullOrWhiteSpace(UrlTextBox.Text);
    }
}
