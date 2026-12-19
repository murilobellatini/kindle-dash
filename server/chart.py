"""Option B: today and the coming days as high and low temperature lines."""

WIDTH, TOP, BOTTOM = 928, 150, 260  # chart width and the plot's top and bottom


def draw(points: list[tuple[str, str, float, float]]) -> str:
    """SVG for (day name, icon markup, high, low) points."""
    top = max(p[2] for p in points)
    span = max(top - min(p[3] for p in points), 1)
    step = WIDTH / len(points)
    xs = [step * (i + 0.5) for i in range(len(points))]

    def height(value: float) -> float:
        return TOP + (top - value) / span * (BOTTOM - TOP)

    parts = [f'<svg width="{WIDTH}" height="320" font-size="36" text-anchor="middle">']
    for index, color, fill, offset, weight in ((2, "#000", "#000", -20, 700), (3, "#777", "#fff", 48, 400)):
        path = " ".join(f"{x:.0f},{height(p[index]):.0f}" for x, p in zip(xs, points))
        parts.append(f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="5"/>')
        for x, point in zip(xs, points):
            y = height(point[index])
            parts.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="8" fill="{fill}" stroke="{color}" stroke-width="4"/>'
                         f'<text x="{x:.0f}" y="{y + offset:.0f}" font-weight="{weight}">{round(point[index])}°</text>')
    for x, (name, image, _, _) in zip(xs, points):
        parts.append(f'<text x="{x:.0f}" y="30" font-weight="700">{name}</text>'
                     f'<g transform="translate({x - 30:.0f},36)">{image}</g>')
    return "".join(parts) + "</svg>"
