#!/bin/bash
# The pixel-art "files" the wizard reacts to, painted by Nano Banana Pro on AI Studio (Vertex refused the key on 2026-10-14),
# with the character sheet as the style reference, then cut to 512 px copies in media/. Uses k-squared's gemini_image.py.
set -e
cd "$(dirname "$0")/.."
K2=${K2:-~/repos/k-squared}
STYLE="Match the pixel-art style of the reference sheet exactly: chunky visible pixels, dark chocolate-brown outlines, warm limited palette, soft flat shading, cute and clean. Square 1:1 composition that fills the whole frame edge to edge like a photo (no border, no frame, no rounded corners, no text, no letters, no numbers, no logos or brand marks anywhere, no watermark, no UI)."
gen() { GEMINI_BACKEND=studio "$K2/.venv/bin/python" "$K2/formats/lanternistic/tools/gemini_image.py" "$1 $STYLE" \
          --ref "${SORTLING:-..}/assets/character-sheet.png" --out "build/gen/$2.png" --aspect 1:1 --size 1K; }
mkdir -p build/gen media
gen "A pixel-art photo of a happy fluffy golden retriever puppy sitting on green grass in a sunny park, tongue out, looking at the camera." dog
gen "A pixel-art photo of a smug grey tabby cat sitting at a desk typing on a plain unbranded mint-green laptop with a completely blank lid, wearing tiny black pixel sunglasses, deadpan expression, meme energy. Keep the top quarter (plain warm wall) and bottom quarter (plain desk) calm and empty." cat
gen "A pixel-art phone photo, seen from above, of a crumpled white paper shop receipt lying on a wooden cafe table next to a coffee cup. The receipt has rows of tiny dark pixel dashes instead of readable text." receipt
gen "A pixel-art flatbed scan of a single sheet of paper, slightly crooked on a grey scanner bed, with faint smudged pencil scribbles and a coffee ring; ambiguous and hard to tell what it is. The scribbles are abstract squiggles, not letters." scan
gen "A pixel-art accidental photo taken inside a pocket: almost entirely dark, a smeared sliver of a fingertip at one edge and a blob of warm light, clearly a useless junk shot." pocket
for n in dog cat receipt scan pocket; do sips -s format jpeg -s formatOptions 90 -Z 512 "build/gen/$n.png" --out "media/$n.jpg" >/dev/null; done   # the model returns JPEG
