# Street trees, lamp posts and the limits of close-up training

A lamp and a tree both appear as vertical dark lines against a bright sidewalk. An earlier detector also followed chairs and industrial equipment. Two experiments address different parts of that problem. The first looks for trunks in pedestrian video and preserves sightings for review. The second trains a small network to tell which pixels in a close-up belong to a trunk. The second experiment failed a transfer check and stays outside the live review path.

## Walking footage

[UrbanEgo](https://zenodo.org/records/23062929), by Abreu, Clérigo, Silva, Rito and Sargento, is distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This experiment uses cropped time intervals from the exported forward-facing RGB video of a pedestrian in Aveiro. Audio was removed and frames resized. No underlying footage, learned weights or personal identifiers are committed.

In run 4, two 20-second clips show a line of trees beside lamps. I marked the approximate horizontal position of one visible trunk and one lamp per second on unmarked previews. These project annotations are in [route_check.py](../ground/route_check.py). Count a hit within six pixels on a 288-pixel preview, equivalent to 16 pixels at working width. A lamp hit is undesirable. Each linked hit must appear in a track spanning at least three observations. The same objects recur and unrelated columns can fall within tolerance.

| Run 4 interval | Original linked stem | New linked stem | Original linked lamp | New linked lamp |
|---|---:|---:|---:|---:|
| 120–140 s | 3/20 | 18/20 | 7/20 | 0/20 |
| 280–300 s | 5/20 | 18/20 | 8/20 | 0/20 |

These are development checks. The first clip informed the height windows. Both informed the linking changes. The original comparator is the raw dark-band tracker, before semantic screening. The new numbers are for the added detector with the optional canopy filter, excluding earlier items retained in the combined desk. The two views of the route do not establish unique-tree recall, precision, duplicate rate, street coordinates or labor savings. Other objects are unscored.

[Machine-readable results](trunk-results.json) include counts before and after linking, first-pass and additional tracks, and total review items. On these two clips the combined queues contain 22 and 30 items, including visibility checks. A larger queue is a cost. On crowded run 8 clips at 26, 98, 106 and 204 seconds, the added detector alone proposed 32, 42, 26 and 25 tracks. The optional canopy filter reduced these to 0, 8, 4 and 0. There is no complete census to establish how many removals were correct.

### How it works

1. Scan several heights and widths for dark vertical bands with brighter edges. Check for wider overhead cover. The low-cost heuristic favors leafy trees and can miss bare, distant, tilted or light-colored trunks.
2. Optionally use the existing ADE20K screen to require some visible overhead foliage. The combined desk keeps earlier candidates and uncertain tracks. This matters for the shaded trunk near the café in run 8 and both prominent park trunks. The new path alone missed those reference tracks.
3. Link mutually preferred columns, allowing one missing sample. Reject ambiguous associations. A flagged low-contrast sample resets linking. A timing gap disables the experimental tracks for that stream. There is no automatic merge across passes.
4. Open the derived index.html and compare First pass and Uncertain items against Pass. Review entries cannot create verified assets. Semantic blockage flags describe image regions only.

### Replay

Use the [model setup and original clip guide](WALK_BENCHMARK.md) for the optional screen. Use a fresh output directory per replay. From the project root, set RGB to the local rgb.mp4 inside run4_20260701_124734.zip. The tested RGB SHA-256 was 6c044768eb367e2d0aea208144086cf0fcfc264a5c2da8da5b95112418a62ace.

```sh
mkdir -p captures
for t in 120 280; do
  base="captures/aveiro-$t"
  ffmpeg -nostdin -n -v error -ss "$t" -i "$RGB" -t 20 -an -threads 2 -c:v libx264 -crf 17 "$base.mp4"
  python -m ground.video flat "$base.mp4" "$base-raw" --step 4
  python -m ground.semantic "$base-raw" "$base-sem" "$MODEL"
  python -m ground.stems "$base-raw" "$base-review" --semantic "$base-sem"
  python -m ground.route_check "$base-review" "$t"
done
```

For a lightweight run, omit the semantic step and --semantic argument. Use only the named clips for route_check. The checker validates cadence and frame count but does not identify a street by its pixels. Keep capture folders private. Standalone synthetic tests need no media or training packages.

## Close-up segmentation

The source is [Tree Dataset of Urban Street, trunk segmentation](https://www.kaggle.com/datasets/erickendric/tree-dataset-of-urban-street-segmentation-trunk), version 1, [author's data guide](https://ytt917251944.github.io/dataset_jekyll/). The dataset card lists LGPL 3.0. Check the terms of each dataset and model for your use. This repository supplies the implementation and aggregate measurements only.

The sampler sorts JPEG names and draws ten per group using the group name as seed. It uses a custom species split rather than the published image split. Groups cannot cross partitions. The 29 groups yield 190 training, 50 validation and 50 test pairs. Five test masks fill the image. A close-up task favors a center guess, so the comparison predicts trunk where at least half the training masks are foreground. All measurements below pool pixels across the 50 test masks, resized to 128 × 128.

| Method | Mask intersection over union | Pixel precision | Pixel recall |
|---|---:|---:|---:|
| Spatial prior from 190 masks | 67.9% | 82.6% | 79.3% |
| Small encoder-decoder | 85.9% | 91.9% | 92.9% |
| Same architecture plus 60 negative crops | 83.3% | 91.6% | 90.1% |

Each run used 16 CPU epochs. Validation chose epochs 14 and 15 respectively, both at 0.5. The second run followed inspection of the first, so the shared test subset is a development comparison. Groups may share capture settings. No confidence interval for new cities is implied.

On 48- and 96-pixel video crops the first model passed all eight indoor false tracks and both prominent park trunks at the diagnostic threshold. The second passed zero indoor tracks but also lost both park trunks. The fixed test measures median support in a central strip. Neither checkpoint should decide whether to discard a tree. The negative examples are two scales from one reviewed middle frame of each of 30 tracks, not 60 independent locations.

### Reproduce the training runs

Use Python 3.12, NumPy, Pillow, SciPy and CPU PyTorch in an isolated environment. The recorded run used NumPy 2.3.5, Pillow 13.0.0 and torch 2.16.0+cpu. The default project demo does not require torch. Set VOC to the local VOC2012 directory. The input manifest contains file names and hashes and stays in the output directory.

```sh
python -m ground.trunk_data "$VOC/JPEGImages" "$VOC/SegmentationClass" data/pairs
python -m ground.trunk_net data/pairs data/photos
python -m ground.trunk_tracks captures/bench/sample-5s-raw captures/bench/pano-raw --checkpoint data/photos/best.pt
```

For the second run, first replay run 8 according to the [benchmark guide](WALK_BENCHMARK.md) with output captures/bench. Inspect the actual middle crops for trunks before declaring them negative. Different input clips require a new review. Do not train on the evaluation route.

```sh
python -m ground.trunk_tracks captures/bench/u26-raw captures/bench/u204-raw --reviewed-negatives data/neg
python -m ground.trunk_net data/pairs data/with-neg --negatives data/neg
python -m ground.trunk_tracks captures/bench/sample-5s-raw captures/bench/pano-raw --checkpoint data/with-neg/best.pt
```

## Next evaluation

Freeze the detector and reserve an unseen street. Annotate every eligible tree, its repeated appearances, poles, visibility gaps and censused but fully hidden stems. Log per-tree misses, incorrect merges, duplicate records and review minutes. Compare against a tablet-and-tape inventory including revisits. Use independent position references for geographic error. This test is still open.
