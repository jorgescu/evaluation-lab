"""Render small monochrome-safe SVG previews from published data for the portfolio."""

from build import from_archive
from design import ROOT


def previews(data):
    pink, mint = "#ff659b", "#83d6c5"

    def frame(body):
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 110">'
            '<rect width="300" height="110" fill="#111113"/>' + body + "</svg>"
        ).encode()

    heat = next(x for x in data["runs"] if x["experiment"]["algorithm"] == "heat")
    series = [heat["state"]["shift"][k] for k in ["learned", "exact"]]
    amplitude = max(abs(y) for a in series for y in a)
    lines = ""
    for t in range(9):
        x = 18 + t * 33
        lines += f'<path stroke="#333236" d="M{x} 11V99"/>'
    for values, color in zip(series, [pink, mint]):
        coords = " ".join(
            f"{18 + i * 8.25:.2f},{55 - 42 * y / amplitude:.2f}"
            for i, y in enumerate(values)
        )
        lines += f'<polyline stroke="{color}" stroke-width="2" fill="none" points="{coords}"/>'
    tasks = data["registry"]["tasks"]
    maplines = ""
    for n, domain in enumerate(sorted(set(t["domain"] for t in tasks))):
        points = [t for t in tasks if t["domain"] == domain]
        y = n * 14 + 13
        maplines += f'<path d="M17 {y}h{(len(points) - 1) * 24}" stroke="#595257"/>'
        for j, t in enumerate(points):
            color = pink if t["related"] else mint
            maplines += f'<circle cx="{17 + j * 24}" cy="{y}" r="3" fill="{color}"/>'
    bars = ""
    pairs = [
        (r["provenance"]["usage"]["cpu_s"], r["provenance"]["replay"]["cpu_s"])
        for r in data["runs"]
    ]
    largest = max(max(p) for p in pairs)
    for n, (a, b) in enumerate(pairs):
        x = 14 + 7 * n + 4 * (n // 6)
        bars += f'<path stroke="{pink}" stroke-width="4" d="M{x} 53v{-46 * a / largest:.2f}"/>'
        bars += f'<path stroke="{mint}" stroke-width="4" d="M{x} 57v{46 * b / largest:.2f}"/>'
    return {
        k + ".svg": frame(v)
        for k, v in [("lab", lines), ("atlas", maplines), ("engine", bars)]
    }


if __name__ == "__main__":
    for name, blob in previews(from_archive(ROOT / "recordings.zip")).items():
        (ROOT / "dist" / name).write_bytes(blob)
