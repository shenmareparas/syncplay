using System.Globalization;
using Microsoft.UI.Xaml.Controls;

namespace SyncplayWin.Views.Dialogs;

public sealed partial class SeekDialog : ContentDialog
{
    public double? Seconds
    {
        get
        {
            if (double.TryParse(SecondsTextBox.Text.Trim(), NumberStyles.Float, CultureInfo.InvariantCulture, out var val))
            {
                return val;
            }
            return null;
        }
    }

    public SeekDialog()
    {
        InitializeComponent();
    }

    private void SecondsTextBox_TextChanged(object sender, TextChangedEventArgs e)
    {
        IsPrimaryButtonEnabled = Seconds.HasValue;
    }
}
