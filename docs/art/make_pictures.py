"""Make the two pictures GitHub shows for this project, from the cover painting.

    python docs/art/make_pictures.py

readme_cover.jpg     1600 x 620   the top of the README
social_preview.jpg   1280 x 640   the card people see when somebody shares the link

It needs cover.jpg (2256 x 1160) and rider.png (173 x 173) from this folder, Pillow, and a serif font.
Every position below is given in pixels of the painting, so a new crop does not move the rider off the road.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation, distance_transform_edt

HERE = Path(__file__).resolve().parent
INK = (43, 37, 48)
SERIF = [("/System/Library/Fonts/Supplemental/Iowan Old Style.ttc", 0), ("/System/Library/Fonts/Palatino.ttc", 0), ("georgia.ttf", 0), ("DejaVuSerif.ttf", 0)]
SANS = [("/System/Library/Fonts/Avenir Next.ttc", 5), ("seguisb.ttf", 0), ("DejaVuSans.ttf", 0)]
RIDER = {"x": 1262, "y": 292, "slope": 35, "size": 112}     # where the wheels touch the road, its slope there, the rider's size
WATER = [(1036, 624), (1062, 618), (1130, 616), (1300, 611), (1480, 606), (2256, 606), (2256, 790), (866, 790),     # open water: clear
         (866, 757), (880, 750), (916, 727), (956, 697), (996, 658)]                                              # of shore and road


def font(choices, size):
    for name, index in choices:
        try:
            return ImageFont.truetype(name, round(size), index=index)
        except OSError:
            pass
    raise SystemExit("No suitable font found")


def clean_rider():
    """The cut-out rider has a pale rim. Each rim pixel is part line, part white: keep the line, let the white go clear."""
    rider = np.array(Image.open(HERE / "rider.png").convert("RGBA"))
    colour, alpha = rider[..., :3], rider[..., 3]
    rim = (alpha < 250) | (colour.min(axis=-1) > 110) & (distance_transform_edt(alpha > 0) < 4)
    nearest = distance_transform_edt(rim, return_distances=False, return_indices=True)
    line = colour[tuple(nearest)]
    share = np.clip((255. - colour.min(axis=-1)) / (255. - line.min(axis=-1)), 0, 1)
    rider[..., 3] = np.where(rim, alpha * share, alpha)
    rider[..., :3] = np.where(rim[..., None], line, colour)
    return Image.fromarray(rider)


class Picture:
    """A crop of the painting: left, top and width in painting pixels, drawn at the size that will be saved."""

    def __init__(self, left, top, width, size):
        self.left, self.top, self.k, self.size = left, top, size[0] / width, size
        self.painting = np.array(Image.open(HERE / "cover.jpg").convert("RGB"))

    def calm_water(self, outline):
        """Paint out the trees, the shadow and the dots inside an outline, so that words can stand on plain water."""
        inside = Image.new("1", self.painting.shape[1::-1])
        ImageDraw.Draw(inside).polygon(outline, fill=1)
        inside = np.array(inside)
        water = np.median(self.painting[inside], axis=0)
        not_water = binary_dilation(np.abs(self.painting - water).max(axis=-1) > 7, iterations=5) & inside
        grain = np.random.default_rng(1).normal(0, .7, (not_water.sum(), 1))
        self.painting[not_water] = np.clip(water + grain, 0, 255)

    def crop(self):
        box = (self.left, self.top, self.left + self.size[0] / self.k, self.top + self.size[1] / self.k)
        self.image = Image.fromarray(self.painting).resize(self.size, Image.LANCZOS, box=box)
        self.draw = ImageDraw.Draw(self.image)

    def at(self, x, y):
        return (x - self.left) * self.k, (y - self.top) * self.k

    def rider(self, x, y, slope, size):
        """Turn the rider to the slope of the road and put the point between his wheels on (x, y)."""
        big = Image.new("RGBA", (520, 520))                                   # room to turn around that point
        big.alpha_composite(clean_rider(), (260 - 87, 260 - 164))             # wheels touch the ground at (87, 164)
        big = big.rotate(slope, Image.BICUBIC)
        side = round(520 * size * self.k / 173)
        px, py = self.at(x, y)
        small = big.resize((side, side), Image.LANCZOS)
        self.image.paste(small, (round(px - side / 2), round(py - side / 2)), small)

    def words(self, x, y, text, size, fonts=SERIF):
        """One centred line; x is its middle, y its baseline, size in painting pixels."""
        self.draw.text(self.at(x, y), text, font=font(fonts, size * self.k), fill=INK, anchor="ms")

    def headline(self, x, first, second, size):
        self.words(x, first, "27 docks.", size)
        self.words(x, second, "144 bikes.", size)

    def save(self, name, limit=400_000):
        for quality in range(93, 60, -3):
            self.image.save(HERE / name, quality=quality, subsampling=0, optimize=True, progressive=True)
            if (HERE / name).stat().st_size < limit:
                return print(name, self.image.size, f"{(HERE / name).stat().st_size / 1000:.0f} KB, quality {quality}")


def readme_cover():
    p = Picture(left=0, top=58, width=2256, size=(1600, 620))
    p.crop()
    p.rider(**RIDER)
    p.headline(1564, 341, 430, size=85)
    p.words(1564, 484, "Peak Bloom Playbook", 31, SANS)
    p.save("readme_cover.jpg")


def social_preview():
    p = Picture(left=866, top=64, width=1390, size=(1280, 640))
    p.calm_water(WATER)
    p.crop()
    p.rider(**RIDER)
    p.headline(1556, 367, 468, size=94)
    p.words(1556, 662, "One bike rack overflows when the trees bloom.", 42)
    p.words(1556, 712, "Where to park one van, and when to send it home", 42)
    p.save("social_preview.jpg")


if __name__ == "__main__":
    readme_cover()
    social_preview()
