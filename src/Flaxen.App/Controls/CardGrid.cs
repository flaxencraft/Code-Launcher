using Avalonia;
using Avalonia.Controls;

namespace Flaxen.App.Controls;

/// <summary>As many equal columns as fit, never narrower than <see cref="MinColumnWidth"/> unless only one fits.</summary>
public sealed class CardGrid : Panel
{
    public double MinColumnWidth { get; set; } = 270;
    public double Spacing { get; set; } = 12;

    protected override Size MeasureOverride(Size availableSize) => Layout(availableSize.Width, arrange: false);

    protected override Size ArrangeOverride(Size finalSize)
    {
        Layout(finalSize.Width, arrange: true);
        return finalSize;
    }

    private Size Layout(double available, bool arrange)
    {
        var bounded = !double.IsInfinity(available);
        var columns = bounded ? Math.Max(1, (int)((available + Spacing) / (MinColumnWidth + Spacing))) : 1;
        var width = bounded ? Math.Max(0, (available - Spacing * (columns - 1)) / columns) : MinColumnWidth;
        double top = 0;
        for (var first = 0; first < Children.Count; first += columns)
        {
            var end = Math.Min(first + columns, Children.Count);
            double height = 0;
            for (var i = first; i < end; i++)
            {
                if (!arrange) Children[i].Measure(new Size(width, double.PositiveInfinity));
                height = Math.Max(height, Children[i].DesiredSize.Height);
            }
            if (arrange)
                for (var i = first; i < end; i++)
                    Children[i].Arrange(new Rect((i - first) * (width + Spacing), top, width, height));
            top += height + Spacing;
        }
        return new Size(width * columns + Spacing * (columns - 1), Math.Max(0, top - Spacing));
    }
}
