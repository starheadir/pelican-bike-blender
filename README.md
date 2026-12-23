# Pelican on a Bicycle — procedural Blender, zero generative models

A 5-second animation of a pelican riding a bicycle, built **entirely from one
Python script**. No AI video generator, no image models, no hand modelling:
every object in the scene is created, placed and animated by code, then
rendered with Blender's Cycles engine.

![concept](https://img.shields.io/badge/render-Blender%20Cycles-orange) ![code](https://img.shields.io/badge/scene-100%25%20Python-blue)

## What the script builds

- A low-poly pelican (body, wings, long orange beak, legs) assembled from
  primitives
- A red bicycle with spinning wheels, a turning crank and pedalling legs
  matched to the wheel rotation
- A tree-lined road, lighting and a tracking camera that follows the ride
- 120 frames at 24 fps (5 s, 854×480)

## Run it

```bash
blender -b -P pelican_bike.py
```

Outputs a PNG sequence and the generated `.blend` scene under `out/`.
Encode the clip afterwards, e.g.:

```bash
ffmpeg -framerate 24 -i out/frame_%04d.png -c:v libx264 -pix_fmt yuv420p pelican-bike.mp4
```

## Why

An experiment in how far plain code — written with an AI assistant — can go
in 3D animation without any generative media model: the "video" is just
geometry, math and a render engine. Part of a broader personal project of
building practical tools and media with AI: clinic websites, patient-chat
automation and content pipelines for a dental practice in Tehran.
