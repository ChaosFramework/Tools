from PIL import Image
import sys

faces = {
    "negx": "negx.png",
    "posx": "posx.png",
    "negy": "negy.png",
    "posy": "posy.png",
    "negz": "negz.png",
    "posz": "posz.png",
}

imgs = {name: Image.open(path).convert("RGBA") for name, path in faces.items()}

sizes = {img.size for img in imgs.values()}
if len(sizes) != 1:
    print("Error: faces must be same size", file=sys.stderr)
    sys.exit(1)
w, h = next(iter(sizes))

#       [posz]
# [negx][posy][posx][negy]
#       [negz]
out = Image.new("RGBA", (4 * w, 3 * h), (0, 0, 0, 0))
out.paste(imgs["posz"], (1 * w, 0 * h))
out.paste(imgs["negx"], (0 * w, 1 * h))
out.paste(imgs["posy"], (1 * w, 1 * h))
out.paste(imgs["posx"], (2 * w, 1 * h))
out.paste(imgs["negy"], (3 * w, 1 * h))
out.paste(imgs["negz"], (1 * w, 2 * h))

out.save("skybox.png")
print("Saved skybox.png")
