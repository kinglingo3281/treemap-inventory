# Replaying the evidence

Local integration run on Python 3.13.5, NumPy 2.2.4, SciPy 1.15.3, Pillow 11.1.0 and FFmpeg 7.1.6. No media or sensor dumps are bundled. Check rights before using any external asset. For the default regression suite only synthetic data is needed.

If you already have authorised local copies, put these files under the short names below in a private folder. Run `python -m ground.replay /path/to/fixtures captures/replay01`. This checks exact Git blob IDs in [replay.py](../ground/replay.py), counts decoded frames, tests rejection and writes receipt.json plus review sheets. A changed decoder can change counts. Inspect differences before updating expectations.

| Local name | Source path | Observed result |
|---|---|---|
| x5.mp4 | [GyroView synthetic](https://github.com/bubo-squared/GyroView/tree/main/test/fixtures/synthetic) x5-trailer-dual-track-64px-10fps-3s.mp4 | 30 frames per lens. 2,000 motion rows at roughly 1 kHz and 16 exposures covering 0.25 s of a 3 s clip. Correctly flagged for review. Synthetic pixels with camera records |
| trunc.insv | [GyroView third-party](https://github.com/bubo-squared/GyroView/tree/main/test/fixtures/thirdparty/insta360py) x5_indexed.insv | Incomplete sample rejected |
| sample-5s.mp4 | [Mapillary videos](https://github.com/mapillary/mapillary_tools/tree/main/tests/data/videos) sample-5s.mp4 | 171 frames. Two bands followed prominent trunks for all 18 samples. Four shorter tracks. Preview parameters developed on this scene |
| max-360mode.mp4 | [Mapillary GoPro](https://github.com/mapillary/mapillary_tools/tree/main/tests/data/gopro_data) max-360mode.mp4 | 291 frames on one packed track. No stitching or metric inference |
| pano.mp4 | [three.js](https://github.com/mrdoob/three.js/tree/dev/examples/textures) pano.mp4 | Indoor panorama. Container advertises 189 frames, 188 decoded. Eight false tree-like tracks. Use this to challenge future classifiers |

## Synthetic experiment

The generator renders a six-second, level straight walk with fixed yaw into a lossless grayscale spherical video. It writes separate 10 Hz camera positions with unknown scale, biased noisy 1 kHz world-axis accelerations and scoring truth. The solver fits a positive scale and constant bias by comparing second differences of positions to integrated acceleration. It intersects bearing rays and merges isolated close pairs. Only scoring reads truth.

One run estimated 1.73009 metres per simulated unit against 1.73. Three of three visible shapes matched within 0.15 m. One fully hidden shape was missed, making the total three of four. Four blank frames triggered review. A blank frame and a van obscuring one side are different problems. The current detector does not locate the hidden shape or identify the van.

These controlled checks omit orientation recovery, gravity removal, drift, imperfect lens models, rolling shutter, wind, moving occluders, variable lighting and real data association. The small synthetic errors have no field accuracy interpretation.
