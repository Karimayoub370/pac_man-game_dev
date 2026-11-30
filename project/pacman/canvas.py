"""Small software rasterizer: circles and rectangles become MLX pixels."""

import math


class Canvas:
    """Own an opaque 32-bit framebuffer with MLX's negotiated byte format."""

    def __init__(self, width: int, height: int, stride: int,
                 pixel_format: int) -> None:
        """Allocate storage including row padding."""
        self.width, self.height = width, height
        self.stride, self.pixel_format = stride, pixel_format
        self.data = bytearray(stride * height)

    def color(self, rgb: int) -> bytes:
        """Encode B,G,R,A or A,R,G,B; alpha 255 means opaque."""
        b, g, r = rgb & 255, (rgb >> 8) & 255, (rgb >> 16) & 255
        return bytes((b, g, r, 255) if self.pixel_format == 0
                     else (255, r, g, b))

    def rect(self, x: int, y: int, width: int, height: int,
             rgb: int) -> None:
        """Draw a clipped rectangle using contiguous row writes."""
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.width, x + width), min(self.height, y + height)
        if x1 <= x0 or y1 <= y0:
            return
        row = self.color(rgb) * (x1 - x0)
        for py in range(y0, y1):
            offset = py * self.stride + x0 * 4
            self.data[offset:offset + len(row)] = row

    def circle(self, x: int, y: int, radius: int, rgb: int,
               heading: int | None = None, mouth: float = 0.0) -> None:
        """Draw a filled disk, optionally removing a directional mouth."""
        pixel = self.color(rgb)
        angle = (-math.pi / 2, 0.0, math.pi / 2, math.pi)
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                px, py = x + dx, y + dy
                if (dx * dx + dy * dy > radius * radius
                        or not 0 <= px < self.width
                        or not 0 <= py < self.height):
                    continue
                if heading is not None:
                    diff = (math.atan2(dy, dx) - angle[heading] + math.pi)
                    if abs(diff % (2 * math.pi) - math.pi) < mouth:
                        continue
                offset = py * self.stride + px * 4
                self.data[offset:offset + 4] = pixel
